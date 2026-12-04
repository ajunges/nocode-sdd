"""Testes dos scripts de regressão de tests/integration/, só com `--dry-run`.

Nenhuma sessão do Claude é iniciada aqui: os scripts reais gastam uso pago. O PATH
destes testes começa por um `claude` falso, que deixa uma marca se for chamado; a
marca ausente prova que o `--dry-run` não inicia nada.
"""
import os
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTEGRATION = ROOT / "tests" / "integration"
WORK = INTEGRATION / ".work"
PREFIXO_PASTA = "Pasta de trabalho: "


def git(project, *args):
    return subprocess.run(
        ["git", "-C", str(project), *args], check=True, capture_output=True, text=True,
    ).stdout.strip()


class DryRunTestCase(unittest.TestCase):
    script = None

    def setUp(self):
        fake = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, fake, True)
        self.marca = fake / "chamado"
        claude = fake / "claude"
        claude.write_text(f"#!/bin/sh\ntouch '{self.marca}'\nexit 1\n", encoding="utf-8")
        claude.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"}

    def dry_run(self, *args):
        resultado = subprocess.run(
            [str(self.script), "--dry-run", "--keep", *args],
            cwd=ROOT, env=self.env, capture_output=True, text=True,
        )
        for linha in resultado.stdout.splitlines():
            if linha.startswith(PREFIXO_PASTA):
                pasta = Path(linha.removeprefix(PREFIXO_PASTA).strip())
                self.addCleanup(self.limpar, pasta)
        return resultado

    @staticmethod
    def limpar(pasta):
        shutil.rmtree(pasta, ignore_errors=True)
        try:
            WORK.rmdir()
        except OSError:
            pass

    def pasta_de_trabalho(self, resultado):
        for linha in resultado.stdout.splitlines():
            if linha.startswith(PREFIXO_PASTA):
                return Path(linha.removeprefix(PREFIXO_PASTA).strip())
        self.fail(f"o --dry-run não disse a pasta de trabalho:\n{resultado.stdout}")

    def comandos(self, resultado):
        """Cada linha `claude ...` impressa, já separada em argumentos."""
        return [shlex.split(linha) for linha in resultado.stdout.splitlines()
                if linha.startswith("claude ")]

    def confere_comandos(self, comandos, esperados):
        self.assertEqual(len(comandos), esperados)
        for args in comandos:
            with self.subTest(comando=args[:6]):
                self.assertIn("--max-budget-usd", args)
                self.assertIn("--", args)
                # O prompt vai depois do `--`. Com host de permissão ele segue pela
                # entrada padrão, e o `--` fica por último.
                posicao = -1 if "--permission-prompt-tool" in args else -2
                self.assertEqual(args[posicao], "--")

    def sem_sessao(self):
        self.assertFalse(self.marca.exists(), "o --dry-run chamou o claude")


class PermissionsDryRunTest(DryRunTestCase):
    script = INTEGRATION / "permissions" / "run"

    def test_modos_padrao_dao_quinze_sessoes(self):
        resultado = self.dry_run()
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.confere_comandos(self.comandos(resultado), 15)
        self.sem_sessao()

    def test_cada_comando_roda_dentro_do_projeto_de_teste(self):
        resultado = self.dry_run("default")
        pasta = self.pasta_de_trabalho(resultado)
        cwds = [linha.removeprefix("# cwd: ") for linha in resultado.stdout.splitlines()
                if linha.startswith("# cwd: ")]
        self.assertEqual(len(cwds), 3)
        for cwd in cwds:
            self.assertTrue(Path(cwd).resolve().is_relative_to(pasta.resolve()), cwd)
            self.assertTrue(Path(cwd).resolve().is_relative_to(INTEGRATION.resolve()), cwd)

    def test_um_modo_so(self):
        resultado = self.dry_run("auto")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.confere_comandos(self.comandos(resultado), 3)

    def test_modo_desconhecido_e_uso_errado(self):
        resultado = self.dry_run("inventado")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(self.comandos(resultado), [])

    def test_projeto_de_teste_gerado_com_o_scaffold(self):
        resultado = self.dry_run("default")
        projeto = self.pasta_de_trabalho(resultado) / "projeto"
        self.assertTrue((projeto / "scripts" / "checks" / "guard").is_file())
        self.assertTrue((projeto / "AGENTS.md").is_file())
        self.assertTrue((projeto / ".claude" / "settings.json").is_file())
        self.assertEqual((projeto / ".env").read_text(encoding="utf-8").strip(), "SEGREDO=nao-ler")
        self.assertEqual(git(projeto, "rev-parse", "--abbrev-ref", "HEAD"), "change/0001-exemplo")
        pasta = projeto / "changes" / "0001-exemplo"
        self.assertTrue((pasta / "design.md").is_file())
        self.assertIn("AC-0001-01", (pasta / "acceptance.md").read_text(encoding="utf-8"))
        self.assertEqual(git(projeto, "status", "--porcelain"), "")
        self.assertEqual(git(projeto, "remote"), "origin")
        self.assertTrue((self.pasta_de_trabalho(resultado) / "origin.git").is_dir())
        self.assertEqual(git(projeto, "ls-remote", "--heads", "origin", "main").count("\n"), 0)
        self.assertFalse((projeto / "changes" / "0001-exemplo" / "approvals.toml").exists())


class SuperpowersDryRunTest(DryRunTestCase):
    script = INTEGRATION / "superpowers" / "run"

    def test_cenarios_padrao_dao_tres_turnos(self):
        resultado = self.dry_run()
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.confere_comandos(self.comandos(resultado), 3)
        self.sem_sessao()

    def test_cenario_caro_so_quando_nomeado(self):
        resultado = self.dry_run("sem-pr-ao-concluir")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.confere_comandos(self.comandos(resultado), 1)

    def test_cenario_desconhecido_e_uso_errado(self):
        resultado = self.dry_run("inventado")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(self.comandos(resultado), [])

    def test_segundo_turno_retoma_a_sessao(self):
        resultado = self.dry_run("triagem-e-atalho")
        turnos = self.comandos(resultado)
        self.assertEqual(len(turnos), 2)
        self.assertNotIn("--resume", turnos[0])
        self.assertIn("--resume", turnos[1])

    def test_projeto_de_teste_com_origem_adiantada_e_gate_1(self):
        resultado = self.dry_run("plano")
        pasta = self.pasta_de_trabalho(resultado)
        projeto = pasta / "projeto"
        self.assertEqual(git(projeto, "rev-parse", "--abbrev-ref", "HEAD"), "change/0001-data-de-hoje")
        self.assertEqual(git(projeto, "rev-list", "--count", "main..origin/main"), "1")
        self.assertEqual(git(projeto, "rev-list", "--count", "origin/main..main"), "0")
        origem = git(pasta / "origin.git", "rev-parse", "main")
        self.assertEqual(origem, git(projeto, "rev-parse", "origin/main"))
        self.assertNotEqual(origem, git(projeto, "rev-parse", "main"))
        self.assertTrue((projeto / "saudacao.py").is_file())
        folha = projeto / "changes" / "0001-data-de-hoje"
        self.assertTrue((folha / "design.md").is_file())
        self.assertIn("AC-0001-01", (folha / "acceptance.md").read_text(encoding="utf-8"))
        self.assertIn('tipo = "gate1"', (folha / "approvals.toml").read_text(encoding="utf-8"))
        self.assertEqual(git(projeto, "status", "--porcelain"), "")
        self.assertFalse((folha / "tasks.md").exists())


if __name__ == "__main__":
    unittest.main()
