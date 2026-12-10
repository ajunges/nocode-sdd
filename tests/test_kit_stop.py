"""Testes do guard de encerramento (`stop`), sempre pelo invólucro `guard`."""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import add_worktree, git, make_project, stop_hook, write_check  # noqa: E402

PRIMEIRA_FRASE = "scripts/check falhou. Corrija antes de encerrar."


class StopTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.p = make_project(self.tmp, hooks=True)

    def test_check_verde_deixa_encerrar(self):
        write_check(self.p, "exit 0")
        r = stop_hook(self.p)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")

    def test_stop_bloqueia_com_hooks_desligados_e_o_check_roda_de_qualquer_forma(self):
        write_check(self.p, "touch rodou.txt\nexit 0")
        git(self.p, "config", "--unset", "core.hooksPath")
        r = stop_hook(self.p)
        self.assertEqual(r.returncode, 0)
        saida = json.loads(r.stdout)
        self.assertEqual(saida["decision"], "block")
        self.assertIn("K-10", saida["reason"])
        self.assertIn("`git config core.hooksPath .githooks`", saida["reason"])
        self.assertIn("sozinho", saida["reason"])
        self.assertNotIn(PRIMEIRA_FRASE, saida["reason"])
        self.assertTrue((self.p / "rodou.txt").exists())

    def test_stop_com_hooks_desligados_e_check_vermelho_junta_os_dois_motivos(self):
        write_check(self.p, 'echo "teste X falhou"; exit 1')
        git(self.p, "config", "--unset", "core.hooksPath")
        r = stop_hook(self.p)
        self.assertEqual(r.stdout.count('"decision"'), 1)  # um bloqueio só
        saida = json.loads(r.stdout)
        self.assertEqual(saida["decision"], "block")
        self.assertIn("K-10", saida["reason"])
        self.assertIn(PRIMEIRA_FRASE, saida["reason"])
        self.assertIn("teste X falhou", saida["reason"])
        self.assertLess(saida["reason"].index("K-10"), saida["reason"].index(PRIMEIRA_FRASE))

    def test_stop_com_hookspath_em_outro_lugar_avisa_a_pessoa_e_nao_bloqueia(self):
        write_check(self.p, "touch rodou.txt\nexit 0")
        git(self.p, "config", "core.hooksPath", "outra")
        r = stop_hook(self.p)
        self.assertEqual(r.returncode, 0)
        saida = json.loads(r.stdout)
        self.assertNotIn("decision", saida)
        self.assertEqual(
            saida["systemMessage"],
            "As verificações de commit deste projeto estão desligadas: o git está apontando para "
            "outra. Peça ao agente para investigar que ferramenta configurou isso.")
        self.assertTrue((self.p / "rodou.txt").exists())

    def test_stop_com_hookspath_em_outro_lugar_e_check_vermelho_bloqueia_so_pelo_check(self):
        write_check(self.p, 'echo "teste X falhou"; exit 1')
        git(self.p, "config", "core.hooksPath", "outra")
        saida = json.loads(stop_hook(self.p).stdout)
        self.assertEqual(saida["decision"], "block")
        self.assertTrue(saida["reason"].startswith(PRIMEIRA_FRASE + "\n"))
        self.assertNotIn("K-10", saida["reason"])
        self.assertIn("outra", saida["systemMessage"])

    def test_stop_com_hooks_desligados_e_check_que_passa_do_limite_bloqueia_e_avisa(self):
        write_check(self.p, "sleep 30")
        git(self.p, "config", "--unset", "core.hooksPath")
        saida = json.loads(stop_hook(self.p, env={"NOCODE_SDD_CHECK_TIMEOUT": "1"}).stdout)
        self.assertEqual(saida["decision"], "block")
        self.assertIn("K-10", saida["reason"])
        self.assertTrue(saida["systemMessage"].startswith("scripts/check não terminou em 1 segundo;"))

    def test_projeto_sem_githooks_nao_e_cobrado(self):
        write_check(self.p, "exit 0")
        git(self.p, "config", "--unset", "core.hooksPath")
        (self.p / ".githooks" / "pre-commit").unlink()
        r = stop_hook(self.p)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")

    def test_check_vermelho_bloqueia_com_o_fim_da_saida(self):
        write_check(self.p, 'echo "teste X falhou"; echo "erro Y" >&2; exit 1')
        r = stop_hook(self.p)
        self.assertEqual(r.returncode, 0)
        saida = json.loads(r.stdout)
        self.assertEqual(saida["decision"], "block")
        self.assertTrue(saida["reason"].startswith(PRIMEIRA_FRASE + "\n"))
        self.assertIn("teste X falhou", saida["reason"])
        self.assertIn("erro Y", saida["reason"])

    def test_motivo_tem_so_as_ultimas_40_linhas(self):
        write_check(self.p, 'i=1; while [ $i -le 100 ]; do echo "linha $i"; i=$((i+1)); done; exit 1')
        r = stop_hook(self.p)
        self.assertEqual(r.returncode, 0)
        linhas = json.loads(r.stdout)["reason"].split("\n")
        self.assertEqual(linhas[0], PRIMEIRA_FRASE)
        self.assertLessEqual(len(linhas) - 1, 40)
        self.assertEqual(linhas[-1], "linha 100")
        self.assertEqual(linhas[1], "linha 61")
        self.assertNotIn("linha 60", linhas)

    def test_nao_bloqueia_quando_ja_foi_prolongado(self):
        write_check(self.p, "exit 1")
        r = stop_hook(self.p, stop_hook_active=True)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")

    def test_roda_o_check_da_copia_em_que_a_sessao_esta(self):
        wt = add_worktree(self.p, "change/0002-x")
        write_check(self.p, "exit 1")
        write_check(wt, "exit 0")
        r = stop_hook(self.p, cwd=wt)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")

    def test_sem_scripts_check_nao_faz_nada(self):
        (self.p / "scripts" / "check").unlink()
        r = stop_hook(self.p)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")

    def test_fora_de_repositorio_nao_faz_nada(self):
        fora = self.tmp / "fora"
        fora.mkdir()
        r = stop_hook(self.p, cwd=fora)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")

    def test_check_sem_permissao_de_execucao_bloqueia(self):
        (self.p / "scripts" / "check").chmod(0o644)
        r = stop_hook(self.p)
        self.assertEqual(r.returncode, 0)
        saida = json.loads(r.stdout)
        self.assertEqual(saida["decision"], "block")
        self.assertEqual(saida["reason"], "scripts/check não pôde ser executado. Restaure-o pelo git.")

    def test_passou_do_limite_so_avisa(self):
        write_check(self.p, "sleep 30")
        inicio = time.monotonic()
        r = stop_hook(self.p, env={"NOCODE_SDD_CHECK_TIMEOUT": "1"})
        self.assertLess(time.monotonic() - inicio, 15)
        self.assertEqual(r.returncode, 0)
        saida = json.loads(r.stdout)
        self.assertNotIn("decision", saida)
        self.assertTrue(saida["systemMessage"].startswith("scripts/check não terminou em 1 segundo;"))
        self.assertNotIn("1 segundos", saida["systemMessage"])
        self.assertTrue(saida["systemMessage"].endswith(
            " Peça ao agente para rodar scripts/check e mostrar o resultado."))

    def test_limite_de_varios_segundos_usa_o_plural(self):
        write_check(self.p, "sleep 30")
        r = stop_hook(self.p, env={"NOCODE_SDD_CHECK_TIMEOUT": "2"})
        self.assertIn("scripts/check não terminou em 2 segundos;", json.loads(r.stdout)["systemMessage"])

    def test_limite_invalido_volta_ao_padrao(self):
        write_check(self.p, "exit 0")
        r = stop_hook(self.p, env={"NOCODE_SDD_CHECK_TIMEOUT": "abc"})
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
