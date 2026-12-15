"""Testes dos registros de aprovação (_lib.py) e do comando approve."""
import sys
import tempfile
import tomllib
import unittest
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    KIT, add_change, approve_and_freeze, git, make_project, run, walk_to_gate2, write_junit,
)

sys.path.insert(0, str(KIT / "checks"))
import _lib as lib  # noqa: E402

RELATORIO_OK = "# Relatório\n\nImpedimentos: nenhum\n"


class ApproveTest(unittest.TestCase):
    def novo_projeto(self, branch="change/0001-exemplo"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = make_project(Path(tmp.name).resolve(), branch=branch)
        return p, add_change(p)

    def setUp(self):
        self.p, self.c = self.novo_projeto()

    def registros(self, c=None):
        return lib.load_records(c or self.c)

    def test_gate1_grava_registro_com_hashes(self):
        p, c = self.p, self.c
        self.assertEqual(run(p, "approve", "gate1").returncode, 0)
        rec = tomllib.loads((c / "approvals.toml").read_text())["registro"][0]
        self.assertEqual(rec["tipo"], "gate1")
        self.assertEqual(rec["arquivos"], {
            "changes/0001-exemplo/design.md": lib.sha256_of(c / "design.md"),
            "changes/0001-exemplo/acceptance.md": lib.sha256_of(c / "acceptance.md"),
        })
        self.assertIsNotNone(rec["em"].tzinfo)

    def test_gate1_imprime_uma_linha_no_sucesso(self):
        r = run(self.p, "approve", "gate1")
        self.assertEqual(len(r.stdout.strip().splitlines()), 1)
        self.assertEqual(r.stderr, "")

    def test_gate1_recusa_duvida_em_aberto(self):
        p, c = self.p, self.c
        (c / "design.md").write_text("# X\n[PRECISA ESCLARECER: prazo]\n")
        r = run(p, "approve", "gate1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("PRECISA ESCLARECER", r.stderr)
        self.assertFalse((c / "approvals.toml").exists())

    def test_gate1_recusa_duvida_em_aberto_no_aceite(self):
        (self.c / "acceptance.md").write_text("- AC-0001-01: x\n[PRECISA ESCLARECER: y]\n")
        r = run(self.p, "approve", "gate1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("PRECISA ESCLARECER", r.stderr)

    def test_gate1_recusa_arquivo_ausente(self):
        for nome in ("design.md", "acceptance.md"):
            with self.subTest(nome):
                p, c = self.novo_projeto()
                (c / nome).unlink()
                r = run(p, "approve", "gate1")
                self.assertEqual(r.returncode, 1)
                self.assertIn(nome, r.stderr)
                self.assertFalse((c / "approvals.toml").exists())

    def test_gate1_recusa_sem_criterios_fora_de_mudanca_e_repetido(self):
        with self.subTest("acceptance.md sem critério"):
            p, c = self.novo_projeto()
            (c / "acceptance.md").write_text("# Aceite\n\nnada aqui\n")
            r = run(p, "approve", "gate1")
            self.assertEqual(r.returncode, 1)
            self.assertIn("critério", r.stderr)
            self.assertFalse((c / "approvals.toml").exists())
        with self.subTest("na main"):
            p, c = self.novo_projeto(branch="main")
            r = run(p, "approve", "gate1")
            self.assertEqual(r.returncode, 1)
            self.assertTrue(r.stderr.strip())
            self.assertFalse((c / "approvals.toml").exists())
        with self.subTest("pasta da mudança ausente"):
            p, c = self.novo_projeto(branch="change/0002-outra")
            r = run(p, "approve", "gate1")
            self.assertEqual(r.returncode, 1)
            self.assertIn("0002-outra", r.stderr)
        with self.subTest("segundo gate 1 seguido"):
            p, c = self.novo_projeto()
            self.assertEqual(run(p, "approve", "gate1").returncode, 0)
            r = run(p, "approve", "gate1")
            self.assertEqual(r.returncode, 1)
            self.assertTrue(r.stderr.strip())
            self.assertEqual(len(lib.load_records(c)), 1)

    def test_gate1_uma_linha_de_erro_por_pendencia(self):
        (self.c / "design.md").write_text("[PRECISA ESCLARECER: a]\n")
        (self.c / "acceptance.md").write_text("sem critério\n")
        r = run(self.p, "approve", "gate1")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(r.stderr.strip().splitlines()), 2)
        self.assertNotIn("Traceback", r.stderr)

    def test_roda_de_subpasta_da_copia(self):
        sub = self.p / "scripts"
        self.assertEqual(run(self.p, "approve", "gate1", cwd=sub).returncode, 0)

    def test_roda_em_copia_isolada(self):
        from kit_helpers import add_worktree
        wt = add_worktree(self.p, "change/0002-x")
        add_change(wt, "0002-x", criteria=("AC-0002-01",))
        self.assertEqual(run(wt, "approve", "gate1").returncode, 0)
        self.assertFalse((self.p / "changes" / "0002-x").exists())
        self.assertTrue((wt / "changes" / "0002-x" / "approvals.toml").exists())

    def test_gate2_grava_quando_tudo_confere(self):
        p, c = self.p, self.c
        approve_and_freeze(p, c)
        write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed"})
        (c / "report.md").write_text("# Relatório\n\nImpedimentos: nenhum\n")
        self.assertEqual(run(p, "approve", "gate2").returncode, 0)
        self.assertEqual(lib.valid_record(lib.load_records(c), "gate2")["arquivos"],
                         {"changes/0001-exemplo/report.md": lib.sha256_of(c / "report.md")})

    def test_walk_to_gate2(self):
        walk_to_gate2(self.p, self.c)
        self.assertIsNotNone(lib.valid_record(self.registros(), "gate2"))

    def test_gate2_recusa(self):
        def verde(p, c):
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed"})
            (c / "report.md").write_text(RELATORIO_OK)

        def sem_congelamento(p, c):
            self.assertEqual(run(p, "approve", "gate1").returncode, 0)
            verde(p, c)

        def sem_gate1(p, c):
            verde(p, c)

        def vermelho(p, c):
            approve_and_freeze(p, c)
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "failed"})
            (c / "report.md").write_text(RELATORIO_OK)

        def sem_teste(p, c):
            approve_and_freeze(p, c)
            write_junit(p, {"test_ac_0001_01": "passed"})
            (c / "report.md").write_text(RELATORIO_OK)

        def pulado(p, c):
            approve_and_freeze(p, c)
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "skipped"})
            (c / "report.md").write_text(RELATORIO_OK)

        def sem_relatorio_de_teste(p, c):
            approve_and_freeze(p, c)
            (c / "report.md").write_text(RELATORIO_OK)

        def sem_report_md(p, c):
            approve_and_freeze(p, c)
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed"})

        def impedimento(p, c):
            approve_and_freeze(p, c)
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed"})
            (c / "report.md").write_text("# Relatório\n\nImpedimentos:\n- falta X\n")

        def aceite_alterado(p, c):
            approve_and_freeze(p, c)
            verde(p, c)
            (c / "acceptance.md").write_text("# Aceite\n- AC-0001-01: x\n- AC-0001-02: y\n")

        def teste_congelado_alterado(p, c):
            approve_and_freeze(p, c)
            verde(p, c)
            (p / "tests" / "acceptance" / "test_ac_0001.py").write_text("# mexido\n")

        def design_alterado(p, c):
            approve_and_freeze(p, c)
            verde(p, c)
            (c / "design.md").write_text("# outro design\n")

        casos = {
            "sem congelamento": sem_congelamento,
            "sem gate 1": sem_gate1,
            "critério vermelho no relatório": vermelho,
            "critério sem teste": sem_teste,
            "critério pulado": pulado,
            "sem reports/acceptance.xml": sem_relatorio_de_teste,
            "sem report.md": sem_report_md,
            "report.md com impedimento": impedimento,
            "acceptance.md alterado depois do gate 1": aceite_alterado,
            "teste congelado alterado": teste_congelado_alterado,
            "design.md alterado depois do gate 1": design_alterado,
        }
        for nome, preparar in casos.items():
            with self.subTest(nome):
                p, c = self.novo_projeto()
                preparar(p, c)
                r = run(p, "approve", "gate2")
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertTrue(r.stderr.strip())
                self.assertNotIn("Traceback", r.stderr)
                self.assertIsNone(lib.valid_record(lib.load_records(c), "gate2"))

    def gate2_com_relatorio(self, texto):
        p, c = self.novo_projeto()
        approve_and_freeze(p, c)
        write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed"})
        (c / "report.md").write_text(texto)
        return p, c, run(p, "approve", "gate2")

    def test_gate2_aceita_linha_de_impedimentos_no_fim_mesmo_com_linhas_em_branco(self):
        p, c, r = self.gate2_com_relatorio("# Relatório\n\nImpedimentos: nenhum\n\n  \n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIsNotNone(lib.valid_record(lib.load_records(c), "gate2"))

    def test_gate2_com_impedimento_manda_verificar_de_novo_e_nao_editar_o_relatorio(self):
        p, c, r = self.gate2_com_relatorio("# Relatório\n\nImpedimentos:\n- falta X\n")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("rode a verificação de novo", r.stderr)
        self.assertNotIn("atualize o relatório", r.stderr)

    def test_gate2_recusa_linha_de_impedimentos_fora_do_fim(self):
        casos = {
            "no meio, com lista no fim": "Impedimentos: nenhum\n\nImpedimentos:\n- falta X\n",
            "seguida de outro parágrafo": "Impedimentos: nenhum\n\nMas ainda falta X.\n",
        }
        for nome, texto in casos.items():
            with self.subTest(nome):
                p, c, r = self.gate2_com_relatorio(texto)
                self.assertEqual(r.returncode, 1)
                self.assertIn("Impedimentos: nenhum", r.stderr)
                self.assertIn("implementação", r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertIsNone(lib.valid_record(lib.load_records(c), "gate2"))

    def test_gate2_recusa_criterio_com_um_teste_verde_e_um_vermelho(self):
        p, c = self.p, self.c
        approve_and_freeze(p, c)
        write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_01_outro": "failed",
                        "test_ac_0001_02": "passed"})
        (c / "report.md").write_text(RELATORIO_OK)
        r = run(p, "approve", "gate2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("AC-0001-01", r.stderr)
        self.assertIsNone(lib.valid_record(self.registros(), "gate2"))

    def test_gate2_recusa_quando_ja_aprovado(self):
        p, c = self.p, self.c
        walk_to_gate2(p, c)
        antes = (c / "approvals.toml").read_text()
        r = run(p, "approve", "gate2")
        self.assertEqual(r.returncode, 1)
        self.assertIn("reabertura", r.stderr)
        self.assertEqual((c / "approvals.toml").read_text(), antes)

    def test_segunda_reabertura_seguida_do_mesmo_estagio_e_recusada(self):
        p, c = self.p, self.c
        approve_and_freeze(p, c)
        self.assertEqual(run(p, "approve", "reabertura", "gate1", "--motivo", "a").returncode, 0)
        antes = (c / "approvals.toml").read_text()
        r = run(p, "approve", "reabertura", "gate1", "--motivo", "b")
        self.assertEqual(r.returncode, 1)
        self.assertEqual((c / "approvals.toml").read_text(), antes)

    def test_congelamento_nao_volta_depois_de_reabrir_e_aprovar_o_gate1(self):
        p, c = self.p, self.c
        approve_and_freeze(p, c)
        self.assertEqual(run(p, "approve", "reabertura", "gate1", "--motivo", "a").returncode, 0)
        self.assertEqual(run(p, "approve", "gate1").returncode, 0)
        self.assertIsNone(lib.valid_record(self.registros(), "congelamento"))

    def test_gate2_recusa_xml_ilegivel(self):
        p, c = self.p, self.c
        approve_and_freeze(p, c)
        (p / "reports").mkdir()
        (p / "reports" / "acceptance.xml").write_text("<testsuites>")
        (c / "report.md").write_text(RELATORIO_OK)
        r = run(p, "approve", "gate2")
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stderr)

    def test_reabertura_anula_o_estagio_e_os_seguintes(self):
        p, c = self.p, self.c
        approve_and_freeze(p, c)
        r = run(p, "approve", "reabertura", "gate1", "--motivo", "mudou o prazo")
        self.assertEqual(r.returncode, 0)
        recs = lib.load_records(c)
        self.assertIsNone(lib.valid_record(recs, "gate1"))
        self.assertIsNone(lib.valid_record(recs, "congelamento"))
        self.assertEqual(recs[-1]["anula"], "gate1")
        self.assertEqual(recs[-1]["motivo"], "mudou o prazo")
        self.assertEqual(recs[-1]["arquivos"], {})
        self.assertEqual(run(p, "approve", "gate1").returncode, 0)   # pode aprovar de novo

    def test_reabertura_do_gate2_preserva_os_anteriores(self):
        p, c = self.p, self.c
        walk_to_gate2(p, c)
        r = run(p, "approve", "reabertura", "gate2", "--motivo", "relatório refeito")
        self.assertEqual(r.returncode, 0)
        recs = lib.load_records(c)
        self.assertIsNone(lib.valid_record(recs, "gate2"))
        self.assertIsNotNone(lib.valid_record(recs, "gate1"))
        self.assertIsNotNone(lib.valid_record(recs, "congelamento"))

    def test_reabertura_aceita_motivo_com_igual(self):
        approve_and_freeze(self.p, self.c)
        r = run(self.p, "approve", "reabertura", "congelamento", "--motivo=mudou")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.registros()[-1]["motivo"], "mudou")

    def test_reabertura_recusa_estagio_sem_registro_valido(self):
        r = run(self.p, "approve", "reabertura", "gate1", "--motivo", "x")
        self.assertEqual(r.returncode, 1)
        self.assertTrue(r.stderr.strip())
        self.assertFalse((self.c / "approvals.toml").exists())

    def test_reabertura_sem_motivo_e_uso_errado(self):
        p = self.p
        self.assertEqual(run(p, "approve", "reabertura", "gate1").returncode, 2)
        casos = {
            "motivo vazio": ("reabertura", "gate1", "--motivo", ""),
            "sem estágio": ("reabertura", "--motivo", "x"),
            "estágio desconhecido": ("reabertura", "gate9", "--motivo", "x"),
            "subcomando desconhecido": ("aprovar",),
            "sem subcomando": (),
            "argumento a mais": ("gate1", "extra"),
        }
        for nome, args in casos.items():
            with self.subTest(nome):
                r = run(p, "approve", *args)
                self.assertEqual(r.returncode, 2)
                self.assertTrue(r.stderr.strip())
                self.assertNotIn("Traceback", r.stderr)

    def test_registro_ilegivel_nao_e_sobrescrito(self):
        p, c = self.p, self.c
        (c / "approvals.toml").write_text("isto não é toml [")
        r = run(p, "approve", "gate1")
        self.assertEqual(r.returncode, 1)
        self.assertEqual((c / "approvals.toml").read_text(), "isto não é toml [")

    def test_registro_com_formato_errado_nao_e_sobrescrito(self):
        textos = {
            "tipo desconhecido": '[[registro]]\ntipo = "xyz"\nem = 2026-12-03T14:20:00-03:00\n[registro.arquivos]\n',
            "em como texto": '[[registro]]\ntipo = "gate1"\nem = "ontem"\n[registro.arquivos]\n',
            "sem arquivos": '[[registro]]\ntipo = "gate1"\nem = 2026-12-03T14:20:00-03:00\n',
            "registro não é lista": 'registro = 1\n',
        }
        for nome, texto in textos.items():
            with self.subTest(nome):
                p, c = self.novo_projeto()
                (c / "approvals.toml").write_text(texto)
                r = run(p, "approve", "gate1")
                self.assertEqual(r.returncode, 1)
                self.assertEqual((c / "approvals.toml").read_text(), texto)

    def test_registros_so_acrescentam(self):
        p, c = self.p, self.c
        approve_and_freeze(p, c)
        antes = (c / "approvals.toml").read_text()
        run(p, "approve", "reabertura", "gate1", "--motivo", "x")
        depois = (c / "approvals.toml").read_text()
        self.assertTrue(depois.startswith(antes))


class RecordsLibTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = make_project(Path(tmp.name).resolve())
        self.c = add_change(self.p)

    def test_sem_arquivo_lista_vazia(self):
        self.assertEqual(lib.load_records(self.c), [])

    def test_ida_e_volta_com_escape(self):
        motivo = 'aspas " barra \\ linha\nnova\ttab é ção'
        lib.append_record(self.c, "gate1", {'changes/a "b".md': "ab"})
        lib.append_record(self.c, "reabertura", {}, anula="gate1", motivo=motivo)
        lib.append_record(self.c, "congelamento", {"x": "y"}, criterios=["AC-0001-01"])
        recs = lib.load_records(self.c)
        self.assertEqual(recs[0]["arquivos"], {'changes/a "b".md': "ab"})
        self.assertEqual(recs[1]["motivo"], motivo)
        self.assertEqual(recs[1]["arquivos"], {})
        self.assertEqual(recs[2]["criterios"], ["AC-0001-01"])
        self.assertIsInstance(recs[0]["em"], datetime)
        self.assertIsNotNone(recs[0]["em"].tzinfo)

    def test_append_nao_reescreve_o_que_ja_existe(self):
        lib.append_record(self.c, "gate1", {"a": "1"})
        antes = (self.c / "approvals.toml").read_text()
        lib.append_record(self.c, "gate2", {"b": "2"})
        self.assertTrue((self.c / "approvals.toml").read_text().startswith(antes))

    def test_cada_linha_de_arquivo_leva_a_marca_do_gitleaks_e_a_leitura_nao_muda(self):
        # Registro antigo (sem a marca) e registro novo (com ela) no mesmo arquivo: a leitura é a mesma.
        em = "2026-12-03T14:20:00-03:00"
        antigo = f'[[registro]]\ntipo = "gate1"\nem = {em}\n[registro.arquivos]\n"a/test_api.py" = "11"\n'
        (self.c / "approvals.toml").write_text(antigo, encoding="utf-8")
        lib.append_record(self.c, "congelamento", {"tests/acceptance/test_api_receitas.py": "22", "b": "33"},
                          criterios=["AC-0001-01"])
        texto = (self.c / "approvals.toml").read_text(encoding="utf-8")
        self.assertTrue(texto.startswith(antigo))
        novo = texto[len(antigo):].split("[registro.arquivos]\n", 1)[1].splitlines()
        self.assertEqual(len(novo), 2)
        for linha in novo:
            self.assertTrue(linha.endswith('"  # gitleaks:allow'), linha)
        self.assertNotIn("gitleaks:allow", texto[:len(antigo)])
        recs = lib.load_records(self.c)
        self.assertEqual(recs[0]["arquivos"], {"a/test_api.py": "11"})
        self.assertEqual(recs[1]["arquivos"], {"tests/acceptance/test_api_receitas.py": "22", "b": "33"})
        self.assertEqual(recs[1]["criterios"], ["AC-0001-01"])

    def test_append_recusa_arquivo_ilegivel(self):
        (self.c / "approvals.toml").write_text("[")
        with self.assertRaises(lib.ApprovalsError):
            lib.append_record(self.c, "gate1", {})
        self.assertEqual((self.c / "approvals.toml").read_text(), "[")

    def test_load_recusa_formato_errado(self):
        em = "2026-12-03T14:20:00-03:00"
        textos = [
            "[",
            "outra = 1\n",
            "registro = 1\n",
            f'[[registro]]\ntipo = "xyz"\nem = {em}\n[registro.arquivos]\n',
            '[[registro]]\ntipo = "gate1"\nem = "x"\n[registro.arquivos]\n',
            f'[[registro]]\ntipo = "gate1"\nem = {em}\n',
            f'[[registro]]\ntipo = "gate1"\nem = {em}\n[registro.arquivos]\na = 1\n',
            f'[[registro]]\ntipo = "reabertura"\nem = {em}\n[registro.arquivos]\n',
            f'[[registro]]\ntipo = "reabertura"\nem = {em}\nanula = "gate1"\n[registro.arquivos]\n',
            f'[[registro]]\ntipo = "reabertura"\nem = {em}\nanula = "gate1"\nmotivo = 1\n[registro.arquivos]\n',
            f'[[registro]]\ntipo = "congelamento"\nem = {em}\n[registro.arquivos]\n',
            f'[[registro]]\ntipo = "congelamento"\nem = {em}\ncriterios = []\n[registro.arquivos]\n',
            f'[[registro]]\ntipo = "congelamento"\nem = {em}\ncriterios = [1]\n[registro.arquivos]\n',
        ]
        for texto in textos:
            with self.subTest(texto):
                (self.c / "approvals.toml").write_text(texto)
                with self.assertRaises(lib.ApprovalsError):
                    lib.load_records(self.c)

    def test_valid_record(self):
        lib.append_record(self.c, "gate1", {"a": "1"})
        lib.append_record(self.c, "congelamento", {"b": "2"}, criterios=["AC-0001-01"])
        lib.append_record(self.c, "gate2", {"c": "3"})
        recs = lib.load_records(self.c)
        self.assertEqual(lib.valid_record(recs, "gate2")["arquivos"], {"c": "3"})
        lib.append_record(self.c, "reabertura", {}, anula="congelamento", motivo="m")
        recs = lib.load_records(self.c)
        self.assertIsNotNone(lib.valid_record(recs, "gate1"))
        self.assertIsNone(lib.valid_record(recs, "congelamento"))
        self.assertIsNone(lib.valid_record(recs, "gate2"))
        lib.append_record(self.c, "congelamento", {"b": "9"}, criterios=["AC-0001-01"])
        recs = lib.load_records(self.c)
        self.assertEqual(lib.valid_record(recs, "congelamento")["arquivos"], {"b": "9"})
        self.assertIsNone(lib.valid_record(recs, "gate2"))

    def test_recorded_path(self):
        root, c = self.p, self.c
        self.assertEqual(lib.recorded_path(root, c, "changes/0001-exemplo/design.md"),
                         c / "design.md")
        self.assertEqual(lib.recorded_path(root, c, "tests/acceptance/test_ac_0001.py"),
                         root / "tests/acceptance/test_ac_0001.py")
        arquivada = root / "changes" / "archive" / "2026-12-04-0001-exemplo"
        self.assertEqual(
            lib.recorded_path(root, arquivada, "changes/0001-exemplo/design.md"),
            arquivada / "design.md")
        self.assertEqual(
            lib.recorded_path(root, arquivada, "tests/acceptance/test_ac_0001.py"),
            root / "tests/acceptance/test_ac_0001.py")

    def test_changed_files(self):
        lib.append_record(self.c, "gate1", {
            "changes/0001-exemplo/design.md": lib.sha256_of(self.c / "design.md"),
            "changes/0001-exemplo/acceptance.md": lib.sha256_of(self.c / "acceptance.md"),
            "changes/0001-exemplo/sumiu.md": "00",
        })
        rec = lib.load_records(self.c)[0]
        self.assertEqual(lib.changed_files(self.p, self.c, rec),
                         ["changes/0001-exemplo/sumiu.md"])
        (self.c / "design.md").write_text("outro\n")
        self.assertEqual(lib.changed_files(self.p, self.c, rec),
                         ["changes/0001-exemplo/design.md", "changes/0001-exemplo/sumiu.md"])

    def test_criteria_ids(self):
        f = self.c / "acceptance.md"
        f.write_text("AC-0001-02 e AC-0001-01\nAC-0001-02 de novo; AC-0002-01; AC-0001-123\n")
        self.assertEqual(lib.criteria_ids(f, "0001"), ["AC-0001-02", "AC-0001-01"])

    def test_junit_results(self):
        xml = """<?xml version="1.0"?>
<testsuites><testsuite name="a"><testsuite name="b">
<testcase classname="tests.acceptance.test_ac_0001" name="test_ac_0001_01"/>
<testcase name="test_AC-0001-01_outro"><failure/></testcase>
<testcase name="test_ac_0001_02"><skipped/></testcase>
<testcase name="test_ac_0001_03"><error/></testcase>
<testcase name="test_sem_criterio"/>
</testsuite></testsuite></testsuites>"""
        f = self.p / "r.xml"
        f.write_text(xml)
        self.assertEqual(lib.junit_results(f), {
            "AC-0001-01": ["passed", "failed"],
            "AC-0001-02": ["skipped"],
            "AC-0001-03": ["failed"],
        })
        self.assertEqual(lib.REPORT, "reports/acceptance.xml")


if __name__ == "__main__":
    unittest.main()
