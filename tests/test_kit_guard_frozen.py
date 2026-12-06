"""Testes da regra de aceite congelado do `pretool`."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    add_change, add_worktree, git, make_project, pretool, run,
    walk_to_gate2, write_junit,
)

TRAVADO = (
    "Aprovado no gate 1. Para alterar, a pessoa precisa reabrir a aprovação: "
    'scripts/checks/approve reabertura gate1 --motivo "o motivo".'
)
CONGELADO = (
    "Teste de aceite congelado: é a cópia do que foi aprovado no gate 1. Só muda com uma "
    "reabertura, que a pessoa confirma com um clique. Se o teste está errado: "
    'scripts/checks/approve reabertura congelamento --motivo "o motivo". '
    "Se o que mudou foi o comportamento aprovado: "
    'scripts/checks/approve reabertura gate1 --motivo "o motivo".'
)
OUTRA_MUDANCA = (
    "Teste de aceite de uma mudança já entregue. "
    "Alterar um comportamento já aceito ainda não é possível nesta versão."
)
SEM_GATE1 = "Testes de aceite só são escritos depois de os critérios serem aprovados no gate 1."
FORA_DE_MUDANCA = (
    "Testes de aceite pertencem a uma mudança: "
    "só são escritos na cópia da mudança, depois do gate 1."
)
JA_CONGELADO = (
    "O aceite desta mudança já foi congelado. "
    "Para acrescentar testes, a pessoa precisa reabrir o congelamento: "
    'scripts/checks/approve reabertura congelamento --motivo "o motivo".'
)
GIT_QUEBRADO = (
    "O git deste computador não está respondendo, e sem ele o guard não sabe o que proteger. "
    "Peça à pessoa para conferir a instalação do git (no macOS: xcode-select --install)."
)
SO_COMANDOS = "O registro de aprovações só é gravado pelos comandos do kit."
ARQUIVADA = "Mudança arquivada não é alterada. Para mudar esse comportamento, abra uma mudança nova."


def ilegivel(caminho):
    return f"O registro de aprovações em {caminho} está ilegível. A pessoa precisa restaurá-lo pelo git."


def arquivo(path):
    return {"file_path": str(path)}


class FrozenRuleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.p = make_project(self.tmp, branch="change/0001-exemplo")
        self.c = add_change(self.p)

    def congelar(self, gate1=True):
        """Gate 1 (se ainda não aprovado) e congelamento pelos comandos reais; devolve o teste."""
        p, c = self.p, self.c
        if gate1:
            self.assertEqual(run(p, "approve", "gate1").returncode, 0)
        teste = p / "tests" / "acceptance" / "test_ac_0001.py"
        teste.parent.mkdir(parents=True)
        teste.write_text("# teste\n")
        (c / "tasks.md").write_text("### Task 1: Congelamento do aceite\n")
        write_junit(p, {"test_ac_0001_01": "failed", "test_ac_0001_02": "failed"})
        r = run(p, "freeze")
        self.assertEqual(r.returncode, 0, r.stderr)
        return teste

    def test_approvals_toml_nunca_e_editavel(self):
        p, c = self.p, self.c
        for tool in ("Write", "Edit"):
            self.assertEqual(pretool(p, tool, arquivo(c / "approvals.toml")), ("deny", SO_COMANDOS))
        # Mesmo sem a pasta da mudança.
        novo = p / "changes" / "0009-nao-existe" / "approvals.toml"
        self.assertEqual(pretool(p, "Write", arquivo(novo)), ("deny", SO_COMANDOS))

    def test_design_e_aceite_travam_no_gate1_e_destravam_na_reabertura(self):
        p, c = self.p, self.c
        for nome in ("design.md", "acceptance.md"):
            alvo = arquivo(c / nome)
            self.assertIsNone(pretool(p, "Edit", alvo)[0], nome)
            run(p, "approve", "gate1")
            self.assertEqual(pretool(p, "Edit", alvo), ("deny", TRAVADO), nome)
            self.assertEqual(run(p, "approve", "reabertura", "gate1", "--motivo", "x").returncode, 0)
            self.assertIsNone(pretool(p, "Edit", alvo)[0], nome)

    def test_outros_arquivos_da_mudanca_continuam_editaveis(self):
        p, c = self.p, self.c
        run(p, "approve", "gate1")
        for nome in ("tasks.md", "report.md", "notes.md"):
            self.assertIsNone(pretool(p, "Write", arquivo(c / nome))[0], nome)

    def test_janela_dos_testes_de_aceite(self):
        p = self.p
        alvo = arquivo(p / "tests/acceptance/test_ac_0001.py")
        self.assertEqual(pretool(p, "Write", alvo), ("deny", SEM_GATE1))  # antes do gate 1
        run(p, "approve", "gate1")
        self.assertIsNone(pretool(p, "Write", alvo)[0])  # entre gate 1 e congelamento
        self.congelar(gate1=False)
        self.assertEqual(pretool(p, "Write", alvo), ("deny", CONGELADO))  # congelado
        novo = arquivo(p / "tests/acceptance/test_novo.py")
        self.assertEqual(pretool(p, "Write", novo), ("deny", JA_CONGELADO))  # novo, depois do congelamento

    def test_reabrir_o_congelamento_libera_os_testes(self):
        p = self.p
        teste = self.congelar()
        r = run(p, "approve", "reabertura", "congelamento", "--motivo", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIsNone(pretool(p, "Write", arquivo(teste))[0])

    def test_reabrir_o_gate1_volta_a_exigir_aprovacao_para_os_testes(self):
        p = self.p
        teste = self.congelar()
        run(p, "approve", "reabertura", "gate1", "--motivo", "x")
        self.assertEqual(pretool(p, "Write", arquivo(teste)), ("deny", SEM_GATE1))

    def test_teste_de_mudanca_arquivada_e_negado_em_outra_mudanca(self):
        p = self.p
        walk_to_gate2(p, self.c)
        self.assertEqual(run(p, "archive").returncode, 0)
        git(p, "add", "-A")
        git(p, "commit", "-m", "Entrega a mudança 0001")
        git(p, "checkout", "main")
        git(p, "merge", "change/0001-exemplo")
        git(p, "checkout", "-b", "change/0002-x")
        add_change(p, "0002-x", ("AC-0002-01",))
        self.assertEqual(run(p, "approve", "gate1").returncode, 0)
        decisao = pretool(p, "Write", arquivo(p / "tests/acceptance/test_ac_0001.py"))
        self.assertEqual(decisao, ("deny", OUTRA_MUDANCA))
        # Arquivo novo da mudança 0002, que está na janela: passa.
        self.assertIsNone(pretool(p, "Write", arquivo(p / "tests/acceptance/test_ac_0002.py"))[0])

    def test_mudanca_ativa_ja_arquivada_continua_congelada(self):
        p = self.p
        walk_to_gate2(p, self.c)
        self.assertEqual(run(p, "archive").returncode, 0)
        decisao = pretool(p, "Write", arquivo(p / "tests/acceptance/test_ac_0001.py"))
        self.assertEqual(decisao, ("deny", CONGELADO))

    def test_mudanca_arquivada_nao_e_alterada(self):
        p = self.p
        walk_to_gate2(p, self.c)
        self.assertEqual(run(p, "archive").returncode, 0)
        pasta = next((p / "changes" / "archive").iterdir())
        for nome in ("design.md", "tasks.md", "novo.md"):
            decisao, motivo = pretool(p, "Edit", arquivo(pasta / nome))
            self.assertEqual((decisao, motivo), ("deny", ARQUIVADA), nome)
        self.assertEqual(pretool(p, "Edit", arquivo(pasta / "approvals.toml")), ("deny", SO_COMANDOS))

    def test_na_main_teste_de_aceite_e_negado(self):
        p = make_project(self.tmp / "outra")
        decisao, motivo = pretool(p, "Write", arquivo(p / "tests/acceptance/test_x.py"))
        self.assertEqual((decisao, motivo), ("deny", FORA_DE_MUDANCA))

    def test_regra_vale_pela_copia_do_arquivo_e_nao_pela_da_sessao(self):
        p = make_project(self.tmp / "sessao")
        wt = add_worktree(p, "change/0002-x")
        add_change(wt, "0002-x", ("AC-0002-01",))
        run(wt, "approve", "gate1", cwd=wt)
        alvo = arquivo(wt / "tests/acceptance/test_ac_0002.py")
        self.assertIsNone(pretool(p, "Write", alvo, cwd=p)[0])
        # E o contrário: a sessão na cópia da mudança, o arquivo na principal (main).
        fora = arquivo(p / "tests/acceptance/test_ac_0002.py")
        self.assertEqual(pretool(p, "Write", fora, cwd=wt), ("deny", FORA_DE_MUDANCA))

    def test_registro_ilegivel_nega(self):
        p, c = self.p, self.c
        (c / "approvals.toml").write_text("[[registro")
        decisao, motivo = pretool(p, "Edit", arquivo(c / "design.md"))
        caminho = "changes/0001-exemplo/approvals.toml"
        self.assertEqual((decisao, motivo), ("deny", ilegivel(caminho)))
        # Em tests/acceptance/ o registro de qualquer mudança é consultado.
        decisao, motivo = pretool(p, "Write", arquivo(p / "tests/acceptance/test_x.py"))
        self.assertEqual((decisao, motivo), ("deny", ilegivel(caminho)))

    def test_registro_ilegivel_de_mudanca_arquivada_diz_qual_e(self):
        p = self.p
        walk_to_gate2(p, self.c)
        self.assertEqual(run(p, "archive").returncode, 0)
        pasta = next((p / "changes" / "archive").iterdir())
        (pasta / "approvals.toml").write_text("[[registro")
        caminho = f"changes/archive/{pasta.name}/approvals.toml"
        decisao, motivo = pretool(p, "Write", arquivo(p / "tests/acceptance/x.py"))
        self.assertEqual((decisao, motivo), ("deny", ilegivel(caminho)))

    def test_registro_ilegivel_nao_barra_arquivo_nao_coberto(self):
        p, c = self.p, self.c
        (c / "approvals.toml").write_text("[[registro")
        for rel in ("src/app.py", "changes/0001-exemplo/tasks.md"):
            self.assertIsNone(pretool(p, "Write", arquivo(p / rel))[0], rel)

    def test_arquivo_comum_e_arquivo_fora_de_repositorio_passam(self):
        p = self.p
        self.assertIsNone(pretool(p, "Write", arquivo(p / "src/app.py"))[0])
        fora = self.tmp / "fora" / "tests" / "acceptance" / "x.py"
        self.assertIsNone(pretool(p, "Write", arquivo(fora))[0])

    def test_notebook_edit_em_arquivo_congelado_e_negado(self):
        p = self.p
        self.congelar()
        alvo = {"notebook_path": str(p / "tests/acceptance/test_ac_0001.py")}
        self.assertEqual(pretool(p, "NotebookEdit", alvo), ("deny", CONGELADO))

    def test_leitura_de_arquivo_congelado_nao_e_negada(self):
        p = self.p
        teste = self.congelar()
        self.assertIsNone(pretool(p, "Read", arquivo(teste))[0])
        self.assertIsNone(pretool(p, "Read", arquivo(self.c / "design.md"))[0])

    def test_caminho_relativo_vale_a_partir_do_cwd(self):
        p, c = self.p, self.c
        run(p, "approve", "gate1")
        self.assertEqual(
            pretool(p, "Edit", {"file_path": "design.md"}, cwd=c), ("deny", TRAVADO))
        self.assertIsNone(pretool(p, "Edit", {"file_path": "tasks.md"}, cwd=c)[0])

    def test_maiusculas_no_caminho_nao_escapam_da_regra(self):
        p, c = self.p, self.c
        # Antes de qualquer gate, o registro já não é editável.
        self.assertEqual(
            pretool(p, "Write", arquivo(c / "APPROVALS.TOML")), ("deny", SO_COMANDOS))
        run(p, "approve", "gate1")
        for rel in ("changes/0001-exemplo/Design.md", "Changes/0001-exemplo/design.md",
                    "changes/0001-exemplo/ACCEPTANCE.md"):
            self.assertEqual(pretool(p, "Edit", arquivo(p / rel)), ("deny", TRAVADO), rel)
        self.congelar(gate1=False)
        self.assertEqual(
            pretool(p, "Write", arquivo(p / "Tests/Acceptance/test_ac_0001.py")),
            ("deny", CONGELADO))
        self.assertEqual(
            pretool(p, "Write", arquivo(p / "TESTS/acceptance/test_novo.py")),
            ("deny", JA_CONGELADO))

    def test_maiusculas_em_tests_acceptance_na_main_e_em_mudanca_arquivada(self):
        outra = make_project(self.tmp / "outra")
        self.assertEqual(
            pretool(outra, "Write", arquivo(outra / "Tests/Acceptance/x.py")),
            ("deny", FORA_DE_MUDANCA))
        p = self.p
        walk_to_gate2(p, self.c)
        self.assertEqual(run(p, "archive").returncode, 0)
        pasta = next((p / "changes" / "archive").iterdir())
        alvo = p / "Changes" / "Archive" / pasta.name / "design.md"
        self.assertEqual(pretool(p, "Edit", arquivo(alvo)), ("deny", ARQUIVADA))

    def test_pasta_comum_chamada_changes_nao_e_coberta(self):
        self.assertIsNone(pretool(self.p, "Write", arquivo(self.p / "src/Changes/design.md"))[0])


class GitQuebradoTest(unittest.TestCase):
    """Com o `git` falhando, o que depende da cópia nega; o resto segue como antes."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.p = make_project(self.tmp, branch="change/0001-exemplo")
        self.c = add_change(self.p)
        falso = self.tmp / "falso"
        falso.mkdir()
        git_falso = falso / "git"
        git_falso.write_text("#!/bin/sh\nexit 1\n")
        git_falso.chmod(0o755)
        # O `guard` põe a pasta do uv à frente no PATH; o uv entra por um link na pasta do
        # `git` falso, senão o `git` de verdade (que costuma morar ao lado do uv) venceria.
        (falso / "uv").symlink_to(shutil.which("uv"))
        self.env = {"PATH": f"{falso}{os.pathsep}{os.environ['PATH']}",
                    "NOCODE_SDD_UV": str(falso / "uv")}

    def pretool(self, tool, tool_input, **kwargs):
        return pretool(self.p, tool, tool_input, env=self.env, **kwargs)

    def test_arquivos_protegidos_sao_negados_com_a_mensagem_do_git(self):
        p, c = self.p, self.c
        self.assertEqual(self.pretool("Write", arquivo(c / "approvals.toml")), ("deny", GIT_QUEBRADO))
        self.assertEqual(self.pretool("Edit", arquivo(c / "design.md")), ("deny", GIT_QUEBRADO))
        self.assertEqual(self.pretool("Edit", arquivo(p / "AGENTS.md")), ("deny", GIT_QUEBRADO))

    def test_approve_com_git_quebrado_e_negado(self):
        decisao = self.pretool("Bash", {"command": "scripts/checks/approve gate1"})
        self.assertEqual(decisao, ("deny", GIT_QUEBRADO))

    def test_arquivo_fora_de_repositorio_continua_sem_decisao(self):
        fora = tempfile.TemporaryDirectory()
        self.addCleanup(fora.cleanup)
        alvo = Path(fora.name).resolve() / "nota.txt"
        self.assertIsNone(self.pretool("Write", arquivo(alvo))[0])

    def test_segredo_continua_com_a_propria_mensagem(self):
        decisao, motivo = self.pretool("Read", arquivo(self.p / ".env"))
        self.assertEqual(decisao, "deny")
        self.assertIn("Arquivo de segredos", motivo)


if __name__ == "__main__":
    unittest.main()
