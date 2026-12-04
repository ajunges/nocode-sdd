"""Testes dos comandos archive e verify."""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    add_change, approve_and_freeze, git, make_project, run, walk_to_gate2, write_check, write_junit,
)

VERDE = {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed"}


class ArchiveVerifyBase(unittest.TestCase):
    def novo_projeto(self, branch="change/0001-exemplo", com_mudanca=True):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = make_project(Path(tmp.name).resolve(), branch=branch)
        if not com_mudanca:
            return p, None
        return p, add_change(p)

    def destino(self, p):
        return p / "changes" / "archive" / f"{date.today().isoformat()}-0001-exemplo"


class ArchiveTest(ArchiveVerifyBase):
    def test_archive_move_a_pasta_e_nao_faz_commit(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        antes = git(p, "rev-parse", "HEAD").stdout
        r = run(p, "archive")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.destino(p) / "approvals.toml").exists())
        self.assertFalse(c.exists())
        self.assertIn("R  changes/0001-exemplo/design.md -> ", git(p, "status", "--porcelain").stdout)
        self.assertEqual(git(p, "rev-parse", "HEAD").stdout, antes)
        self.assertEqual(r.stdout.strip(), self.destino(p).relative_to(p).as_posix())

    def test_archive_poe_no_indice_os_arquivos_ainda_nao_rastreados(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)  # approvals.toml e report.md não foram commitados
        self.assertEqual(run(p, "archive").returncode, 0)
        indice = git(p, "diff", "--cached", "--name-only").stdout
        self.assertIn("approvals.toml", indice)
        self.assertIn("report.md", indice)
        self.assertEqual(git(p, "ls-files", "--others", "--exclude-standard", "changes").stdout, "")

    def test_archive_recusa_sem_gate2(self):
        p, c = self.novo_projeto()
        approve_and_freeze(p, c)
        r = run(p, "archive")
        self.assertEqual(r.returncode, 1)
        self.assertIn("gate 2", r.stderr)
        self.assertTrue(c.exists())

    def test_archive_recusa_gate_ou_congelamento_ausente(self):
        p, c = self.novo_projeto()
        r = run(p, "archive")
        self.assertEqual(r.returncode, 1)
        for estagio in ("gate 1", "congelamento", "gate 2"):
            self.assertIn(estagio, r.stderr)
        self.assertTrue(c.exists())

    def test_archive_recusa_arquivo_alterado_depois_de_aprovado(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        (c / "report.md").write_text("# mexi depois\n", encoding="utf-8")
        r = run(p, "archive")
        self.assertEqual(r.returncode, 1)
        self.assertIn("changes/0001-exemplo/report.md", r.stderr)
        self.assertTrue(c.exists())

    def test_archive_recusa_fora_de_branch_de_mudanca(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        git(p, "checkout", "-b", "outra")
        r = run(p, "archive")
        self.assertEqual(r.returncode, 1)
        self.assertIn("change/<id>", r.stderr)
        self.assertTrue(c.exists())

    def test_archive_recusa_sem_pasta_ou_ja_arquivada(self):
        p, c = self.novo_projeto(com_mudanca=False)
        r = run(p, "archive")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Não encontrei", r.stderr)
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        self.assertEqual(run(p, "archive").returncode, 0)
        r = run(p, "archive")
        self.assertEqual(r.returncode, 1)
        self.assertIn("já está arquivada", r.stderr)

    def test_archive_recusa_destino_existente(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        self.destino(p).mkdir(parents=True)
        r = run(p, "archive")
        self.assertEqual(r.returncode, 1)
        self.assertIn("destino já existe", r.stderr)
        self.assertTrue(c.exists())

    def test_archive_recusa_argumento(self):
        p, c = self.novo_projeto()
        self.assertEqual(run(p, "archive", "x").returncode, 2)


class VerifyTest(ArchiveVerifyBase):
    def test_verify_passa_sem_mudancas_e_com_mudanca_integra(self):
        p, _ = self.novo_projeto(branch="main", com_mudanca=False)
        r = run(p, "verify")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        p, c = self.novo_projeto()
        approve_and_freeze(p, c)
        r = run(p, "verify")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_verify_acusa_arquivo_alterado_depois_de_aprovado(self):
        p, c = self.novo_projeto()
        approve_and_freeze(p, c)
        (p / "tests/acceptance/test_ac_0001.py").write_text("# afrouxado\n")
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn("0001-exemplo: tests/acceptance/test_ac_0001.py", r.stderr)
        self.assertIn("congelamento", r.stderr)

    def test_verify_acusa_arquivo_removido(self):
        p, c = self.novo_projeto()
        approve_and_freeze(p, c)
        (c / "design.md").unlink()
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn("0001-exemplo: changes/0001-exemplo/design.md", r.stderr)

    def test_verify_confere_mudanca_arquivada_pelo_caminho_novo(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        run(p, "archive")
        self.assertEqual(run(p, "verify").returncode, 0)
        (self.destino(p) / "report.md").write_text("# mexi\n", encoding="utf-8")
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn("0001-exemplo: changes/0001-exemplo/report.md", r.stderr)
        self.assertNotIn(date.today().isoformat(), r.stderr)

    def test_verify_acusa_check_que_deixou_de_chamar_o_verify(self):
        p, _ = self.novo_projeto(branch="main", com_mudanca=False)
        write_check(p, "exit 0")
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn("projeto: scripts/check não chama", r.stderr)
        (p / "scripts" / "check").unlink()
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn("projeto: scripts/check não existe", r.stderr)

    def test_verify_registro_ilegivel(self):
        p, c = self.novo_projeto()
        (c / "approvals.toml").write_text("[[registro")
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn("0001-exemplo: registro de aprovações ilegível", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_verify_recusa_argumento_desconhecido(self):
        p, _ = self.novo_projeto(branch="main", com_mudanca=False)
        self.assertEqual(run(p, "verify", "--x").returncode, 2)
        self.assertEqual(run(p, "verify", "--entrega", "--entrega").returncode, 2)


class VerifyEntregaTest(ArchiveVerifyBase):
    def test_verify_entrega(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        with self.subTest("mudança da branch ainda não arquivada"):
            r = run(p, "verify", "--entrega")
            self.assertEqual(r.returncode, 1)
            self.assertIn("0001-exemplo: a mudança não está arquivada", r.stderr)
        self.assertEqual(run(p, "archive").returncode, 0)
        with self.subTest("arquivada sem critério verde no relatório"):
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "failed"})
            r = run(p, "verify", "--entrega")
            self.assertEqual(r.returncode, 1)
            self.assertIn("0001-exemplo: AC-0001-02 tem teste que não passou", r.stderr)
            write_junit(p, {"test_ac_0001_01": "passed"})
            r = run(p, "verify", "--entrega")
            self.assertEqual(r.returncode, 1)
            self.assertIn("0001-exemplo: AC-0001-02 não tem nenhum teste", r.stderr)
        with self.subTest("arquivada sem relatório"):
            (p / "reports" / "acceptance.xml").unlink()
            r = run(p, "verify", "--entrega")
            self.assertEqual(r.returncode, 1)
            self.assertIn("projeto: o relatório", r.stderr)
        with self.subTest("arquivada e relatório verde"):
            write_junit(p, VERDE)
            r = run(p, "verify", "--entrega")
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        with self.subTest("na main, sem mudança ativa e relatório verde"):
            git(p, "add", "changes", "tests")
            git(p, "commit", "-m", "Entrega")
            git(p, "checkout", "main")
            git(p, "merge", "--no-edit", "change/0001-exemplo")
            r = run(p, "verify", "--entrega")
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "skipped"})
            self.assertEqual(run(p, "verify", "--entrega").returncode, 1)

    def test_verify_entrega_exige_gate2_da_mudanca_ativa(self):
        p, c = self.novo_projeto()
        approve_and_freeze(p, c)
        write_junit(p, VERDE)
        git(p, "mv", "changes/0001-exemplo", "changes/archive-tmp")
        (p / "changes" / "archive").mkdir()
        git(p, "mv", "changes/archive-tmp", str(self.destino(p).relative_to(p)))
        r = run(p, "verify", "--entrega")
        self.assertEqual(r.returncode, 1)
        self.assertIn("0001-exemplo: o gate 2 não está aprovado", r.stderr)

    def test_verify_entrega_na_ci_usa_github_head_ref(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        git(p, "add", "-A")
        git(p, "commit", "-m", "Mudança pronta")
        git(p, "checkout", "--detach")
        env = {"GITHUB_HEAD_REF": "change/0001-exemplo"}
        r = run(p, "verify", "--entrega", env=env)
        self.assertEqual(r.returncode, 1)
        self.assertIn("0001-exemplo: a mudança não está arquivada", r.stderr)
        self.assertEqual(run(p, "archive", env=env).returncode, 0)
        r = run(p, "verify", "--entrega", env=env)
        self.assertEqual((r.returncode, r.stderr), (0, ""))


if __name__ == "__main__":
    unittest.main()
