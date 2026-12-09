"""Testes do catálogo de perguntas e de regras do perfil (kit/checks)."""
import re
import unittest

import kit_helpers  # noqa: F401  (põe kit/checks no sys.path)
import _profile as p

ROOT = kit_helpers.ROOT

ATRIBUTOS = {
    "audiencia": {"eu", "equipe", "externa"}, "interface": {True, False},
    "dados_pessoais": {True, False}, "alto_risco": {True, False},
    "multi_cliente": {True, False}, "dinheiro": {True, False},
    "ia": {"nao", "interna", "exposta"}, "disponibilidade": {"nada", "incomodo", "critica"},
    "dados_insubstituiveis": {True, False}, "distribuido": {True, False},
    "horizonte": {"semanas", "meses", "anos"}, "regulado": {True, False},
}
COMPONENTES = ["F-base", "F-priv", "F-auth", "F-tenant", "F-dados", "F-oper", "F-money",
               "F-llm", "F-dist", "F-ux", "F-perf", "F-reg", "F-long"]
ANEXO = ROOT / "docs" / "design" / "v1" / "02a-regras-por-componente.md"
LINHA_DO_ANEXO = re.compile(r"^\| ((?:F-[a-z]+-\d+)|K-09) \(([^)]+)\) \| [^|]+ \| ([^|]+?) \|")


def regras():
    return {r["id"]: r for r in p.catalog()["regras"]}


class CatalogoTest(unittest.TestCase):
    def test_sao_onze_perguntas_e_a_3b_na_ordem(self):
        self.assertEqual([q["numero"] for q in p.catalog()["perguntas"]],
                         ["1", "2", "3", "3b", "4", "5", "6", "7", "8", "9", "10", "11"])

    def test_atributos_e_valores_sao_os_do_design(self):
        self.assertEqual({a: set(v) for a, v in p.attribute_values().items()}, ATRIBUTOS)

    def test_toda_pergunta_tem_texto_e_rotulos(self):
        for q in p.catalog()["perguntas"]:
            with self.subTest(pergunta=q["numero"]):
                self.assertTrue(q["texto"].strip())
                rotulos = [o["rotulo"] for o in q["opcao"]]
                self.assertGreaterEqual(len(rotulos), 2)
                self.assertTrue(all(r.strip() for r in rotulos))
                self.assertEqual(len(set(rotulos)), len(rotulos))

    def test_so_a_3b_e_condicional(self):
        cond = [q for q in p.catalog()["perguntas"] if "so_se" in q]
        self.assertEqual([(q["numero"], q["so_se"], q["senao"]) for q in cond],
                         [("3b", {"dados_pessoais": True}, False)])

    def test_pergunta_condicional_tem_uma_so_condicao_com_valor_simples(self):
        for q in p.catalog()["perguntas"]:
            if "so_se" in q:
                with self.subTest(pergunta=q["numero"]):
                    self.assertEqual(len(q["so_se"]), 1)
                    ((nome, valor),) = q["so_se"].items()
                    self.assertIn(nome, ATRIBUTOS)
                    self.assertNotIsInstance(valor, (list, dict))
                    self.assertIn("senao", q)

    def test_texto_provisorio_e_declarado_na_primeira_linha_depois_da_licenca(self):
        linhas = (kit_helpers.KIT / "checks" / "questions.toml").read_text(encoding="utf-8").splitlines()
        self.assertIn("SPDX-License-Identifier: MIT", linhas[0])
        self.assertIn("provisório", linhas[2])

    def test_estagios_na_ordem_e_com_nome(self):
        self.assertEqual(p.PROJECT_STAGES, ("rascunho", "piloto", "lancado", "operado"))
        self.assertEqual(p.stage_name("lancado"), "lançado")
        self.assertEqual(p.REAL_DATA, "dado_real")

    def test_componentes_sao_os_treze_do_design_na_ordem(self):
        componentes = p.catalog()["componentes"]
        self.assertEqual([c["codigo"] for c in componentes], COMPONENTES)
        self.assertEqual([c["codigo"] for c in componentes if c.get("sempre")], ["F-base"])
        for c in componentes:
            self.assertTrue(c["nome"].strip() and c["cobre"].strip())

    def test_gatilhos_so_citam_atributos_valores_e_componentes_que_existem(self):
        for g in p.catalog()["gatilhos"]:
            with self.subTest(quando=g["quando"]):
                for atributo, valor in g["quando"].items():
                    aceitos = ATRIBUTOS[atributo]
                    for v in (valor if isinstance(valor, list) else [valor]):
                        self.assertTrue(any(type(v) is type(a) and v == a for a in aceitos), (atributo, v))
                self.assertTrue(g["liga"])
                self.assertLessEqual(set(g["liga"]), set(COMPONENTES))

    def test_gatilhos_sao_os_da_secao_01(self):
        tabela = [(g["quando"], g["liga"]) for g in p.catalog()["gatilhos"]]
        self.assertEqual(tabela, [
            ({"audiencia": "externa"}, ["F-auth"]),
            ({"interface": True}, ["F-ux"]),
            ({"dados_pessoais": True}, ["F-priv"]),
            ({"alto_risco": True}, ["F-priv"]),
            ({"multi_cliente": True}, ["F-tenant", "F-auth"]),
            ({"dinheiro": True}, ["F-money", "F-auth", "F-dados"]),
            ({"ia": "exposta"}, ["F-llm"]),
            ({"disponibilidade": "critica"}, ["F-oper"]),
            ({"dados_insubstituiveis": True}, ["F-dados"]),
            ({"distribuido": True}, ["F-dist"]),
            ({"horizonte": ["meses", "anos"]}, ["F-long"]),
            ({"audiencia": "externa", "disponibilidade": "critica"}, ["F-perf"]),
            ({"regulado": True}, ["F-reg", "F-oper", "F-dados"]),
        ])

    def test_todo_componente_fora_da_baseline_tem_gatilho_e_ao_menos_duas_regras(self):
        ligados = {c for g in p.catalog()["gatilhos"] for c in g["liga"]}
        for c in COMPONENTES[1:]:
            with self.subTest(componente=c):
                self.assertIn(c, ligados)
                regras_do_componente = [i for i in regras() if i.startswith(f"{c}-")]
                self.assertGreaterEqual(len(regras_do_componente), 2)

    def test_ids_das_regras_sao_unicos_e_seguem_o_componente(self):
        ids = [r["id"] for r in p.catalog()["regras"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids[-1], "K-09")
        for i in ids:
            with self.subTest(regra=i):
                if i != "K-09":
                    m = re.fullmatch(r"(F-[a-z]+)-\d+", i)
                    self.assertTrue(m)
                    self.assertIn(m.group(1), COMPONENTES)

    def test_bloqueia_em_e_um_estagio_ou_dado_real_so_em_f_priv(self):
        for i, r in regras().items():
            with self.subTest(regra=i):
                if r["bloqueia_em"] == p.REAL_DATA:
                    self.assertTrue(i.startswith("F-priv-"))
                else:
                    self.assertIn(r["bloqueia_em"], p.PROJECT_STAGES)
        priv = [r for i, r in regras().items() if i.startswith("F-priv-")]
        self.assertEqual({r["bloqueia_em"] for r in priv}, {p.REAL_DATA})

    def test_so_e_conferida_por_script_a_regra_que_tem_script(self):
        self.assertEqual({r["id"] for r in p.catalog()["regras"] if r["sensor"] == "computacional"},
                         {"F-base-4", "F-base-5", "K-09"})
        self.assertEqual({r["sensor"] for r in p.catalog()["regras"]}, {"computacional", "inferencial"})

    def test_estagios_fixados_pelo_design(self):
        regra = regras()
        self.assertEqual(regra["K-09"]["bloqueia_em"], "piloto")
        self.assertEqual({r["bloqueia_em"] for i, r in regra.items() if i.startswith("F-base-")}, {"rascunho"})
        self.assertEqual({regra[i]["bloqueia_em"] for i in ("F-oper-3", "F-oper-4")}, {"operado"})
        self.assertEqual(regra["F-priv-5"]["quando"], {"alto_risco": True})

    def test_anexo_02a_e_rules_toml_dizem_o_mesmo(self):
        regra = regras()
        no_anexo = set()
        for linha in ANEXO.read_text(encoding="utf-8").splitlines():
            m = LINHA_DO_ANEXO.match(linha)
            if not m:
                continue
            i, nome, estagio = m.groups()
            no_anexo.add(i)
            with self.subTest(regra=i):
                self.assertIn(i, regra)
                self.assertEqual(regra[i]["nome"], nome)
                self.assertEqual(p.stage_name(regra[i]["bloqueia_em"]) if regra[i]["bloqueia_em"] != p.REAL_DATA
                                 else "dado real", estagio)
        self.assertEqual(no_anexo, set(regra))
        self.assertEqual(len(no_anexo), 37)


if __name__ == "__main__":
    unittest.main()
