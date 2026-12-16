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

    def test_archive_move_pasta_cujos_arquivos_nunca_foram_commitados(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        git(p, "rm", "-r", "--cached", "-q", "changes")
        git(p, "commit", "-m", "Tira a pasta da mudança do git")
        self.assertEqual(git(p, "ls-files", "changes").stdout, "")
        r = run(p, "archive")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.destino(p) / "approvals.toml").is_file())
        self.assertFalse(c.exists())
        indice = git(p, "diff", "--cached", "--name-only").stdout
        for nome in ("design.md", "acceptance.md", "approvals.toml", "report.md"):
            self.assertIn(f"{self.destino(p).relative_to(p).as_posix()}/{nome}", indice)

    def test_archive_recusa_argumento(self):
        p, c = self.novo_projeto()
        self.assertEqual(run(p, "archive", "x").returncode, 2)


class MudancaArquivadaTest(ArchiveVerifyBase):
    """approve e freeze recusam operar sobre uma mudança já arquivada."""

    def projeto_arquivado(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        self.assertEqual(run(p, "archive").returncode, 0)
        return p, self.destino(p) / "approvals.toml"

    def assertRecusaArquivada(self, p, registro, antes, *args):
        r = run(p, *args)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("já foi arquivada", r.stderr)
        self.assertIn("nova mudança", r.stderr)
        self.assertEqual(registro.read_bytes(), antes)

    def test_approve_recusa_mudanca_arquivada(self):
        p, registro = self.projeto_arquivado()
        antes = registro.read_bytes()
        for args in (
            ("approve", "gate1"), ("approve", "gate2"),
            ("approve", "reabertura", "gate1", "--motivo", "x"),
            ("approve", "reabertura", "gate2", "--motivo", "x"),
        ):
            with self.subTest(args=args):
                self.assertRecusaArquivada(p, registro, antes, *args)
        self.assertEqual(git(p, "ls-files", "changes/0001-exemplo").stdout, "")

    def test_freeze_recusa_mudanca_arquivada(self):
        p, registro = self.projeto_arquivado()
        self.assertRecusaArquivada(p, registro, registro.read_bytes(), "freeze")

    def test_revert_do_arquivamento_permite_reabrir(self):
        """Caminho da skill change quando o CI reprova o aceite depois de arquivar:
        commit depois do gate 2, archive e commit, `git revert` desse commit, reabertura."""
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        git(p, "add", "changes/0001-exemplo")  # como o passo 9 da skill change
        git(p, "commit", "-m", "Gate 2 aprovado")
        self.assertEqual(run(p, "archive").returncode, 0)
        git(p, "add", "-A")
        git(p, "commit", "-m", "Arquiva a mudança")
        git(p, "revert", "--no-edit", "HEAD")
        self.assertTrue((c / "approvals.toml").is_file())
        self.assertFalse(self.destino(p).exists())
        r = run(p, "approve", "reabertura", "congelamento", "--motivo", "o teste falha no CI")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run(p, "verify")
        self.assertEqual(r.returncode, 0, r.stderr)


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
        self.assertIn(
            "mudou depois de aprovado (congelamento). Restaure o arquivo pelo git "
            "ou peça à pessoa que reabra a aprovação.", r.stderr)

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
        self.assertIn(
            "projeto: scripts/check não chama scripts/checks/verify. "
            "Restaure scripts/check pelo git.", r.stderr)
        (p / "scripts" / "check").unlink()
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn("projeto: scripts/check não existe. Restaure-o pelo git.", r.stderr)

    def test_verify_registro_ilegivel(self):
        p, c = self.novo_projeto()
        (c / "approvals.toml").write_text("[[registro")
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn(
            "0001-exemplo: o registro de aprovações está ilegível. "
            "Restaure changes/0001-exemplo/approvals.toml pelo git.", r.stderr)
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
            self.assertIn("0001-exemplo: a mudança ainda não foi arquivada", r.stderr)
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

    def test_verify_entrega_acusa_teste_de_aceite_fora_de_congelamento(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        self.assertEqual(run(p, "archive").returncode, 0)
        write_junit(p, VERDE)
        r = run(p, "verify", "--entrega")
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        (p / "tests" / "acceptance" / "conftest.py").write_text("# força o verde\n")
        r = run(p, "verify", "--entrega")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(
            r.stderr.strip(),
            "projeto: tests/acceptance/conftest.py não consta de nenhum congelamento. "
            "Arquivo de teste de aceite só entra por uma mudança, antes do congelamento dela.")
        self.assertEqual(run(p, "verify").returncode, 0)

    def test_verify_entrega_acusa_pasta_aberta_em_qualquer_branch(self):
        for branch in ("feature-x", "change/0003-Abc"):
            with self.subTest(branch=branch):
                p, _ = self.novo_projeto(branch=branch, com_mudanca=False)
                add_change(p, "0003-abc")
                r = run(p, "verify", "--entrega")
                self.assertEqual(r.returncode, 1)
                self.assertIn(
                    "0003-abc: a mudança ainda não foi arquivada; "
                    "antes da entrega, rode scripts/checks/archive.", r.stderr)
                self.assertEqual(run(p, "verify").returncode, 0)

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

    def test_verify_entrega_da_trilha_leve_dispensa_gates_e_mantem_o_aceite_congelado(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        self.assertEqual(run(p, "archive").returncode, 0)
        git(p, "add", "changes", "tests")
        git(p, "commit", "-m", "Entrega")
        git(p, "checkout", "-b", "light/2026-12-16-texto-do-botao")
        (p / "botao.txt").write_text("Texto novo\n", encoding="utf-8")
        git(p, "add", "botao.txt")
        git(p, "commit", "-m", "Ajusta o texto")
        write_junit(p, VERDE)
        r = run(p, "verify", "--entrega")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        with self.subTest("aceite antigo que deixou de passar reprova"):
            write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "failed"})
            r = run(p, "verify", "--entrega")
            self.assertEqual(r.returncode, 1)
            self.assertIn("AC-0001-02 tem teste que não passou", r.stderr)
        with self.subTest("teste de aceite novo reprova"):
            write_junit(p, VERDE)
            (p / "tests" / "acceptance" / "test_novo.py").write_text("# novo\n", encoding="utf-8")
            r = run(p, "verify", "--entrega")
            self.assertEqual(r.returncode, 1)
            self.assertIn("tests/acceptance/test_novo.py não consta de nenhum congelamento", r.stderr)

    def test_verify_entrega_na_ci_usa_github_head_ref(self):
        p, c = self.novo_projeto()
        walk_to_gate2(p, c)
        git(p, "add", "-A")
        git(p, "commit", "-m", "Mudança pronta")
        git(p, "checkout", "--detach")
        env = {"GITHUB_HEAD_REF": "change/0001-exemplo"}
        r = run(p, "verify", "--entrega", env=env)
        self.assertEqual(r.returncode, 1)
        self.assertIn("0001-exemplo: a mudança ainda não foi arquivada", r.stderr)
        self.assertEqual(run(p, "archive", env=env).returncode, 0)
        r = run(p, "verify", "--entrega", env=env)
        self.assertEqual((r.returncode, r.stderr), (0, ""))


if __name__ == "__main__":
    unittest.main()
