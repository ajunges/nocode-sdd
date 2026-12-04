"""Testes do comando freeze e das funções frozen_test_files e first_task_is_freeze."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import KIT, add_change, make_project, run, write_junit  # noqa: E402

sys.path.insert(0, str(KIT / "checks"))
import _lib as lib  # noqa: E402

TASKS_OK = "# Plano\n\n### Task 1: Congelamento do aceite\n\n### Task 2: Implementar\n"
VERMELHO = {"test_ac_0001_01": "failed", "test_ac_0001_02": "failed"}


class FreezeTest(unittest.TestCase):
    def novo_projeto(self, gate1=True, tasks=TASKS_OK):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = make_project(Path(tmp.name).resolve(), branch="change/0001-exemplo")
        c = add_change(p)
        if gate1:
            self.assertEqual(run(p, "approve", "gate1").returncode, 0)
        if tasks is not None:
            (c / "tasks.md").write_text(tasks, encoding="utf-8")
        teste = p / "tests" / "acceptance" / "test_ac_0001.py"
        teste.parent.mkdir(parents=True)
        teste.write_text("# teste de aceite\n", encoding="utf-8")
        return p, c

    def congelamento(self, c):
        return lib.valid_record(lib.load_records(c), "congelamento")

    def assertRecusa(self, p, c, *trechos):
        r = run(p, "freeze")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertNotIn("Traceback", r.stderr)
        for trecho in trechos:
            self.assertIn(trecho, r.stderr)
        self.assertIsNone(self.congelamento(c))
        return r

    def test_congela_quando_todo_criterio_tem_teste_vermelho(self):
        p, c = self.novo_projeto()
        write_junit(p, VERMELHO)
        r = run(p, "freeze")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(r.stdout.strip().splitlines()), 1)
        self.assertEqual(r.stderr, "")
        rec = self.congelamento(c)
        self.assertEqual(rec["criterios"], ["AC-0001-01", "AC-0001-02"])
        self.assertEqual(rec["arquivos"], {
            "changes/0001-exemplo/acceptance.md": lib.sha256_of(c / "acceptance.md"),
            "tests/acceptance/test_ac_0001.py": lib.sha256_of(p / "tests/acceptance/test_ac_0001.py"),
        })

    def test_recusa_criterio_sem_teste_verde_ou_pulado(self):
        casos = {
            "sem teste": {"test_ac_0001_01": "failed"},
            "passou antes da implementação": {"test_ac_0001_01": "failed", "test_ac_0001_02": "passed"},
            "pulado": {"test_ac_0001_01": "failed", "test_ac_0001_02": "skipped"},
        }
        for motivo, resultados in casos.items():
            with self.subTest(motivo):
                p, c = self.novo_projeto()
                write_junit(p, resultados)
                r = self.assertRecusa(p, c, "AC-0001-02")
                self.assertNotIn("AC-0001-01", r.stderr)

    def test_uma_linha_por_criterio_com_problema(self):
        p, c = self.novo_projeto()
        write_junit(p, {"test_ac_0001_01": "passed"})
        r = self.assertRecusa(p, c, "AC-0001-01", "AC-0001-02")
        linhas = r.stderr.strip().splitlines()
        self.assertEqual(len(linhas), 2)
        self.assertTrue(all(linha.startswith("AC-0001-") for linha in linhas))

    def test_criterio_com_teste_vermelho_e_outro_verde_ou_pulado_e_recusado(self):
        for outro in ("passed", "skipped"):
            with self.subTest(outro):
                p, c = self.novo_projeto()
                write_junit(p, {**VERMELHO, "test_ac_0001_01_outro": outro})
                self.assertRecusa(p, c, "AC-0001-01")

    def test_aceita_as_variacoes_do_relatorio(self):
        suite = ('<testsuite><testcase classname="Aceite.AC-0001-01" name="a"><error/></testcase>'
                 '<testcase classname="Aceite.AC-0001-02" name="b"><failure/></testcase></testsuite>')
        dois = ('<testsuites><testsuite><testcase name="test_ac_0001_01"><failure/></testcase>'
                '<testcase name="test_ac_0001_01_b"><failure/></testcase>'
                '<testcase name="test_ac_0001_02"><failure/></testcase></testsuite></testsuites>')
        casos = {
            "raiz testsuite": lambda p: write_junit(p, VERMELHO, root_tag="testsuite"),
            "critério só no classname": lambda p: self.escreve_xml(p, suite),
            "dois testes vermelhos para o mesmo critério": lambda p: self.escreve_xml(p, dois),
        }
        for nome, escreve in casos.items():
            with self.subTest(nome):
                p, c = self.novo_projeto()
                escreve(p)
                r = run(p, "freeze")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIsNotNone(self.congelamento(c))

    def escreve_xml(self, p, xml):
        (p / "reports").mkdir(exist_ok=True)
        (p / "reports" / "acceptance.xml").write_text(xml, encoding="utf-8")

    def test_recusa_plano_que_nao_comeca_pelo_congelamento(self):
        casos = {
            "primeira tarefa é outra": "### Task 1: Criar a função\n### Task 2: Congelamento\n",
            "sem tarefa 1": "# Plano\n\nnada\n",
            "sem tasks.md": None,
        }
        for nome, tasks in casos.items():
            with self.subTest(nome):
                p, c = self.novo_projeto(tasks=tasks)
                write_junit(p, VERMELHO)
                self.assertRecusa(p, c, "tasks.md")

    def test_recusa_sem_gate1_sem_relatorio_e_relatorio_velho(self):
        with self.subTest("sem gate 1"):
            p, c = self.novo_projeto(gate1=False)
            write_junit(p, VERMELHO)
            self.assertRecusa(p, c, "gate 1")
        with self.subTest("sem relatório"):
            p, c = self.novo_projeto()
            self.assertRecusa(p, c, "reports/acceptance.xml")
        with self.subTest("relatório ilegível"):
            p, c = self.novo_projeto()
            self.escreve_xml(p, "<testsuites>")
            self.assertRecusa(p, c, "reports/acceptance.xml")
        with self.subTest("relatório mais velho que o teste de aceite"):
            p, c = self.novo_projeto()
            write_junit(p, VERMELHO)
            agora = time.time()
            os.utime(p / "reports" / "acceptance.xml", (agora - 100, agora - 100))
            os.utime(p / "tests" / "acceptance" / "test_ac_0001.py", (agora - 50, agora - 50))
            self.assertRecusa(p, c, "scripts/accept")
        with self.subTest("relatório igual ou mais novo é aceito"):
            p, c = self.novo_projeto()
            write_junit(p, VERMELHO)
            agora = time.time()
            os.utime(p / "tests" / "acceptance" / "test_ac_0001.py", (agora - 50, agora - 50))
            os.utime(p / "reports" / "acceptance.xml", (agora - 50, agora - 50))
            self.assertEqual(run(p, "freeze").returncode, 0)

    def test_recusa_gate1_com_arquivo_alterado(self):
        p, c = self.novo_projeto()
        write_junit(p, VERMELHO)
        (c / "design.md").write_text("# outro design\n")
        self.assertRecusa(p, c, "design.md")

    def test_recusa_quando_ja_congelado(self):
        p, c = self.novo_projeto()
        write_junit(p, VERMELHO)
        self.assertEqual(run(p, "freeze").returncode, 0)
        antes = (c / "approvals.toml").read_text()
        r = run(p, "freeze")
        self.assertEqual(r.returncode, 1)
        self.assertIn("reabertura", r.stderr)
        self.assertEqual((c / "approvals.toml").read_text(), antes)

    def test_recusa_sem_arquivo_de_teste_de_aceite(self):
        p, c = self.novo_projeto()
        (p / "tests" / "acceptance" / "test_ac_0001.py").unlink()
        write_junit(p, VERMELHO)
        self.assertRecusa(p, c, "tests/acceptance")

    def test_recusa_fora_de_mudanca_e_com_argumento(self):
        with self.subTest("fora de branch de mudança"):
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            p = make_project(Path(tmp.name).resolve())
            r = run(p, "freeze")
            self.assertEqual(r.returncode, 1)
            self.assertIn("change/", r.stderr)
        with self.subTest("com argumento"):
            p, c = self.novo_projeto()
            write_junit(p, VERMELHO)
            r = run(p, "freeze", "x")
            self.assertEqual(r.returncode, 2)
            self.assertIsNone(self.congelamento(c))

    def test_registro_ilegivel_nao_e_sobrescrito(self):
        p, c = self.novo_projeto()
        write_junit(p, VERMELHO)
        (c / "approvals.toml").write_text("[")
        r = run(p, "freeze")
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual((c / "approvals.toml").read_text(), "[")

    def test_arquivo_ignorado_pelo_git_nao_entra_no_congelamento(self):
        p, c = self.novo_projeto()
        (p / ".gitignore").write_text("__pycache__/\n")
        cache = p / "tests" / "acceptance" / "__pycache__"
        cache.mkdir()
        (cache / "x.pyc").write_bytes(b"\0")
        write_junit(p, VERMELHO)
        self.assertEqual(run(p, "freeze").returncode, 0)
        self.assertEqual(set(self.congelamento(c)["arquivos"]), {
            "changes/0001-exemplo/acceptance.md", "tests/acceptance/test_ac_0001.py"})

    def test_recongelar_depois_de_reabrir_aceita_criterio_ja_implementado(self):
        p, c = self.novo_projeto()
        write_junit(p, VERMELHO)
        self.assertEqual(run(p, "freeze").returncode, 0)
        self.assertEqual(run(p, "approve", "reabertura", "gate1", "--motivo", "mudou").returncode, 0)
        self.assertEqual(run(p, "approve", "gate1").returncode, 0)
        with self.subTest("critérios antigos já passando"):
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed"})
            r = run(p, "freeze")
            self.assertEqual(r.returncode, 0, r.stderr)
        with self.subTest("critério novo passando"):
            p, c = self.novo_projeto()
            write_junit(p, VERMELHO)
            self.assertEqual(run(p, "freeze").returncode, 0)
            self.assertEqual(run(p, "approve", "reabertura", "gate1", "--motivo", "mudou").returncode, 0)
            with (c / "acceptance.md").open("a") as f:
                f.write("- AC-0001-03: novo critério\n")
            self.assertEqual(run(p, "approve", "gate1").returncode, 0)
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed",
                            "test_ac_0001_03": "passed"})
            r = run(p, "freeze")
            self.assertEqual(r.returncode, 1)
            self.assertIn("AC-0001-03", r.stderr)
            self.assertNotIn("AC-0001-01", r.stderr)
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "skipped",
                            "test_ac_0001_03": "failed"})
            r = run(p, "freeze")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(self.congelamento(c)["criterios"],
                             ["AC-0001-01", "AC-0001-02", "AC-0001-03"])
        with self.subTest("critério antigo sem teste continua recusado"):
            p, c = self.novo_projeto()
            write_junit(p, VERMELHO)
            self.assertEqual(run(p, "freeze").returncode, 0)
            self.assertEqual(run(p, "approve", "reabertura", "gate1", "--motivo", "m").returncode, 0)
            self.assertEqual(run(p, "approve", "gate1").returncode, 0)
            write_junit(p, {"test_ac_0001_01": "passed"})
            self.assertRecusa(p, c, "AC-0001-02")

    def arquiva_mudanca_antiga(self, p):
        """Mudança arquivada 0000-antigo que congelou tests/acceptance/test_ac_0000.py."""
        antigo = p / "changes" / "archive" / "2026-01-01-0000-antigo"
        antigo.mkdir(parents=True)
        teste = p / "tests" / "acceptance" / "test_ac_0000.py"
        teste.write_text("# teste da mudança anterior\n", encoding="utf-8")
        lib.append_record(antigo, "congelamento",
                          {"tests/acceptance/test_ac_0000.py": lib.sha256_of(teste)},
                          criterios=["AC-0000-01"])
        return antigo

    def test_arquivos_de_mudanca_anterior_nao_entram_no_congelamento(self):
        p, c = self.novo_projeto()
        self.arquiva_mudanca_antiga(p)
        write_junit(p, VERMELHO)
        self.assertEqual(run(p, "freeze").returncode, 0)
        self.assertEqual(set(self.congelamento(c)["arquivos"]), {
            "changes/0001-exemplo/acceptance.md", "tests/acceptance/test_ac_0001.py"})

    def test_arquivo_de_mudanca_anterior_mais_novo_que_o_relatorio_nao_barra(self):
        p, c = self.novo_projeto()
        write_junit(p, VERMELHO)
        antigo = p / "tests" / "acceptance" / "test_ac_0000.py"
        self.arquiva_mudanca_antiga(p)
        futuro = time.time() + 100
        os.utime(antigo, (futuro, futuro))
        self.assertEqual(run(p, "freeze").returncode, 0)


class LibTest(unittest.TestCase):
    def test_first_task_is_freeze(self):
        casos = [
            ("### Task 1: Congelamento do aceite\n", True),
            ("## Tarefa 1 - CONGELAMENTO\n", True),
            ("#### Task 1: congelamento\n### Task 2: x\n", True),
            ("# Plano\n\n### Task 1: Criar a função\n### Task 2: Congelamento\n", False),
            ("### Task 10: Congelamento\n", False),
            ("Task 1: Congelamento\n", False),
            ("", False),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            arquivo = Path(tmp) / "tasks.md"
            for texto, esperado in casos:
                with self.subTest(texto):
                    arquivo.write_text(texto, encoding="utf-8")
                    self.assertIs(lib.first_task_is_freeze(arquivo), esperado)

    def test_frozen_test_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = make_project(Path(tmp).resolve())
            aberta = add_change(p, "0001-a")
            arquivada = p / "changes" / "archive" / "2026-01-01-0002-b"
            arquivada.mkdir(parents=True)
            add_change(p, "0003-c")
            lib.append_record(aberta, "congelamento",
                              {"changes/0001-a/acceptance.md": "h", "tests/acceptance/a.py": "h"},
                              criterios=["AC-0001-01"])
            lib.append_record(arquivada, "congelamento", {"tests/acceptance/b.py": "h"},
                              criterios=["AC-0002-01"])
            self.assertEqual(lib.frozen_test_files(p), {"tests/acceptance/a.py", "tests/acceptance/b.py"})
            self.assertEqual(lib.frozen_test_files(p, exclude="0001-a"), {"tests/acceptance/b.py"})
            lib.append_record(aberta, "reabertura", {}, anula="gate1", motivo="m")
            self.assertEqual(lib.frozen_test_files(p), {"tests/acceptance/b.py"})


if __name__ == "__main__":
    unittest.main()
