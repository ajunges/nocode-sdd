"""Testes do schema do perfil, do cálculo de componentes e do avaliador (kit/checks)."""
import json
import unittest
from datetime import date, datetime, timedelta

import kit_helpers  # noqa: F401  (põe kit/checks no sys.path)
import _profile as p

HOJE = date(2026, 12, 6)
CASOS = json.loads((kit_helpers.ROOT / "tests" / "fixtures" / "profile" / "cases.json").read_text(encoding="utf-8"))
TUDO_NAO = {
    "audiencia": "eu", "interface": False, "dados_pessoais": False, "alto_risco": False,
    "multi_cliente": False, "dinheiro": False, "ia": "nao", "disponibilidade": "nada",
    "dados_insubstituiveis": False, "distribuido": False, "horizonte": "semanas", "regulado": False,
}


def attrs(**mudancas):
    return {**TUDO_NAO, **mudancas}


def perfil(estagio="rascunho", dados_reais=False, excecoes=None, **mudancas):
    novo = p.new_profile(attrs(**mudancas), "github", HOJE)
    novo["estagio"] = estagio
    novo["dados_reais"] = dados_reais
    if excecoes is not None:
        novo["excecoes"] = excecoes
    return novo


def regra(regra_id):
    return next(r for r in p.catalog()["regras"] if r["id"] == regra_id)


def excecao(regra_id, vence_em, motivo="docs/adr/0007-adiamento.md"):
    return {"regra": regra_id, "motivo": motivo, "vence_em": vence_em}


def problemas_de(**mudancas_do_topo):
    """Problemas de um perfil válido depois de trocar chaves do primeiro nível."""
    novo = perfil()
    novo.update(mudancas_do_topo)
    return p.validate(novo, HOJE)


class ComponentesTest(unittest.TestCase):
    def test_respostas_geram_os_componentes_esperados(self):
        for caso in CASOS:
            with self.subTest(caso=caso["nome"]):
                self.assertEqual(list(p.components(caso["atributos"])), caso["componentes"])

    def test_casos_do_fixture_trazem_os_doze_atributos(self):
        for caso in CASOS:
            with self.subTest(caso=caso["nome"]):
                self.assertEqual(set(caso["atributos"]), set(TUDO_NAO))

    def test_componente_diz_qual_pergunta_o_ligou(self):
        self.assertEqual(p.components(attrs(dinheiro=True, regulado=True))["F-dados"], ["5", "11"])

    def test_baseline_vem_sempre_com_lista_vazia(self):
        self.assertEqual(p.components(attrs()), {"F-base": []})

    def test_gatilho_de_duas_condicoes_cita_as_duas_perguntas(self):
        self.assertEqual(p.components(attrs(audiencia="externa", disponibilidade="critica"))["F-perf"], ["1", "7"])

    def test_alto_risco_cita_a_pergunta_3b(self):
        self.assertEqual(p.components(attrs(dados_pessoais=True, alto_risco=True))["F-priv"], ["3", "3b"])


class ValidacaoTest(unittest.TestCase):
    def test_perfil_novo_e_valido(self):
        self.assertEqual(p.validate(p.new_profile(attrs(), "github", HOJE), HOJE), [])

    def test_perfil_novo_e_rascunho_sem_dado_real_nem_excecoes(self):
        novo = p.new_profile(attrs(), "local", HOJE)
        self.assertEqual((novo["versao_do_perfil"], novo["estagio"], novo["entrega"], novo["dados_reais"],
                          novo["decidido_em"]), (1, "rascunho", "local", False, HOJE))
        self.assertNotIn("excecoes", novo)
        self.assertNotIn("limitacoes", novo)

    def test_perfil_da_fase_2_pede_as_respostas_e_nada_mais(self):
        antigo = {"versao_do_perfil": 1, "estagio": "rascunho", "entrega": "github", "decidido_em": HOJE}
        problemas = p.validate(antigo, HOJE)
        self.assertEqual(len(problemas), 1)
        self.assertIn("/nocode-sdd:profile", problemas[0])

    def test_tipos_e_valores_errados_viram_um_problema_cada(self):
        for chave, valor in (("estagio", 3), ("estagio", "producao"), ("entrega", "nuvem"),
                             ("dados_reais", "nao"), ("dados_reais", 1), ("decidido_em", "2026-12-06"),
                             ("decidido_em", datetime(2026, 12, 6, 10, 0)), ("versao_do_perfil", 2),
                             ("versao_do_perfil", True)):
            with self.subTest(chave=chave, valor=valor):
                problemas = problemas_de(**{chave: valor})
                self.assertEqual(len(problemas), 1)
                self.assertIn(chave, problemas[0])
        for atributo, valor in (("interface", "sim"), ("interface", 1), ("audiencia", "todos"), ("ia", True),
                                ("horizonte", 3), ("regulado", "nao")):
            with self.subTest(atributo=atributo, valor=valor):
                novo = perfil()
                novo["atributos"][atributo] = valor
                problemas = p.validate(novo, HOJE)
                self.assertEqual(len(problemas), 1)
                self.assertIn(atributo, problemas[0])

    def test_problema_cita_os_valores_aceitos(self):
        self.assertIn("rascunho", problemas_de(estagio="producao")[0])
        self.assertIn("github", problemas_de(entrega="nuvem")[0])
        novo = perfil()
        novo["atributos"]["audiencia"] = "todos"
        self.assertIn("externa", p.validate(novo, HOJE)[0])

    def test_chave_desconhecida_no_primeiro_nivel_e_em_atributos(self):
        problemas = problemas_de(extra=1)
        self.assertEqual(len(problemas), 1)
        self.assertIn("extra", problemas[0])
        novo = perfil()
        novo["atributos"]["cor"] = "azul"
        problemas = p.validate(novo, HOJE)
        self.assertEqual(len(problemas), 1)
        self.assertIn("cor", problemas[0])

    def test_atributo_faltando_cita_o_numero_da_pergunta(self):
        novo = perfil()
        del novo["atributos"]["alto_risco"]
        del novo["atributos"]["regulado"]
        self.assertEqual(p.validate(novo, HOJE), [
            "falta a resposta da pergunta 3b (alto_risco)",
            "falta a resposta da pergunta 11 (regulado)",
        ])

    def test_chave_obrigatoria_faltando_e_apontada(self):
        novo = perfil()
        del novo["dados_reais"]
        problemas = p.validate(novo, HOJE)
        self.assertEqual(len(problemas), 1)
        self.assertIn("dados_reais", problemas[0])

    def test_tipo_errado_em_qualquer_lugar_nunca_levanta(self):
        casos = [
            {}, {"atributos": "x"}, {"atributos": []},
            {**perfil(), "atributos": 3},
            {**perfil(), "excecoes": "x"}, {**perfil(), "excecoes": ["x"]}, {**perfil(), "excecoes": [1, None]},
            {**perfil(), "excecoes": [{"regra": 7, "motivo": None, "vence_em": "amanhã"}]},
            {**perfil(), "excecoes": [{"regra": ["F-auth-1"]}]},
            {**perfil(), "limitacoes": {"descricao": "x"}}, {**perfil(), "limitacoes": ["x"]},
            {**perfil(), "limitacoes": [{"descricao": 3, "desde": "ontem"}]},
        ]
        for caso in casos:
            with self.subTest(caso=caso):
                problemas = p.validate(caso, HOJE)
                self.assertTrue(problemas)
                self.assertTrue(all(isinstance(frase, str) and frase for frase in problemas))

    def test_sem_atributos_a_falta_de_dados_reais_nao_e_apontada(self):
        problemas = p.validate({"versao_do_perfil": 1, "estagio": "rascunho", "entrega": "local",
                                "decidido_em": HOJE}, HOJE)
        self.assertEqual(problemas, ["o perfil não tem as respostas das perguntas de negócio. "
                                     "Peça à pessoa que rode /nocode-sdd:profile."])

    def test_limitacao_precisa_de_descricao_e_data(self):
        valido = perfil()
        valido["limitacoes"] = [{"descricao": "O plano não protege a branch principal", "desde": HOJE}]
        self.assertEqual(p.validate(valido, HOJE), [])
        for limitacao in ({"descricao": "", "desde": HOJE}, {"descricao": "   ", "desde": HOJE},
                          {"descricao": "x", "desde": "2026-12-06"}, {"desde": HOJE}, {"descricao": "x"},
                          {"descricao": "x", "desde": datetime(2026, 12, 6, 9, 0)}):
            with self.subTest(limitacao=limitacao):
                novo = perfil()
                novo["limitacoes"] = [limitacao]
                self.assertEqual(len(p.validate(novo, HOJE)), 1)


class ExcecoesTest(unittest.TestCase):
    def test_adiamento_vale_ate_o_dia_do_vencimento(self):
        hoje = perfil(estagio="piloto", excecoes=[excecao("F-auth-1", HOJE)])
        self.assertEqual(p.validate(hoje, HOJE), [])
        self.assertEqual(p.verdict(regra("F-auth-1"), hoje, HOJE), "adiada")
        ontem = perfil(estagio="piloto", excecoes=[excecao("F-auth-1", HOJE - timedelta(days=1))])
        self.assertIn("venceu", " ".join(p.validate(ontem, HOJE)))
        self.assertEqual(p.verdict(regra("F-auth-1"), ontem, HOJE), "bloqueia")

    def test_frase_do_adiamento_vencido(self):
        vence = date(2026, 12, 5)
        self.assertEqual(p.validate(perfil(excecoes=[excecao("F-auth-1", vence)]), HOJE), [
            "o adiamento da regra F-auth-1 venceu em 2026-12-05. "
            "Cumpra a regra ou peça à pessoa que renove pelo /nocode-sdd:profile."])

    def test_o_que_nao_se_adia(self):
        for regra_id in ("K-09", "F-base-3", "F-nada-1"):
            with self.subTest(regra=regra_id):
                problemas = p.validate(perfil(excecoes=[excecao(regra_id, HOJE)]), HOJE)
                self.assertEqual(len(problemas), 1)
                self.assertIn(regra_id, problemas[0])
        for regra_id in ("F-priv-1", "F-reg-1"):
            with self.subTest(regra=regra_id, dados_reais=False):
                self.assertEqual(p.validate(perfil(excecoes=[excecao(regra_id, HOJE)]), HOJE), [])
            with self.subTest(regra=regra_id, dados_reais=True):
                problemas = p.validate(perfil(dados_reais=True, excecoes=[excecao(regra_id, HOJE)]), HOJE)
                self.assertEqual(len(problemas), 1)
                self.assertIn(regra_id, problemas[0])

    def test_excecao_que_a_validacao_recusa_nao_adia_a_regra(self):
        casos = (
            ("K-09", perfil(estagio="piloto", excecoes=[excecao("K-09", HOJE)])),
            ("F-base-3", perfil(excecoes=[excecao("F-base-3", HOJE)])),
            ("F-priv-1", perfil(dados_pessoais=True, dados_reais=True, excecoes=[excecao("F-priv-1", HOJE)])),
            ("F-auth-1", perfil(estagio="piloto", audiencia="externa",
                                excecoes=[{"regra": "F-auth-1", "vence_em": HOJE}])),
            ("F-auth-1", perfil(estagio="piloto", audiencia="externa",
                                excecoes=[excecao("F-auth-1", HOJE, motivo="  ")])),
            ("F-auth-1", perfil(estagio="piloto", audiencia="externa",
                                excecoes=[excecao("F-auth-1", datetime(2099, 1, 1))])),
        )
        for regra_id, novo in casos:
            with self.subTest(regra=regra_id, excecoes=novo["excecoes"]):
                self.assertEqual(p.verdict(regra(regra_id), novo, HOJE), "bloqueia")
                self.assertIsNone(p.active_exception(regra_id, novo, HOJE))

    def test_regra_repetida_e_recusada(self):
        problemas = p.validate(perfil(excecoes=[excecao("F-auth-1", HOJE), excecao("F-auth-1", HOJE)]), HOJE)
        self.assertEqual(len(problemas), 1)
        self.assertIn("F-auth-1", problemas[0])

    def test_motivo_e_data_da_excecao(self):
        for ruim in (excecao("F-auth-1", HOJE, motivo=""), excecao("F-auth-1", HOJE, motivo="  "),
                     excecao("F-auth-1", "2027-01-01"), excecao("F-auth-1", datetime(2027, 1, 1, 8, 0)),
                     {"regra": "F-auth-1", "vence_em": HOJE}, {"regra": "F-auth-1", "motivo": "x"}):
            with self.subTest(excecao=ruim):
                self.assertEqual(len(p.validate(perfil(excecoes=[ruim]), HOJE)), 1)


class PerfilNovoTest(unittest.TestCase):
    def test_perfil_novo_zera_a_3b_como_o_apply(self):
        respostas = attrs(alto_risco=True)
        novo = p.new_profile(respostas, "github", HOJE)
        aplicado = p.apply(None, {"set": respostas, "adiar": None, "retirar": []}, HOJE)
        self.assertIs(novo["atributos"]["alto_risco"], False)
        self.assertEqual(novo["atributos"], aplicado["atributos"])
        self.assertNotIn("F-priv", p.components(novo["atributos"]))
        self.assertIs(respostas["alto_risco"], True)


    def test_apply_do_zero_nao_preenche_a_3b_quando_a_condicao_vale_e_a_resposta_falta(self):
        respostas = attrs(dados_pessoais=True)
        del respostas["alto_risco"]
        aplicado = p.apply(None, {"set": respostas}, HOJE)
        self.assertNotIn("alto_risco", aplicado["atributos"])
        self.assertEqual(len(p.validate(aplicado, HOJE)), 1)


class AvaliadorTest(unittest.TestCase):
    def test_veredito_segue_o_estagio(self):
        self.assertEqual([p.verdict(regra("F-auth-1"), perfil(estagio=e), HOJE) for e in p.PROJECT_STAGES],
                         ["avisa", "bloqueia", "bloqueia", "bloqueia"])
        self.assertEqual([p.verdict(regra("F-oper-4"), perfil(estagio=e), HOJE) for e in p.PROJECT_STAGES],
                         ["avisa", "avisa", "avisa", "bloqueia"])
        self.assertEqual([p.verdict(regra("K-09"), perfil(estagio=e), HOJE) for e in p.PROJECT_STAGES],
                         ["avisa", "bloqueia", "bloqueia", "bloqueia"])

    def test_f_priv_segue_o_dado_real_e_nao_o_estagio(self):
        self.assertEqual(p.verdict(regra("F-priv-1"), perfil(estagio="operado"), HOJE), "avisa")
        self.assertEqual(p.verdict(regra("F-priv-1"), perfil(estagio="rascunho", dados_reais=True), HOJE),
                         "bloqueia")

    def test_adiamento_de_f_priv_vale_com_dado_real_falso(self):
        com = perfil(excecoes=[excecao("F-priv-1", HOJE)])
        self.assertEqual(p.verdict(regra("F-priv-1"), com, HOJE), "adiada")
        self.assertEqual(p.verdict(regra("F-priv-2"), com, HOJE), "avisa")

    def test_regras_ligadas_seguem_os_componentes(self):
        ids = [r["id"] for r, _ in p.linked_rules(perfil(), HOJE)]
        self.assertEqual(ids, ["F-base-1", "F-base-2", "F-base-3", "F-base-4", "F-base-5", "K-09"])
        com_priv = [r["id"] for r, _ in p.linked_rules(perfil(dados_pessoais=True), HOJE)]
        self.assertIn("F-priv-4", com_priv)
        self.assertNotIn("F-priv-5", com_priv)
        self.assertIn("F-priv-5", [r["id"] for r, _ in p.linked_rules(perfil(dados_pessoais=True, alto_risco=True),
                                                                      HOJE)])

    def test_regras_ligadas_vem_na_ordem_do_catalogo_com_veredito(self):
        ligadas = p.linked_rules(perfil(estagio="piloto", audiencia="externa"), HOJE)
        ordem = [r["id"] for r in p.catalog()["regras"]]
        ids = [r["id"] for r, _ in ligadas]
        self.assertEqual(ids, sorted(ids, key=ordem.index))
        self.assertEqual(dict((r["id"], v) for r, v in ligadas)["F-auth-1"], "bloqueia")
        self.assertEqual(dict((r["id"], v) for r, v in ligadas)["F-auth-2"], "avisa")

    def test_regra_adiada_aparece_como_adiada(self):
        ligadas = p.linked_rules(perfil(estagio="piloto", audiencia="externa",
                                        excecoes=[excecao("F-auth-1", HOJE)]), HOJE)
        self.assertEqual(dict((r["id"], v) for r, v in ligadas)["F-auth-1"], "adiada")


class CarregarTest(unittest.TestCase):
    def test_load_le_o_perfil_gravado(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "docs").mkdir()
            (raiz / p.PROFILE).write_text('versao_do_perfil = 1\nestagio = "piloto"\n', encoding="utf-8")
            self.assertEqual(p.load(raiz), {"versao_do_perfil": 1, "estagio": "piloto"})

    def test_load_de_toml_aninhado_demais_levanta_profile_error_com_a_frase_de_formato(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "docs").mkdir()
            (raiz / p.PROFILE).write_text("a = " + "[" * 5000 + "\n", encoding="utf-8")
            with self.assertRaises(p.ProfileError) as ctx:
                p.load(raiz)
            self.assertIn("erro de formato", str(ctx.exception))
            self.assertIn("docs/profile.toml", str(ctx.exception))

    def test_load_sem_arquivo_ou_sem_toml_levanta_profile_error_com_frase(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            with self.assertRaises(p.ProfileError) as ctx:
                p.load(raiz)
            self.assertIn("docs/profile.toml", str(ctx.exception))
            (raiz / "docs").mkdir()
            (raiz / p.PROFILE).write_text("isto = não é toml\n", encoding="utf-8")
            with self.assertRaises(p.ProfileError) as ctx:
                p.load(raiz)
            self.assertIn("docs/profile.toml", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
