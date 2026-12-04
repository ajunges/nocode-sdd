"""Testes do invólucro `guard` e da regra de segredos do `pretool`."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import make_project, pretool, read_event, run_guard  # noqa: E402

SEM_UV = {"NOCODE_SDD_UV": "/nao/existe", "PATH": "/usr/bin:/bin"}


class GuardSecretsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = make_project(Path(tmp.name).resolve())

    def test_ler_env_e_negado(self):
        decisao, motivo = pretool(self.p, "Read", {"file_path": str(self.p / ".env")})
        self.assertEqual(decisao, "deny")
        self.assertIn("Arquivo de segredos", motivo)

    def test_gravar_env_tambem_e_negado(self):
        self.assertEqual(pretool(self.p, "Write", {"file_path": str(self.p / ".env")})[0], "deny")

    def test_ler_env_example_e_arquivo_comum_passam(self):
        for nome in (".env.example", "README.md", "src/environment.py"):
            self.assertIsNone(pretool(self.p, "Read", {"file_path": str(self.p / nome)})[0], nome)

    def test_comandos_que_citam_segredo_sao_negados(self):
        for cmd in ("cat .env", "cat ./config/.env.local", 'grep KEY "$PWD/.env"',
                    "docker run --env-file=.env img", "cp .env.example .env",
                    "openssl rsa -in chave.pem", "cat '.env", 'cat "meus arquivos/.env"',
                    "cat .env; echo ok", "cat .env|head", "(cat .env)", "x=$(cat .env)", "cat<.env"):
            decisao, motivo = pretool(self.p, "Bash", {"command": cmd})
            self.assertEqual(decisao, "deny", cmd)
            self.assertIn("rode o comando ela mesma", motivo)

    def test_busca_em_arquivo_de_segredos_e_negada(self):
        self.assertEqual(pretool(self.p, "Grep", {"pattern": "KEY", "path": str(self.p / ".env")})[0], "deny")
        self.assertEqual(pretool(self.p, "Grep", {"pattern": "KEY", "glob": ".env*"})[0], "deny")
        self.assertEqual(pretool(self.p, "Grep", {"pattern": "KEY", "glob": "**/.env.local"})[0], "deny")
        self.assertIsNone(pretool(self.p, "Grep", {"pattern": "KEY", "path": str(self.p / "src")})[0])
        self.assertIsNone(pretool(self.p, "Grep", {"pattern": "KEY", "glob": "*.py"})[0])
        self.assertIsNone(pretool(self.p, "Grep", {"pattern": "KEY", "glob": "src/**"})[0])

    def test_notebook_e_edit_sao_cobertos(self):
        self.assertEqual(pretool(self.p, "Edit", {"file_path": str(self.p / "a" / "chave.key")})[0], "deny")
        self.assertEqual(pretool(self.p, "NotebookEdit", {"notebook_path": str(self.p / ".env")})[0], "deny")

    def test_guard_funciona_com_a_sessao_em_subpasta(self):
        (self.p / "src").mkdir()
        self.assertEqual(pretool(self.p, "Read", {"file_path": str(self.p / ".env")}, cwd=self.p / "src")[0], "deny")
        self.assertIsNone(pretool(self.p, "Bash", {"command": "ls"}, cwd=self.p / "src")[0])

    def test_guard_funciona_com_espaco_no_caminho(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = make_project(Path(tmp.name).resolve() / "com espaço")
        self.assertEqual(pretool(p, "Read", {"file_path": str(p / ".env")})[0], "deny")

    def test_comandos_comuns_passam(self):
        for cmd in ("cat .env.example", "echo environment", "ls -la", "git status"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": cmd})[0], cmd)

    def test_sem_uv_o_guard_bloqueia(self):
        r = run_guard(self.p, "pretool", read_event(".env"), env=SEM_UV)
        self.assertEqual(r.returncode, 2)
        self.assertIn("uv", r.stderr)

    def test_sem_uv_o_encerramento_so_avisa(self):
        r = run_guard(self.p, "stop", "{}", env=SEM_UV)
        self.assertEqual(r.returncode, 0)
        self.assertIn("uv", json.loads(r.stdout)["systemMessage"])

    def test_guard_que_quebra_bloqueia(self):
        r = run_guard(self.p, "pretool", "isto não é json")
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
