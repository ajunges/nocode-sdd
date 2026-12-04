"""Testes da regra de confirmação da pessoa do `pretool` (arquivos sensíveis e `approve`)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    add_change, add_worktree, make_project, pretool, run,
)

RODA_SOZINHO = "roda sozinho"
SEM_AVISO = "modo de permissão"


class ConfirmRuleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.p = make_project(self.tmp, branch="change/0001-exemplo")
        self.c = add_change(self.p)
        tmp2 = tempfile.TemporaryDirectory()
        self.addCleanup(tmp2.cleanup)
        self.tmp2 = Path(tmp2.name).resolve()
        tmp3 = tempfile.TemporaryDirectory()
        self.addCleanup(tmp3.cleanup)
        self.fora = Path(tmp3.name).resolve()

    def test_arquivos_sensiveis_pedem_confirmacao(self):
        p = self.p
        for rel in ("AGENTS.md", "CLAUDE.md", ".claude/settings.json", "scripts/check",
                    "scripts/checks/pretool", ".githooks/pre-commit",
                    ".github/workflows/pr.yml", "docs/product.md", "docs/profile.toml",
                    "components.toml"):
            decisao, motivo = pretool(p, "Edit", {"file_path": str(p / rel)})
            self.assertEqual(decisao, "ask", rel)
            self.assertIn(rel, motivo)

    def test_notebook_e_write_tambem_pedem(self):
        p = self.p
        self.assertEqual(pretool(p, "NotebookEdit", {"notebook_path": str(p / "AGENTS.md")})[0], "ask")
        self.assertEqual(pretool(p, "Write", {"file_path": str(p / "scripts" / "novo")})[0], "ask")

    def test_maiusculas_diferentes_tambem_pedem(self):
        p = self.p
        for rel in ("agents.md", ".Claude/settings.json", "Scripts/check"):
            decisao, motivo = pretool(p, "Edit", {"file_path": str(p / rel)})
            self.assertEqual(decisao, "ask", rel)
            self.assertIn(rel, motivo)

    def test_leitura_nao_pede(self):
        self.assertIsNone(pretool(self.p, "Read", {"file_path": str(self.p / "AGENTS.md")})[0])

    def test_pasta_das_copias_isoladas_nao_e_sensivel(self):
        p = self.p
        wt = add_worktree(p, "change/0002-x")
        self.assertIsNone(pretool(p, "Write", {"file_path": str(wt / "src/app.py")})[0])
        self.assertEqual(pretool(p, "Edit", {"file_path": str(wt / "AGENTS.md")})[0], "ask")

    def test_approve_pede_confirmacao_com_a_frase_do_gate(self):
        p = self.p
        decisao, motivo = pretool(p, "Bash", {"command": "scripts/checks/approve gate1"})
        self.assertEqual(decisao, "ask")
        self.assertIn("gate 1 da mudança 0001-exemplo", motivo)
        decisao, motivo = pretool(p, "Bash", {"command": "./scripts/checks/approve gate2"})
        self.assertEqual(decisao, "ask")
        self.assertIn("gate 2 da mudança 0001-exemplo", motivo)
        decisao, motivo = pretool(
            p, "Bash", {"command": 'scripts/checks/approve reabertura gate1 --motivo "mudou o prazo"'})
        self.assertEqual(decisao, "ask")
        self.assertIn("Reabrir uma aprovação da mudança 0001-exemplo", motivo)

    def test_approve_encadeado_ou_fora_da_forma_e_negado(self):
        p = self.p
        for cmd in ("cd ../outra && scripts/checks/approve gate1",
                    "scripts/checks/approve gate1; scripts/checks/approve gate2",
                    "scripts/checks/approve reabertura gate1 --motivo x && scripts/checks/approve gate1",
                    "ls scripts/checks/approve", "sh scripts/checks/approve gate1",
                    "scripts/checks/approve",
                    f"{p}/scripts/checks/approve gate1",
                    './scripts/checks/approve reabertura gate1 --motivo "mudou; o prazo"'):
            decisao, motivo = pretool(p, "Bash", {"command": cmd})
            self.assertEqual(decisao, "deny", cmd)
            self.assertIn(RODA_SOZINHO, motivo)

    def test_approve_de_subpasta_e_negado(self):
        p = self.p
        (p / "src").mkdir()
        decisao, motivo = pretool(p, "Bash", {"command": "scripts/checks/approve gate1"}, cwd=p / "src")
        self.assertEqual(decisao, "deny")
        self.assertIn(RODA_SOZINHO, motivo)

    def test_approve_na_main_e_negado(self):
        main = make_project(self.tmp2)
        self.assertEqual(pretool(main, "Bash", {"command": "scripts/checks/approve gate1"})[0], "deny")

    def test_freeze_archive_e_verify_nao_pedem(self):
        for cmd in ("scripts/checks/freeze", "scripts/checks/archive", "scripts/checks/verify --entrega"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": cmd})[0], cmd)

    def test_comando_que_so_fala_de_aprovar_nao_decide(self):
        self.assertIsNone(pretool(self.p, "Bash", {"command": "echo aprovar"})[0])

    def test_modos_sem_aviso_negam_em_vez_de_pedir(self):
        p = self.p
        for modo in ("bypassPermissions", "dontAsk"):
            decisao, motivo = pretool(p, "Bash", {"command": "scripts/checks/approve gate1"}, mode=modo)
            self.assertEqual(decisao, "deny", modo)
            self.assertIn(SEM_AVISO, motivo)
        for modo in ("default", "acceptEdits", "auto", "plan"):
            self.assertEqual(pretool(p, "Edit", {"file_path": str(p / "AGENTS.md")}, mode=modo)[0], "ask", modo)

    def test_negar_vem_antes_de_pedir(self):
        self.assertEqual(pretool(self.p, "Edit", {"file_path": str(self.p / ".claude/.env")})[0], "deny")

    def test_negacao_de_aceite_mantem_a_propria_mensagem_nos_modos_sem_aviso(self):
        p = self.p
        self.assertEqual(run(p, "approve", "gate1").returncode, 0)
        decisao, motivo = pretool(p, "Edit", {"file_path": str(self.c / "design.md")},
                                  mode="bypassPermissions")
        self.assertEqual(decisao, "deny")
        self.assertNotIn(SEM_AVISO, motivo)

    def test_arquivo_fora_de_repositorio_nao_e_sensivel(self):
        self.assertIsNone(pretool(self.p, "Write", {"file_path": str(self.fora / "AGENTS.md")})[0])


if __name__ == "__main__":
    unittest.main()
