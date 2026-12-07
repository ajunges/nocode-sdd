"""Testes do comando `profile` do kit: perguntas, leitura do perfil e cálculo de mudanças."""
import json
import tempfile
import tomllib
import unittest
from datetime import date, timedelta
from pathlib import Path

import kit_helpers as h
from kit_helpers import PROFILE_ANSWERS, add_worktree, make_project, profile_cli, save_profile, section, write_profile

ONTEM = date.today() - timedelta(days=1)
ADIAR_AUTH = ["--adiar", "F-auth-1", "--motivo", "docs/adr/0002-x.md", "--vence", "2099-01-01"]


def excecao(regra, vence_em, motivo="docs/adr/0001-x.md"):
    return {"regra": regra, "motivo": motivo, "vence_em": vence_em}


class ProfileCliTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.p = make_project(self.tmp)
        write_profile(self.p)

    def perfil_do_projeto(self):
        return tomllib.loads((self.p / "docs" / "profile.toml").read_text(encoding="utf-8"))

    def assertRecusa(self, r, codigo, trecho=None):
        self.assertEqual((r.returncode, r.stdout), (codigo, ""), r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertTrue(r.stderr.strip())
        if trecho:
            self.assertIn(trecho, r.stderr)

    # perguntas

    def test_questions_traz_as_doze_na_ordem_e_o_valor_de_cada_opcao(self):
        saida = profile_cli(self.p, "questions").stdout
        self.assertLess(saida.index("Pergunta 1 "), saida.index("Pergunta 3b "))
        self.assertIn("[externa]", saida)
        self.assertIn("[true]", saida)
        self.assertEqual(saida.count("Pergunta "), 12)

    def test_questions_diz_quando_a_3b_e_feita(self):
        bloco = section(profile_cli(self.p, "questions").stdout, "Pergunta 3b ")
        self.assertIn("pergunta 3", bloco)
        self.assertIn("Sim", bloco.split("Só se pergunta")[1].split("\n")[0])

    def test_questions_funciona_fora_de_repositorio(self):
        fora = self.tmp / "fora"
        fora.mkdir()
        r = profile_cli(self.p, "questions", cwd=fora)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Pergunta 11 ", r.stdout)

    # show e rules

    def test_show_mostra_estagio_respostas_e_componentes_com_a_origem(self):
        write_profile(self.p, dinheiro=True)
        saida = profile_cli(self.p, "show").stdout
        for trecho in ("rascunho", "F-money (Dinheiro)", "pergunta 5", "F-base"):
            self.assertIn(trecho, saida)
        self.assertNotIn("F-llm", saida)

    def test_show_mostra_o_rotulo_das_respostas_e_os_adiamentos_com_a_data(self):
        write_profile(self.p, audiencia="externa", excecoes=[excecao("F-auth-1", date(2099, 1, 1))])
        saida = profile_cli(self.p, "show").stdout
        self.assertIn("Clientes, parceiros ou o público", saida)
        self.assertNotIn("[externa]", saida)
        self.assertRegex(saida, r"F-auth-1 \(modelo de acesso\): até 2099-01-01")
        self.assertIn("docs/adr/0001-x.md", saida)

    def test_rules_marca_cada_regra_com_o_veredito(self):
        write_profile(self.p, audiencia="externa", estagio="piloto")
        saida = profile_cli(self.p, "rules").stdout
        self.assertRegex(saida, r"F-auth-1 .*bloqueia")
        self.assertRegex(saida, r"F-auth-2 .*avisa, bloqueia a partir de lançado")
        self.assertRegex(saida, r"K-09 .*conferida por script")
        self.assertNotRegex(saida, r"F-base-1 .*conferida por script")

    def test_rules_de_adiada_diz_ate_quando_e_o_motivo(self):
        write_profile(self.p, audiencia="externa", estagio="piloto", excecoes=[excecao("F-auth-1", date(2099, 1, 1))])
        self.assertRegex(profile_cli(self.p, "rules").stdout, r"F-auth-1 .*adiada até 2099-01-01: docs/adr/0001-x\.md")

    def test_show_e_rules_funcionam_com_adiamento_vencido_e_avisam_no_erro_padrao(self):
        write_profile(self.p, audiencia="externa", excecoes=[excecao("F-auth-1", ONTEM)])
        for comando in ("show", "rules"):
            r = profile_cli(self.p, comando)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("venceu", r.stderr)
            self.assertTrue(r.stdout)

    def test_show_e_rules_nao_quebram_com_excecoes_do_tipo_errado(self):
        texto = (self.p / "docs" / "profile.toml").read_text(encoding="utf-8")
        save_profile(self.p, texto.replace("versao_do_perfil = 1", "versao_do_perfil = 1\nexcecoes = 3"))
        for comando in ("show", "rules"):
            r = profile_cli(self.p, comando)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn("Traceback", r.stderr)
            self.assertIn("excecoes", r.stderr)

    def test_show_e_rules_nao_quebram_com_excecao_incompleta_ou_com_data_e_hora(self):
        casos = (
            ("sem motivo", '[[excecoes]]\nregra = "F-auth-1"\nvence_em = 2099-01-01\n', "sem motivo", "motivo"),
            ("data e hora", '[[excecoes]]\nregra = "F-auth-1"\nmotivo = "x"\nvence_em = 2099-01-01T00:00:00\n',
             "data inválida", "vence_em"),
        )
        for nome, bloco, no_show, no_erro in casos:
            write_profile(self.p, audiencia="externa", estagio="piloto")
            texto = (self.p / "docs" / "profile.toml").read_text(encoding="utf-8")
            save_profile(self.p, texto + "\n" + bloco)
            for comando in ("show", "rules"):
                with self.subTest(caso=nome, comando=comando):
                    r = profile_cli(self.p, comando)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
                    self.assertIn(no_erro, r.stderr)
                    self.assertNotIn("None", r.stdout)
                    if comando == "show":
                        self.assertIn(no_show, r.stdout)
                    else:
                        self.assertRegex(r.stdout, r"F-auth-1 .*Veredito: bloqueia")

    def test_show_e_rules_sem_as_respostas_saem_com_1(self):
        save_profile(self.p, 'versao_do_perfil = 1\nestagio = "rascunho"\nentrega = "github"\ndecidido_em = 2026-12-06\n')
        for comando in ("show", "rules", "check"):
            self.assertRecusa(profile_cli(self.p, comando), 1, "respostas das perguntas de negócio")

    def test_comandos_do_projeto_fora_de_repositorio_saem_com_2(self):
        fora = self.tmp / "fora"
        fora.mkdir()
        for args in (("show",), ("rules",), ("check",), ("diff",), ("render", "--set", "estagio=piloto")):
            with self.subTest(args=args):
                self.assertRecusa(profile_cli(self.p, *args, cwd=fora), 2, "dentro do projeto")

    # diff

    def test_diff_de_resposta_mostra_o_que_liga_e_o_que_passa_a_exigir(self):
        r = profile_cli(self.p, "diff", "--set", "dinheiro=true")
        for trecho in ("F-money", "F-auth", "F-dados", "F-money-1", "pergunta 5"):
            self.assertIn(trecho, r.stdout)
        self.assertIn("de Não para Sim", section(r.stdout, "Respostas que mudam"))
        self.assertIn("F-money-1", section(r.stdout, "Componentes que ligam"))

    def test_diff_de_estagio_mostra_o_que_passa_a_bloquear_e_o_inverso(self):
        write_profile(self.p, audiencia="externa")
        saida = profile_cli(self.p, "diff", "--set", "estagio=piloto").stdout
        self.assertIn("F-auth-1", section(saida, "passam a bloquear"))
        self.assertIn("de rascunho para piloto", section(saida, "Estágio"))
        write_profile(self.p, audiencia="externa", estagio="piloto")
        saida = profile_cli(self.p, "diff", "--set", "estagio=rascunho").stdout
        self.assertIn("F-auth-1", section(saida, "deixam de bloquear"))
        self.assertEqual(section(saida, "passam a bloquear"), "")

    def test_diff_que_desliga_componente(self):
        write_profile(self.p, dinheiro=True)
        saida = profile_cli(self.p, "diff", "--set", "dinheiro=false").stdout
        desligam = section(saida, "desligam")
        self.assertIn("F-money (Dinheiro)", desligam)
        self.assertIn("F-auth", desligam)
        self.assertIn("F-dados", desligam)
        self.assertEqual(section(saida, "Componentes que ligam"), "")

    def test_responder_nao_a_pergunta_3_zera_a_3b_e_desliga_f_priv(self):
        write_profile(self.p, dados_pessoais=True, alto_risco=True)
        texto = profile_cli(self.p, "render", "--set", "dados_pessoais=false").stdout
        self.assertFalse(tomllib.loads(texto)["atributos"]["alto_risco"])
        self.assertIn("F-priv", section(profile_cli(self.p, "diff", "--set", "dados_pessoais=false").stdout, "desligam"))

    def test_diff_sem_mudanca_diz_que_nada_muda(self):
        r = profile_cli(self.p, "diff")
        self.assertEqual((r.returncode, r.stdout), (0, "Nada muda.\n"))
        r = profile_cli(self.p, "diff", "--set", "estagio=rascunho", "--set", "dinheiro=false")
        self.assertEqual(r.stdout, "Nada muda.\n")

    def test_diff_adiar_mostra_a_regra_que_deixa_de_bloquear(self):
        write_profile(self.p, audiencia="externa", estagio="piloto")
        saida = profile_cli(self.p, "diff", *ADIAR_AUTH).stdout
        self.assertIn("F-auth-1 (modelo de acesso)", section(saida, "deixam de bloquear"))

    def test_diff_e_render_concordam_sobre_haver_mudanca(self):
        antigo = excecao("F-auth-1", date(2098, 1, 1), "motivo antigo")
        casos = (
            ("adiamento novo de regra que só avisa", dict(audiencia="externa"), ADIAR_AUTH, True),
            ("data renovada", dict(audiencia="externa", excecoes=[antigo]),
             ["--adiar", "F-auth-1", "--motivo", "motivo antigo", "--vence", "2099-01-01"], True),
            ("só o motivo muda", dict(audiencia="externa", excecoes=[antigo]),
             ["--adiar", "F-auth-1", "--motivo", "motivo novo", "--vence", "2098-01-01"], True),
            ("adiamento retirado de regra que não bloqueava", dict(audiencia="externa", excecoes=[antigo]),
             ["--retirar", "F-auth-1"], True),
            ("mesmo adiamento de novo", dict(audiencia="externa", excecoes=[antigo]),
             ["--adiar", "F-auth-1", "--motivo", "motivo antigo", "--vence", "2098-01-01"], False),
            ("resposta que não muda", {}, ["--set", "dinheiro=false"], False),
        )
        for nome, perfil, args, muda in casos:
            with self.subTest(caso=nome):
                write_profile(self.p, **perfil)
                antes = self.perfil_do_projeto()
                render = tomllib.loads(profile_cli(self.p, "render", "--data", "2026-12-06", *args).stdout)
                antes.pop("decidido_em"), render.pop("decidido_em")
                saida = profile_cli(self.p, "diff", "--data", "2026-12-06", *args).stdout
                self.assertEqual(antes != render, muda)
                self.assertEqual(saida != "Nada muda.\n", muda, saida)

    def test_diff_mostra_os_adiamentos_que_mudam(self):
        antigo = excecao("F-auth-1", date(2098, 1, 1), "motivo antigo")
        write_profile(self.p, audiencia="externa")
        novo = section(profile_cli(self.p, "diff", *ADIAR_AUTH).stdout, "Adiamentos que mudam")
        self.assertIn("F-auth-1 (modelo de acesso): novo adiamento até 2099-01-01. Motivo: docs/adr/0002-x.md", novo)
        write_profile(self.p, audiencia="externa", excecoes=[antigo])
        renovado = section(profile_cli(self.p, "diff", *ADIAR_AUTH).stdout, "Adiamentos que mudam")
        self.assertIn("de até 2098-01-01 (motivo antigo) para até 2099-01-01 (docs/adr/0002-x.md)", renovado)
        retirado = section(profile_cli(self.p, "diff", "--retirar", "F-auth-1").stdout, "Adiamentos que mudam")
        self.assertIn("F-auth-1 (modelo de acesso): adiamento retirado (era até 2098-01-01)", retirado)

    def test_diff_novo_parte_do_zero_e_funciona_fora_de_repositorio(self):
        fora = self.tmp / "fora"
        fora.mkdir()
        respostas = self.tmp / "respostas.json"
        respostas.write_text(json.dumps({"atributos": {**PROFILE_ANSWERS, "dinheiro": True}}), encoding="utf-8")
        r = profile_cli(self.p, "diff", "--novo", "--answers", str(respostas), cwd=fora)
        self.assertEqual(r.returncode, 0, r.stderr)
        ligam = section(r.stdout, "Componentes que ligam")
        self.assertIn("F-money (Dinheiro)", ligam)
        self.assertIn("F-base (", ligam)
        self.assertIn("F-base-1", ligam)
        self.assertIn("K-09", ligam)
        self.assertIn("Pergunta 5", r.stdout)
        self.assertEqual(section(r.stdout, "Estágio"), "")
        render = profile_cli(self.p, "render", "--novo", "--answers", str(respostas), "--data", "2026-12-06", cwd=fora)
        perfil = tomllib.loads(render.stdout)
        self.assertEqual((perfil["estagio"], perfil["entrega"], perfil["dados_reais"], perfil["atributos"]["dinheiro"]),
                         ("rascunho", "github", False, True))
        self.assertEqual(perfil["decidido_em"], date(2026, 12, 6))

    def test_novo_recusa_a_3b_que_falta_quando_a_condicao_vale(self):
        respostas = self.tmp / "respostas.json"
        atributos = {**PROFILE_ANSWERS, "dados_pessoais": True}
        del atributos["alto_risco"]
        respostas.write_text(json.dumps({"atributos": atributos}), encoding="utf-8")
        for comando in ("diff", "render"):
            with self.subTest(comando=comando):
                self.assertRecusa(profile_cli(self.p, comando, "--novo", "--answers", str(respostas)), 1, "3b")

    def test_diff_novo_nao_confere_os_sensores_do_projeto_em_que_roda(self):
        pendente = make_project(self.tmp / "pendente", configured=False)
        write_profile(pendente)
        respostas = self.tmp / "respostas.json"
        respostas.write_text(json.dumps({"atributos": PROFILE_ANSWERS}), encoding="utf-8")
        mudanca = profile_cli(pendente, "diff", "--set", "estagio=piloto")
        self.assertIn("bloquearia agora", mudanca.stdout)
        novo = profile_cli(pendente, "diff", "--novo", "--answers", str(respostas))
        self.assertEqual(novo.returncode, 0, novo.stderr)
        self.assertNotIn("bloquearia agora", novo.stdout)

    def test_novo_exige_answers(self):
        self.assertRecusa(profile_cli(self.p, "render", "--novo"), 2, "--answers")

    # render

    def test_render_e_estavel_e_volta_ao_mesmo_perfil(self):
        texto = profile_cli(self.p, "render", "--set", "estagio=piloto", "--data", "2026-12-06").stdout
        self.assertEqual(tomllib.loads(texto)["estagio"], "piloto")
        save_profile(self.p, texto)
        self.assertEqual(profile_cli(self.p, "render", "--data", "2026-12-06").stdout, texto)
        self.assertIn("# pergunta 3b", texto)
        self.assertIn("/nocode-sdd:profile", texto.splitlines()[0])

    def test_render_nunca_escreve_o_perfil(self):
        antes = (self.p / "docs" / "profile.toml").read_bytes()
        profile_cli(self.p, "render", "--set", "estagio=operado")
        self.assertEqual((self.p / "docs" / "profile.toml").read_bytes(), antes)

    def test_render_preserva_adiamentos_e_limitacoes_com_aspas_e_acentos(self):
        motivo = 'Decisão "provisória": ver docs/adr/0003-ação.md\nsegunda linha'
        write_profile(self.p, audiencia="externa", excecoes=[excecao("F-auth-1", date(2099, 1, 1), motivo)])
        texto = (self.p / "docs" / "profile.toml").read_text(encoding="utf-8")
        texto += '\n[[limitacoes]]\ndescricao = "A branch principal não é protegida \\"ainda\\""\ndesde = 2026-12-01\n'
        save_profile(self.p, texto)
        perfil = tomllib.loads(profile_cli(self.p, "render", "--data", "2026-12-06").stdout)
        self.assertEqual(perfil["excecoes"], [excecao("F-auth-1", date(2099, 1, 1), motivo)])
        self.assertEqual(perfil["limitacoes"],
                         [{"descricao": 'A branch principal não é protegida "ainda"', "desde": date(2026, 12, 1)}])

    def test_adiar_substitui_e_retirar_remove(self):
        write_profile(self.p, audiencia="externa", excecoes=[excecao("F-auth-1", date(2098, 1, 1)),
                                                              excecao("F-auth-2", date(2098, 2, 2))])
        texto = profile_cli(self.p, "render", *ADIAR_AUTH).stdout
        self.assertEqual(tomllib.loads(texto)["excecoes"],
                         [excecao("F-auth-1", date(2099, 1, 1), "docs/adr/0002-x.md"), excecao("F-auth-2", date(2098, 2, 2))])
        texto = profile_cli(self.p, "render", "--retirar", "F-auth-1", "--retirar", "F-auth-2").stdout
        self.assertNotIn("excecoes", tomllib.loads(texto))

    def test_adiamento_vencido_pode_ser_renovado_ou_retirado(self):
        write_profile(self.p, audiencia="externa", excecoes=[excecao("F-auth-1", ONTEM)])
        self.assertEqual(profile_cli(self.p, "check").returncode, 1)
        self.assertEqual(profile_cli(self.p, "render", "--retirar", "F-auth-1").returncode, 0)
        renova = ["--adiar", "F-auth-1", "--motivo", "docs/adr/0002-x.md", "--vence", "2099-01-01"]
        r = profile_cli(self.p, "render", *renova)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(profile_cli(self.p, "rules").returncode, 0)

    def test_adiamento_com_data_no_passado_e_recusado_com_1(self):
        r = profile_cli(self.p, "render", "--adiar", "F-priv-1", "--motivo", "docs/adr/0001-x.md", "--vence", "2020-01-01")
        self.assertRecusa(r, 1, "venceu")

    def test_perfil_da_fase_2_vira_completo_com_as_doze_respostas(self):
        save_profile(self.p, 'versao_do_perfil = 1\nestagio = "piloto"\nentrega = "local"\ndecidido_em = 2026-12-06\n')
        self.assertEqual(profile_cli(self.p, "show").returncode, 1)
        respostas = self.tmp / "respostas.json"
        respostas.write_text(json.dumps({"atributos": PROFILE_ANSWERS}), encoding="utf-8")
        r = profile_cli(self.p, "render", "--answers", str(respostas))
        self.assertEqual(r.returncode, 0, r.stderr)
        perfil = tomllib.loads(r.stdout)
        self.assertEqual((perfil["estagio"], perfil["entrega"], perfil["dados_reais"]), ("piloto", "local", False))
        self.assertEqual(perfil["atributos"], PROFILE_ANSWERS)
        diff = profile_cli(self.p, "diff", "--answers", str(respostas))
        self.assertEqual(diff.returncode, 0, diff.stderr)
        self.assertIn("sem resposta", diff.stdout)
        self.assertEqual(section(diff.stdout, "Componentes que ligam"), "")
        self.assertRecusa(profile_cli(self.p, "render", "--set", "dinheiro=true"), 1, "Falta a resposta")

    def test_ligar_dado_real_com_adiamento_de_f_priv_exige_retirar_no_mesmo_comando(self):
        write_profile(self.p, dados_pessoais=True, excecoes=[excecao("F-priv-1", date(2099, 1, 1))])
        self.assertRecusa(profile_cli(self.p, "render", "--set", "dados_reais=true"), 1, "F-priv-1")
        r = profile_cli(self.p, "render", "--set", "dados_reais=true", "--retirar", "F-priv-1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(tomllib.loads(r.stdout)["dados_reais"])

    def test_mudanca_invalida_e_recusada_sem_nada_na_saida(self):
        for args in (["--set", "interface=sim"], ["--set", "cor=azul"], ["--set", "estagio=producao"],
                     ["--adiar", "K-09", "--motivo", "docs/adr/0001-x.md", "--vence", "2099-01-01"],
                     ["--adiar", "F-base-1", "--motivo", "docs/adr/0001-x.md", "--vence", "2099-01-01"],
                     ["--adiar", "F-nada-1", "--motivo", "docs/adr/0001-x.md", "--vence", "2099-01-01"],
                     ["--adiar", "F-auth-1", "--motivo", "docs/adr/0001-x.md", "--vence", "ontem"],
                     ["--adiar", "F-auth-1", "--motivo", "docs/adr/0001-x.md", "--vence", "2026-02-30"],
                     ["--adiar", "F-auth-1", "--vence", "2099-01-01"], ["--motivo", "x"],
                     ["--retirar", "F-auth-1"], ["--data", "amanhã"], ["--set", "semigual"], ["--nada"], ["--set"],
                     ["--answers", "nao-existe.json"]):
            with self.subTest(args=args):
                self.assertRecusa(profile_cli(self.p, "render", *args), 2)
        for args in (["--set", "cor=azul"], ["--adiar", "F-auth-1", "--vence", "2099-01-01"]):
            with self.subTest(args=args, comando="diff"):
                self.assertRecusa(profile_cli(self.p, "diff", *args), 2)

    def test_answers_so_aceita_respostas_das_perguntas(self):
        for chave, valor in (("estagio", "operado"), ("dados_reais", True), ("cor", "azul")):
            arquivo = self.tmp / "respostas.json"
            arquivo.write_text(json.dumps({"atributos": {**PROFILE_ANSWERS, chave: valor}}), encoding="utf-8")
            for comando in ("render", "diff"):
                with self.subTest(chave=chave, comando=comando):
                    self.assertRecusa(profile_cli(self.p, comando, "--answers", str(arquivo)), 2, chave)

    def test_recusa_lista_os_valores_aceitos(self):
        self.assertRecusa(profile_cli(self.p, "render", "--set", "estagio=producao"), 2, '"rascunho", "piloto"')
        self.assertRecusa(profile_cli(self.p, "render", "--set", "audiencia=todos"), 2, '"externa"')
        self.assertRecusa(profile_cli(self.p, "render", "--set", "cor=azul"), 2, "audiencia")

    def test_answers_com_formato_errado_e_recusado(self):
        for nome, conteudo in (("lixo.json", "{"), ("sem.json", "{}"), ("lista.json", '{"atributos": []}'),
                               ("lista2.json", "[]")):
            arquivo = self.tmp / nome
            arquivo.write_text(conteudo, encoding="utf-8")
            with self.subTest(arquivo=nome):
                self.assertRecusa(profile_cli(self.p, "render", "--answers", str(arquivo)), 2)

    def test_uso_errado_sai_com_2(self):
        for args in ((), ("nada",), ("questions", "extra"), ("show", "--set", "x=1")):
            with self.subTest(args=args):
                self.assertRecusa(profile_cli(self.p, *args), 2, "Uso:")

    # perfil ilegível e cópias

    def test_check_acusa_perfil_ilegivel_sem_traceback(self):
        ilegiveis = {
            "toml quebrado": "isto = não é toml\n".encode(),
            "utf-8 inválido": b'estagio = "\xff\xfe"\n',
            "tipo errado": b'versao_do_perfil = 1\nestagio = 3\nentrega = "github"\ndados_reais = "x"\n'
                           b'decidido_em = "ontem"\n[atributos]\ninterface = "sim"\n',
        }
        for nome, conteudo in ilegiveis.items():
            (self.p / "docs" / "profile.toml").write_bytes(conteudo)
            for comando in ("check", "show", "rules"):
                with self.subTest(arquivo=nome, comando=comando):
                    r = profile_cli(self.p, comando)
                    self.assertRecusa(r, 1)
                    self.assertNotIn(str(self.tmp), r.stderr)
        r = profile_cli(self.p, "check")
        self.assertGreater(len(r.stderr.strip().splitlines()), 3)

    def test_diff_e_render_acusam_arquivo_que_nao_abre(self):
        (self.p / "docs" / "profile.toml").write_bytes(b"isto = nao e toml\n")
        for comando in ("diff", "render"):
            self.assertRecusa(profile_cli(self.p, comando), 1, "erro de formato na linha 1")
        (self.p / "docs" / "profile.toml").unlink()
        self.assertRecusa(profile_cli(self.p, "render"), 1, "não existe")

    def test_le_o_perfil_da_copia_em_que_roda(self):
        copia = add_worktree(self.p, "change/0001-x")
        write_profile(copia, estagio="operado")
        self.assertIn("Estágio: operado", profile_cli(self.p, "show", cwd=copia).stdout)
        self.assertIn("Estágio: rascunho", profile_cli(self.p, "show").stdout)
        sub = copia / "scripts"
        self.assertIn("Estágio: operado", profile_cli(self.p, "show", cwd=sub).stdout)

    def test_rodar_o_comando_nao_deixa_pycache_no_kit(self):
        for args in (("questions",), ("show",), ("rules",), ("check",), ("diff", "--set", "dinheiro=true")):
            profile_cli(self.p, *args)
        self.assertEqual(list(h.KIT.rglob("__pycache__")), [])
        self.assertEqual(list((self.p / "scripts").rglob("__pycache__")), [])


if __name__ == "__main__":
    unittest.main()
