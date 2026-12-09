"""Teste de ponta a ponta: duas mudanças em sequência, só com os scripts reais."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import KIT, add_change, git, make_project, run, write_junit  # noqa: E402

sys.path.insert(0, str(KIT / "checks"))
import _lib as lib  # noqa: E402

TASKS = "# Plano\n\n### Task 1: Congelamento do aceite\n"


class CycleTest(unittest.TestCase):
    def ok(self, p, script, *args, env=None):
        r = run(p, script, *args, env=env)
        self.assertEqual(r.returncode, 0, f"{script} {' '.join(args)}: {r.stderr}")
        return r

    def test_ciclo_completo_de_duas_mudancas(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = make_project(Path(tmp.name).resolve(), branch="change/0001-a", hooks=True)

        # 1. gate 1, teste de aceite vermelho e congelamento
        c1 = add_change(p, "0001-a")
        self.ok(p, "approve", "gate1")
        teste1 = p / "tests" / "acceptance" / "test_ac_0001.py"
        teste1.parent.mkdir(parents=True)
        teste1.write_text("# aceite 0001\n", encoding="utf-8")
        git(p, "add", str(teste1))
        git(p, "commit", "-m", "Teste de aceite 0001")
        (c1 / "tasks.md").write_text(TASKS, encoding="utf-8")
        write_junit(p, {"test_ac_0001_01": "failed", "test_ac_0001_02": "failed"})
        self.ok(p, "freeze")
        self.ok(p, "verify")

        # 2. verde, gate 2 e arquivamento
        write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed"})
        (c1 / "report.md").write_text("# Relatório\n\nImpedimentos: nenhum\n", encoding="utf-8")
        self.ok(p, "approve", "gate2")
        self.ok(p, "archive")
        git(p, "add", "-A")
        git(p, "commit", "-m", "Mudança 0001 pronta")

        # 3. CI do pull request: HEAD destacado
        git(p, "checkout", "--detach")
        r = self.ok(p, "verify", "--entrega", env={"GITHUB_HEAD_REF": "change/0001-a"})
        self.assertEqual((r.stdout, r.stderr), ("", ""))

        # 4. depois do merge, na main
        git(p, "checkout", "main")
        git(p, "merge", "--ff-only", "change/0001-a")
        self.ok(p, "verify", "--entrega")

        # 5. segunda mudança sobre a primeira arquivada
        git(p, "checkout", "-b", "change/0002-b")
        c2 = add_change(p, "0002-b", criteria=("AC-0002-01",))
        self.ok(p, "approve", "gate1")
        teste2 = p / "tests" / "acceptance" / "test_ac_0002.py"
        teste2.write_text("# aceite 0002\n", encoding="utf-8")
        (c2 / "tasks.md").write_text(TASKS, encoding="utf-8")
        git(p, "add", str(teste2), str(c2 / "tasks.md"))
        git(p, "commit", "-m", "Teste de aceite 0002 e tarefas")
        write_junit(p, {
            "test_ac_0001_01": "passed", "test_ac_0001_02": "passed",
            "test_ac_0002_01": "failed",
        })
        self.ok(p, "freeze")
        congelamento = lib.valid_record(lib.load_records(c2), "congelamento")
        self.assertIn("tests/acceptance/test_ac_0002.py", congelamento["arquivos"])
        self.assertNotIn("tests/acceptance/test_ac_0001.py", congelamento["arquivos"])

        # 6. a segunda mudança ainda não foi entregue
        self.ok(p, "verify")
        r = run(p, "verify", "--entrega")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("0002-b: a mudança ainda não foi arquivada", r.stderr)
        self.assertIn("AC-0002-01", r.stderr)


if __name__ == "__main__":
    unittest.main()
