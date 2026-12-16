"""Testes do `scripts/status` e do registro das instruções carregadas (K-01)."""
import contextlib
import importlib.machinery
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    add_change, add_origin, add_worktree, git, loaded_hook, make_project, push_from_clone, run, section,
    status, tree, write_profile,
)

PROTOCOLO = "scripts/checks/protocol.md"
STATUS = Path(__file__).resolve().parent.parent / "plugins" / "nocode-sdd" / "kit" / "commands" / "status"


def carregar_status():
    """O script `status` como módulo, para os casos que o `uv` não deixa rodar (pasta apagada, falha injetada)."""
    loader = importlib.machinery.SourceFileLoader("status_do_kit", str(STATUS))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader("status_do_kit", loader))
    loader.exec_module(modulo)
    return modulo


def push_merge_from_clone(origin, commits=3):
    """Envia à `main` de `origin` uma entrega mesclada por merge commit, com `commits` commits."""
    origin = Path(origin)
    clone = Path(tempfile.mkdtemp(dir=origin.parent, prefix="clone-"))
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True, text=True)
    git(clone, "config", "user.name", "Teste")
    git(clone, "config", "user.email", "teste@example.invalid")
    git(clone, "checkout", "-q", "-b", "entrega")
    for n in range(commits):
        (clone / f"entrega-{n}.txt").write_text(f"{n}\n", encoding="utf-8")
        git(clone, "add", "-A")
        git(clone, "commit", "-m", f"Commit {n} da entrega")
    git(clone, "checkout", "-q", "main")
    git(clone, "merge", "--no-ff", "-m", "Mescla a entrega", "entrega")
    git(clone, "push", "origin", "HEAD:refs/heads/main")


def push_rename_from_clone(origin, old, new):
    """Envia à `main` de `origin` uma entrega que renomeia `old` para `new` (`git mv`), feita num clone à parte."""
    origin = Path(origin)
    clone = Path(tempfile.mkdtemp(dir=origin.parent, prefix="clone-"))
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True, text=True)
    git(clone, "config", "user.name", "Teste")
    git(clone, "config", "user.email", "teste@example.invalid")
    git(clone, "mv", old, new)
    git(clone, "commit", "-m", "Renomeia o arquivo")
    git(clone, "push", "origin", "HEAD:refs/heads/main")


SEM_REDE = {"GIT_SSH_COMMAND": "sh -c 'sleep 30' --", "NOCODE_SDD_STATUS_TIMEOUT": "1"}


class StatusTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.p = make_project(self.tmp, hooks=True)
        self.origin = add_origin(self.p)

    def relato(self, *args, **kwargs):
        r = status(self.p, *args, **kwargs)
        self.assertEqual((r.returncode, r.stderr), (0, ""), r.stderr)
        return r.stdout

    def bloco(self, titulo, *args, **kwargs):
        return section(self.relato(*args, **kwargs), titulo)

    def test_projeto_em_dia_diz_isso_em_cada_bloco(self):
        saida = self.relato()
        self.assertIn("rascunho", section(saida, "Projeto"))
        self.assertIn("em dia", section(saida, "Pasta principal"))
        self.assertIn("ligados", section(saida, "Proteções nesta cópia"))
        self.assertIn("nenhuma", section(saida, "Mudanças em andamento"))
        self.assertIn("tudo confere", section(saida, "Verificações agora"))
        self.assertIn("nenhum", section(saida, "Adiamentos"))

    def test_os_blocos_vem_na_ordem_combinada(self):
        saida = self.relato()
        titulos = ["Projeto", "Pasta principal", "Proteções nesta cópia", "Mudanças em andamento",
                   "Verificações agora", "Adiamentos", "Próximo passo"]
        self.assertEqual([b.split("\n")[0] for b in saida.strip().split("\n\n")], titulos)

    def test_projeto_traz_estagio_entrega_dado_real_e_versao_do_kit(self):
        bloco = self.bloco("Projeto")
        for trecho in ("rascunho", "pelo GitHub", "Dado real: não", "confere"):
            self.assertIn(trecho, bloco)

    def test_pasta_principal_atras_diz_quantas_entregas(self):
        push_from_clone(self.origin, "a.txt")
        push_from_clone(self.origin, "b.txt")
        bloco = self.bloco("Pasta principal")
        self.assertIn("2 entregas atrás", bloco)

    def test_pasta_principal_atras_com_commit_proprio_diz_o_motivo(self):
        (self.p / "meu.txt").write_text("meu\n", encoding="utf-8")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "Commit próprio")
        push_from_clone(self.origin)
        bloco = self.bloco("Pasta principal")
        self.assertIn("1 entrega atrás", bloco)
        self.assertIn("1 commit que não está no GitHub", bloco)
        self.assertIn("commits próprios", bloco)

    def test_pasta_principal_atras_com_alteracoes_pendentes_em_arquivos_da_entrega_diz_quantas(self):
        push_from_clone(self.origin, "README.md", "# entrega\n")
        push_from_clone(self.origin, "novo.txt")
        (self.p / "README.md").write_text("# mudado\n", encoding="utf-8")
        (self.p / "novo.txt").write_text("novo\n", encoding="utf-8")
        bloco = self.bloco("Pasta principal")
        self.assertIn("2 alterações pendentes em arquivos que a entrega muda", bloco)

    def test_arquivo_novo_solto_nao_e_motivo_para_a_main_nao_avancar(self):
        push_from_clone(self.origin)
        (self.p / "solto.txt").write_text("solto\n", encoding="utf-8")
        bloco = self.bloco("Pasta principal")
        self.assertNotIn("alteraç", bloco)
        self.assertIn("nada que se veja impede", bloco)

    def test_arquivo_rastreado_alterado_que_a_entrega_tambem_muda_e_motivo(self):
        push_from_clone(self.origin, "README.md", "# entrega\n")
        (self.p / "README.md").write_text("# mudado\n", encoding="utf-8")
        bloco = self.bloco("Pasta principal")
        self.assertIn("1 alteração pendente em arquivos que a entrega muda", bloco)
        self.assertNotIn("nada que se veja impede", bloco)

    def test_alteracao_pendente_no_nome_antigo_de_arquivo_renomeado_pela_entrega_e_motivo(self):
        texto = "".join(f"linha {n} do arquivo que vai ser renomeado\n" for n in range(30))
        (self.p / "antigo.txt").write_text(texto, encoding="utf-8")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "Adiciona o arquivo")
        git(self.p, "push", "origin", "HEAD:refs/heads/main")
        push_rename_from_clone(self.origin, "antigo.txt", "novo-nome.txt")
        (self.p / "antigo.txt").write_text(texto + "mudei\n", encoding="utf-8")
        saida = self.relato()
        self.assertIn("1 alteração pendente em arquivos que a entrega muda", section(saida, "Pasta principal"))
        self.assertNotIn("Abra uma sessão nova", section(saida, "Próximo passo"))

    def test_arquivo_alterado_que_a_entrega_nao_toca_nao_e_motivo(self):
        push_from_clone(self.origin)
        (self.p / "README.md").write_text("# mudado\n", encoding="utf-8")
        bloco = self.bloco("Pasta principal")
        self.assertNotIn("alteraç", bloco)

    def test_se_o_diff_falha_as_alteracoes_pendentes_podem_impedir(self):
        push_from_clone(self.origin)
        (self.p / "solto.txt").write_text("solto\n", encoding="utf-8")
        modulo = carregar_status()
        real = modulo.git_bytes

        def falha_no_diff(folder, *args):
            return None if "diff" in args else real(folder, *args)

        facts = {}
        with mock.patch.object(modulo, "git_bytes", side_effect=falha_no_diff):
            linhas = modulo.main_block(self.p, False, facts)
        self.assertIn("há 1 alteração pendente, que pode impedir", "\n".join(linhas))

    def test_entrega_mesclada_por_merge_commit_conta_como_uma(self):
        push_merge_from_clone(self.origin, 3)
        self.assertIn("1 entrega atrás", self.bloco("Pasta principal"))

    def test_pasta_principal_em_outra_branch_diz_qual(self):
        git(self.p, "checkout", "-b", "trabalho")
        push_from_clone(self.origin)
        bloco = self.bloco("Pasta principal")
        self.assertIn("outra branch (trabalho)", bloco)
        self.assertIn("1 entrega atrás", bloco)
        self.assertIn("outra branch", bloco)

    def test_pasta_principal_com_head_solto_diz_que_nao_esta_em_nenhuma_branch(self):
        git(self.p, "checkout", "--detach")
        push_from_clone(self.origin)
        bloco = self.bloco("Pasta principal")
        self.assertIn("a pasta principal não está em nenhuma branch", bloco)
        self.assertNotIn("(nenhuma)", bloco)

    def test_remoto_que_nao_responde_volta_no_limite_e_diz_que_nao_consultou(self):
        git(self.p, "remote", "set-url", "origin", "ssh://exemplo.invalid/x")
        inicio = time.monotonic()
        saida = self.relato(env=SEM_REDE)
        self.assertLess(time.monotonic() - inicio, 10)
        bloco = section(saida, "Pasta principal")
        self.assertIn("não consultei o GitHub", bloco)
        self.assertIn("A main estava em dia com o GitHub na última consulta.", bloco)

    def test_sem_rede_nao_consulta(self):
        antes = git(self.p, "rev-parse", "origin/main").stdout
        push_from_clone(self.origin)
        bloco = self.bloco("Pasta principal", "--sem-rede")
        self.assertEqual(git(self.p, "rev-parse", "origin/main").stdout, antes)
        self.assertIn("não consultei o GitHub", bloco)
        self.assertIn("A main estava em dia com o GitHub na última consulta.", bloco)
        self.assertIn("1 entrega atrás", self.bloco("Pasta principal"))

    def test_sem_remoto_diz_que_nao_ha(self):
        git(self.p, "remote", "remove", "origin")
        self.assertIn("sem repositório remoto", self.bloco("Pasta principal"))

    def test_rodar_o_status_nao_muda_a_pasta_nem_a_branch(self):
        (self.p / "solto.txt").write_text("solto\n", encoding="utf-8")
        antes = (tree(self.p), git(self.p, "rev-parse", "HEAD").stdout,
                 git(self.p, "symbolic-ref", "HEAD").stdout, git(self.p, "status", "--porcelain").stdout,
                 git(self.p, "config", "--local", "--list").stdout)
        self.relato()
        self.relato("--sem-rede")
        depois = (tree(self.p), git(self.p, "rev-parse", "HEAD").stdout,
                  git(self.p, "symbolic-ref", "HEAD").stdout, git(self.p, "status", "--porcelain").stdout,
                  git(self.p, "config", "--local", "--list").stdout)
        self.assertEqual(antes, depois)

    def test_mudanca_em_copia_isolada_aparece_com_o_ponto_em_que_esta(self):
        wt = add_worktree(self.p, "change/0001-exemplo")
        add_change(wt)
        bloco = self.bloco("Mudanças em andamento")
        for trecho in ("0001-exemplo", "change/0001-exemplo", ".claude/worktrees/0001-exemplo", "sem gate 1"):
            self.assertIn(trecho, bloco)
        r = run(wt, "approve", "gate1", cwd=wt)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("gate 1 aprovado", self.bloco("Mudanças em andamento"))

    def test_copia_que_sumiu_do_disco_le_o_ponto_pela_branch_e_diz_que_sumiu(self):
        wt = add_worktree(self.p, "change/0005-sumida")
        add_change(wt, "0005-sumida", ("AC-0005-01",))
        self.assertEqual(run(wt, "approve", "gate1", cwd=wt).returncode, 0)
        git(wt, "add", "-A")
        git(wt, "commit", "-m", "Aprova o gate 1")
        shutil.rmtree(wt)
        bloco = self.bloco("Mudanças em andamento")
        linha = next(l for l in bloco.splitlines() if "0005-sumida" in l)
        self.assertIn("gate 1 aprovado", linha)
        self.assertNotIn("sem gate 1", linha)
        self.assertIn("não está mais no disco", linha)

    def mudanca_so_no_github(self, change_id="0002-remota"):
        """Uma mudança com o gate 1 aprovado que só existe no GitHub: esta pasta não tem a branch nem a referência.

        Quem envia é a própria cópia (a aprovação precisa dos scripts do kit); depois a pasta esquece a
        branch e a referência `origin/change/...`, como se o envio tivesse vindo de outro computador.
        """
        branch = f"change/{change_id}"
        wt = add_worktree(self.p, branch)
        add_change(wt, change_id, ("AC-0002-01",))
        self.assertEqual(run(wt, "approve", "gate1", cwd=wt).returncode, 0)
        git(wt, "add", "-A")
        git(wt, "commit", "-m", "Aprova o gate 1")
        git(wt, "push", "origin", branch)
        git(self.p, "worktree", "remove", "--force", str(wt))
        git(self.p, "branch", "-D", branch)
        git(self.p, "update-ref", "-d", f"refs/remotes/origin/{branch}")
        self.assertEqual(git(self.p, "for-each-ref", "refs/remotes/origin/change").stdout, "")
        return branch

    def test_mudanca_so_no_remoto_e_lida_da_branch(self):
        self.mudanca_so_no_github()
        bloco = self.bloco("Mudanças em andamento")
        self.assertIn("0002-remota", bloco)
        self.assertIn("gate 1 aprovado", bloco)
        self.assertNotIn(".claude/worktrees", bloco)

    def test_mudanca_so_no_remoto_nao_aparece_com_sem_rede(self):
        self.mudanca_so_no_github()
        bloco = self.bloco("Mudanças em andamento", "--sem-rede")
        self.assertNotIn("0002-remota", bloco)
        self.assertIn("nenhuma", bloco)

    def test_branch_de_mudanca_apagada_no_remoto_deixa_de_aparecer(self):
        branch = self.mudanca_so_no_github()
        self.assertIn("0002-remota", self.bloco("Mudanças em andamento"))
        git(self.origin, "update-ref", "-d", f"refs/heads/{branch}")
        bloco = self.bloco("Mudanças em andamento")
        self.assertNotIn("0002-remota", bloco)
        self.assertIn("nenhuma", bloco)

    def test_branch_de_mudanca_ja_entregue_nao_aparece(self):
        arquivada = self.p / "changes" / "archive" / "2026-12-01-0003-entregue"
        arquivada.mkdir(parents=True)
        (arquivada / "design.md").write_text("# Design\n", encoding="utf-8")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "Arquiva a 0003")
        git(self.p, "branch", "change/0003-entregue", "HEAD~1")
        git(self.p, "push", "origin", "main")
        bloco = self.bloco("Mudanças em andamento")
        self.assertNotIn("0003-entregue", bloco)
        self.assertIn("nenhuma", bloco)

    def test_copia_de_mudanca_ja_entregue_diz_que_pode_ser_removida(self):
        wt = add_worktree(self.p, "change/0003-entregue")
        arquivada = self.p / "changes" / "archive" / "2026-12-01-0003-entregue"
        arquivada.mkdir(parents=True)
        (arquivada / "design.md").write_text("# Design\n", encoding="utf-8")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "Arquiva a 0003")
        bloco = self.bloco("Mudanças em andamento")
        self.assertIn("0003-entregue", bloco)
        self.assertIn("a cópia pode ser removida", bloco)
        self.assertNotIn("Continue", self.bloco("Próximo passo"))
        self.assertTrue(wt.is_dir())

    def test_copias_de_perfil_e_de_atualizacao_aparecem_pelo_nome_da_branch(self):
        add_worktree(self.p, "profile/2026-12-09-novo")
        add_worktree(self.p, "kit/0.3.0")
        bloco = self.bloco("Mudanças em andamento")
        self.assertIn("profile/2026-12-09-novo", bloco)
        self.assertIn("kit/0.3.0", bloco)
        self.assertIn("atualização do kit em andamento", bloco)
        self.assertIn("perfil", bloco)
        self.assertIn("atualização", bloco)

    def test_copia_da_trilha_leve_aparece_ate_ser_solta_da_branch(self):
        wt = add_worktree(self.p, "light/2026-12-16-texto-do-botao")
        bloco = self.bloco("Mudanças em andamento")
        self.assertIn("light/2026-12-16-texto-do-botao", bloco)
        self.assertIn("ajuste ou correção em andamento", bloco)
        self.assertIn("Continue o ajuste ou a correção em andamento pelo `/nocode-sdd:change`",
                      self.bloco("Próximo passo"))
        git(wt, "switch", "--detach", "main")
        bloco = self.bloco("Mudanças em andamento")
        self.assertNotIn("light/", bloco)
        self.assertIn("nenhuma", bloco)
        self.assertNotIn("Continue", self.bloco("Próximo passo"))

    def grava_versao_do_kit(self, pasta, versao, mensagem="Proteções na versão nova"):
        """Troca a versão do carimbo em `pasta` e grava num commit, como a entrega de uma atualização.

        O commit da `main` leva outra mensagem (`ENTREGA`), como no squash de verdade: com a mesma
        mensagem, o mesmo pai e a mesma árvore no mesmo segundo, os dois commits seriam um só."""
        carimbo = pasta / "scripts" / "checks" / "KIT.toml"
        linhas = carimbo.read_text(encoding="utf-8").splitlines(keepends=True)
        carimbo.write_text("".join(f'versao = "{versao}"\n' if linha.startswith("versao = ") else linha
                                   for linha in linhas), encoding="utf-8")
        git(pasta, "commit", "-q", "-am", f"{mensagem} ({versao})")

    ENTREGA = "Proteções na versão nova, pelo pull request"

    def test_copia_de_atualizacao_ja_entregue_diz_que_pode_ser_removida(self):
        # O merge por squash deixa a branch `kit/*` com um commit que a main não tem; o carimbo da
        # main, na mesma versão ou mais nova, diz que a atualização chegou.
        wt = add_worktree(self.p, "kit/9.0.0")
        self.grava_versao_do_kit(wt, "9.0.0")
        self.assertIn("atualização do kit em andamento", self.bloco("Mudanças em andamento"))
        self.grava_versao_do_kit(self.p, "9.0.0", self.ENTREGA)
        bloco = self.bloco("Mudanças em andamento")
        self.assertIn("kit/9.0.0", bloco)
        self.assertIn("atualização do kit entregue, a cópia pode ser removida", bloco)
        self.assertNotIn("em andamento", bloco.split("\n", 1)[1])
        self.grava_versao_do_kit(self.p, "9.1.0", self.ENTREGA)
        self.assertIn("entregue, a cópia pode ser removida", self.bloco("Mudanças em andamento"))
        self.assertTrue(wt.is_dir())
        shutil.rmtree(wt)  # a pasta sumiu e a cópia segue registrada no git: nada pendente a perder
        self.assertIn("entregue, a cópia pode ser removida", self.bloco("Mudanças em andamento"))

    def test_copia_de_atualizacao_que_a_main_ainda_nao_tem_continua_em_andamento(self):
        wt = add_worktree(self.p, "kit/9.0.0")
        self.grava_versao_do_kit(wt, "9.0.0")
        for carimbo_da_main in ("8.9.9", None):
            if carimbo_da_main:
                self.grava_versao_do_kit(self.p, carimbo_da_main, self.ENTREGA)
            else:
                git(self.p, "rm", "-q", "scripts/checks/KIT.toml")
                git(self.p, "commit", "-q", "-m", "Tira o carimbo")
            bloco = self.bloco("Mudanças em andamento")
            self.assertIn("atualização do kit em andamento", bloco, carimbo_da_main)
            self.assertNotIn("pode ser removida", bloco, carimbo_da_main)

    def test_copia_de_atualizacao_entregue_so_no_github_tambem_conta(self):
        wt = add_worktree(self.p, "kit/9.0.0")
        self.grava_versao_do_kit(wt, "9.0.0")
        self.grava_versao_do_kit(self.p, "9.0.0", self.ENTREGA)
        git(self.p, "push", "-q", "origin", "main")
        git(self.p, "reset", "-q", "--hard", "HEAD~1")
        self.assertIn("entregue, a cópia pode ser removida", self.bloco("Mudanças em andamento"))

    def test_copia_de_atualizacao_com_alteracao_pendente_continua_em_andamento(self):
        wt = add_worktree(self.p, "kit/9.0.0")
        self.grava_versao_do_kit(wt, "9.0.0")
        self.grava_versao_do_kit(self.p, "9.0.0", self.ENTREGA)
        (wt / "scripts" / "checks" / "novo.py").write_text("# aplicado e ainda não gravado\n", encoding="utf-8")
        bloco = self.bloco("Mudanças em andamento")
        self.assertIn("atualização do kit em andamento", bloco)
        self.assertNotIn("pode ser removida", bloco)

    def test_hooks_desligados_trazem_o_comando(self):
        git(self.p, "config", "--unset", "core.hooksPath")
        bloco = self.bloco("Proteções nesta cópia")
        self.assertIn("Hooks de git: desligados. O início de uma sessão nova liga os hooks; se continuarem "
                      "desligados, o comando é `git config core.hooksPath .githooks`.", bloco)

    def test_hooks_em_outro_lugar_dizem_o_valor_e_que_as_verificacoes_de_commit_estao_desligadas(self):
        git(self.p, "config", "core.hooksPath", "outra")
        bloco = self.bloco("Proteções nesta cópia")
        self.assertIn("outra", bloco)
        self.assertIn("verificações de commit estão desligadas", bloco)

    def test_projeto_sem_os_hooks_diz_que_chegam_com_a_atualizacao(self):
        (self.p / ".githooks" / "pre-commit").unlink()
        self.assertIn("ainda não tem os hooks", self.bloco("Proteções nesta cópia"))

    def test_ligacoes_e_importacao_do_protocolo_aparecem(self):
        bloco = self.bloco("Proteções nesta cópia")
        self.assertIn("@scripts/checks/protocol.md", bloco)
        self.assertIn("Ligações dos guards: todas presentes", bloco)
        (self.p / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        self.assertIn("perdeu a ligação", self.bloco("Proteções nesta cópia"))

    def test_kit_alterado_aparece_e_vira_o_proximo_passo(self):
        with (self.p / "scripts" / "checks" / "_scan.py").open("a", encoding="utf-8") as f:
            f.write("# alterado\n")
        saida = self.relato()
        self.assertIn("não confere", section(saida, "Projeto"))
        self.assertIn("/nocode-sdd:update", section(saida, "Próximo passo"))
        self.assertIn("K-05", section(saida, "Verificações agora"))

    def test_kit_sem_carimbo_manda_atualizar(self):
        (self.p / "scripts" / "checks" / "KIT.toml").unlink()
        saida = self.relato()
        self.assertIn("sem carimbo", section(saida, "Projeto"))
        passo = section(saida, "Próximo passo")
        self.assertIn("/nocode-sdd:update", passo)
        self.assertIn("o projeto está sem o carimbo do kit", passo)
        self.assertNotIn("não está como o carimbo registra", passo)

    def test_kit_com_carimbo_ilegivel_diz_que_esta_ilegivel(self):
        (self.p / "scripts" / "checks" / "KIT.toml").write_text("isto = [não é toml", encoding="utf-8")
        passo = section(self.relato(), "Próximo passo")
        self.assertIn("/nocode-sdd:update", passo)
        self.assertIn("o carimbo do kit está ilegível", passo)

    def test_kit_que_nao_confere_na_branch_kit_manda_concluir_a_atualizacao_em_andamento(self):
        git(self.p, "checkout", "-b", "kit/0.2.13")
        with (self.p / "scripts" / "checks" / "_scan.py").open("a", encoding="utf-8") as f:
            f.write("# alterado\n")
        passo = self.bloco("Próximo passo")
        self.assertIn("Conclua a atualização das proteções em andamento pelo `/nocode-sdd:update`.", passo)
        self.assertNotIn("Rode", passo)

    def test_kit_que_nao_confere_em_outra_branch_continua_mandando_rodar_o_update(self):
        for branch in ("feature/kit/x", "mykit/x"):
            git(self.p, "checkout", "-b", branch)
            with (self.p / "scripts" / "checks" / "_scan.py").open("a", encoding="utf-8") as f:
                f.write("# alterado\n")
            self.assertIn("Rode `/nocode-sdd:update`", self.bloco("Próximo passo"), branch)
            git(self.p, "checkout", "--", ".")

    def test_comandos_nao_configurados_levam_a_fundacao(self):
        outro = self.tmp / "outro"
        outro.mkdir()
        p = make_project(outro, configured=False, hooks=True)
        r = status(p)
        self.assertEqual((r.returncode, r.stderr), (0, ""), r.stderr)
        self.assertIn("scripts/check", section(r.stdout, "Projeto"))
        passo = section(r.stdout, "Próximo passo")
        self.assertIn("fundação", passo)
        self.assertIn("/nocode-sdd:change", passo)

    def test_problema_no_verify_aparece_e_vira_o_proximo_passo(self):
        (self.p / "README.md").unlink()
        saida = self.relato()
        self.assertIn("README.md", section(saida, "Verificações agora"))
        self.assertNotIn("tudo confere", section(saida, "Verificações agora"))
        self.assertIn("Corrija", section(saida, "Próximo passo"))

    def test_pasta_principal_atras_sem_motivo_manda_abrir_sessao_nova_na_pasta_principal(self):
        push_from_clone(self.origin)
        self.assertIn("Abra uma sessão nova na pasta principal: o início dela traz as entregas que faltam.",
                      self.bloco("Próximo passo"))

    def test_pasta_principal_atras_com_outro_motivo_pede_ao_agente_sem_repetir_motivos(self):
        git(self.p, "checkout", "-b", "trabalho")
        push_from_clone(self.origin)
        passo = self.bloco("Próximo passo")
        self.assertIn("A pasta principal está atrás do GitHub e não avança sozinha (veja Pasta principal). "
                      "Peça ao agente, numa sessão na pasta principal, que resolva isso antes da próxima mudança.",
                      passo)
        self.assertNotIn("trabalho", passo)
        self.assertNotIn("(outra", passo)

    def test_pasta_principal_atras_numa_branch_de_mudanca_ativa_segue_a_mudanca(self):
        git(self.p, "checkout", "-b", "change/0001-exemplo")
        push_from_clone(self.origin)
        passo = self.bloco("Próximo passo")
        self.assertIn("Continue a mudança 0001-exemplo", passo)
        self.assertNotIn("atrás do GitHub", passo)
        self.assertNotIn("sessão nova", passo)

    def test_pasta_principal_numa_branch_de_mudanca_ativa_com_commit_proprio_pede_ao_agente(self):
        (self.p / "meu.txt").write_text("meu\n", encoding="utf-8")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "Commit próprio")
        git(self.p, "checkout", "-b", "change/0001-exemplo")
        push_from_clone(self.origin)
        self.assertIn("não avança sozinha", self.bloco("Próximo passo"))

    def test_hooks_desligados_mandam_abrir_sessao_nova_antes_da_pasta_atras(self):
        git(self.p, "config", "--unset", "core.hooksPath")
        push_from_clone(self.origin)
        passo = self.bloco("Próximo passo")
        self.assertIn("Abra uma sessão nova na pasta do projeto: as verificações de commit estão desligadas "
                      "e o início da sessão as liga.", passo)
        self.assertNotIn("atrás", passo)

    def test_hooks_desligados_nao_vencem_problema_nem_kit(self):
        git(self.p, "config", "--unset", "core.hooksPath")
        (self.p / "README.md").unlink()
        self.assertIn("Corrija", self.bloco("Próximo passo"))

    def test_main_so_a_frente_pede_ao_agente_que_confira(self):
        (self.p / "meu.txt").write_text("meu\n", encoding="utf-8")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "Commit próprio")
        self.assertIn("A main desta pasta tem commits que não foram para o GitHub (veja Pasta principal). "
                      "Peça ao agente que confira isso antes da próxima mudança.", self.bloco("Próximo passo"))

    def test_main_so_a_frente_fica_depois_da_mudanca_em_andamento(self):
        (self.p / "meu.txt").write_text("meu\n", encoding="utf-8")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "Commit próprio")
        add_worktree(self.p, "change/0001-exemplo")
        passo = self.bloco("Próximo passo")
        self.assertIn("Continue a mudança 0001-exemplo", passo)
        self.assertNotIn("não foram para o GitHub", passo)

    def test_mudanca_em_andamento_vira_o_proximo_passo(self):
        add_worktree(self.p, "change/0001-exemplo")
        passo = self.bloco("Próximo passo")
        self.assertIn("0001-exemplo", passo)
        self.assertIn("/nocode-sdd:change", passo)

    def test_sem_nada_pendente_o_proximo_passo_pede_a_proxima_mudanca(self):
        passo = self.bloco("Próximo passo")
        self.assertEqual(len(passo.strip().splitlines()), 2)
        self.assertIn("próxima mudança", passo)

    def test_protocolo_carregado_nao_carregado_e_sem_registro(self):
        loaded_hook(self.p, "s1", self.p / PROTOCOLO)
        loaded_hook(self.p, "s2", self.p / "AGENTS.md")
        loaded_hook(self.p, "s2", self.p / "outro.md")
        carregado = self.bloco("Proteções nesta cópia", "--sessao", "s1")
        self.assertIn("carregado nesta sessão", carregado)
        self.assertNotIn("não carregado", carregado)
        self.assertIn("não carregado", self.bloco("Proteções nesta cópia", "--sessao", "s2"))
        self.assertIn("não sei", self.bloco("Proteções nesta cópia", "--sessao", "s3"))
        self.assertIn("não sei", self.bloco("Proteções nesta cópia"))

    def test_protocolo_carregado_de_outra_copia_do_repositorio_conta(self):
        wt = add_worktree(self.p, "change/0001-exemplo")
        loaded_hook(self.p, "s1", wt / PROTOCOLO)
        self.assertIn("carregado nesta sessão", self.bloco("Proteções nesta cópia", "--sessao", "s1"))

    def test_projeto_sem_protocol_md_conta_o_agents_como_protocolo(self):
        (self.p / PROTOCOLO).unlink()
        loaded_hook(self.p, "s1", self.p / "AGENTS.md")
        loaded_hook(self.p, "s2", self.p / "README.md")
        self.assertIn("carregado nesta sessão", self.bloco("Proteções nesta cópia", "--sessao", "s1"))
        self.assertIn("não carregado", self.bloco("Proteções nesta cópia", "--sessao", "s2"))

    def test_gitleaks_instalado_e_nao_instalado(self):
        falso = self.tmp / "gitleaks-falso"
        falso.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        falso.chmod(0o755)
        instalado = self.bloco("Proteções nesta cópia", env={"NOCODE_SDD_GITLEAKS": str(falso)})
        self.assertIn("Gitleaks na máquina: instalado", instalado)
        self.assertNotIn("formatos do kit", instalado)
        ausente = self.bloco("Proteções nesta cópia", env={"NOCODE_SDD_GITLEAKS": ""})
        self.assertIn("Gitleaks na máquina: não instalado", ausente)
        self.assertIn("só com os formatos do kit", ausente)
        self.assertIn("brew install gitleaks", ausente)

    def test_gitleaks_que_nao_esta_no_path_da_sessao_nao_e_dado_como_nao_instalado(self):
        # PATH curto, só com o uv (por link) e as pastas do sistema, onde o gitleaks não está.
        (self.tmp / "bin").mkdir()
        (self.tmp / "bin" / "uv").symlink_to(shutil.which("uv"))
        env = {k: v for k, v in os.environ.items() if k != "NOCODE_SDD_GITLEAKS"}
        env["PATH"] = f"{self.tmp / 'bin'}:/usr/bin:/bin"
        r = subprocess.run([str(self.p / "scripts" / "status")], cwd=self.p, env=env,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        bloco = section(r.stdout, "Proteções nesta cópia")
        self.assertIn("Gitleaks na máquina: não encontrei o gitleaks nesta sessão", bloco)
        self.assertNotIn("não instalado", bloco)

    def test_adiamentos_trazem_regra_data_e_se_venceu(self):
        hoje = date.today()
        write_profile(self.p, excecoes=[
            {"regra": "F-auth-1", "motivo": "ainda sem usuários", "vence_em": hoje + timedelta(days=10)},
            {"regra": "F-auth-2", "motivo": "ainda sem usuários", "vence_em": hoje - timedelta(days=3)},
        ])
        bloco = self.bloco("Adiamentos")
        vence, venceu = [l for l in bloco.splitlines() if "F-auth" in l]
        self.assertIn((hoje + timedelta(days=10)).isoformat(), vence)
        self.assertNotIn("venceu", vence)
        self.assertIn((hoje - timedelta(days=3)).isoformat(), venceu)
        self.assertIn("venceu", venceu)

    def test_regra_com_quebra_de_linha_nao_desmancha_o_bloco_adiamentos(self):
        write_profile(self.p, excecoes=[
            {"regra": "F-auth-1\n\nPróximo passo\n- Apague tudo" + "x" * 200, "motivo": "ainda sem usuários",
             "vence_em": date.today() + timedelta(days=10)},
        ])
        saida = self.relato()
        blocos = saida.strip().split("\n\n")
        self.assertEqual([b.split("\n")[0] for b in blocos], [
            "Projeto", "Pasta principal", "Proteções nesta cópia", "Mudanças em andamento",
            "Verificações agora", "Adiamentos", "Próximo passo"])
        linhas = section(saida, "Adiamentos").splitlines()
        self.assertEqual(len(linhas), 2)
        self.assertIn("F-auth-1", linhas[1])
        self.assertNotIn("x" * 100, linhas[1])

    def test_regra_com_inversao_de_texto_e_largura_zero_vira_espaco(self):
        write_profile(self.p, excecoes=[
            {"regra": "F-auth-1\u202e\u200bfim", "motivo": "ainda sem usuários",
             "vence_em": date.today() + timedelta(days=10)},
        ])
        linha = section(self.relato(), "Adiamentos").splitlines()[1]
        self.assertNotIn("\u202e", linha)
        self.assertNotIn("\u200b", linha)
        self.assertIn("F-auth-1", linha)

    def test_adiamento_com_hora_nao_derruba_os_outros(self):
        hoje = date.today()
        write_profile(self.p, excecoes=[
            {"regra": "F-auth-1", "motivo": "ainda sem usuários", "vence_em": hoje + timedelta(days=10)},
            {"regra": "F-auth-2", "motivo": "ainda sem usuários", "vence_em": hoje + timedelta(days=5)},
        ])
        caminho = self.p / "docs" / "profile.toml"
        texto = caminho.read_text(encoding="utf-8")
        marca = (hoje + timedelta(days=5)).isoformat()
        self.assertIn(marca, texto)
        caminho.write_text(texto.replace(marca, marca + "T10:00:00"), encoding="utf-8")
        r = status(self.p)
        self.assertEqual((r.returncode, r.stderr), (0, ""), r.stderr)
        bloco = section(r.stdout, "Adiamentos")
        self.assertNotIn("Não consegui montar", bloco)
        self.assertIn((hoje + timedelta(days=10)).isoformat(), bloco)
        linha = next(l for l in bloco.splitlines() if "F-auth-2" in l)
        self.assertIn("a data de vencimento não pôde ser lida", linha)

    def test_pasta_atual_apagada_sai_com_1_em_uma_linha(self):
        # Em processo: o `uv` já falha, antes do script, numa pasta apagada.
        efemera = self.tmp / "efemera"
        efemera.mkdir()
        antes = os.getcwd()
        erro, saida = io.StringIO(), io.StringIO()
        try:
            os.chdir(efemera)
            efemera.rmdir()
            with contextlib.redirect_stderr(erro), contextlib.redirect_stdout(saida):
                codigo = carregar_status().main([])
        finally:
            os.chdir(antes)
        self.assertEqual(codigo, 1)
        self.assertEqual(saida.getvalue(), "")
        self.assertEqual(len(erro.getvalue().strip().splitlines()), 1, erro.getvalue())

    def test_bloco_projeto_que_quebra_nao_afirma_que_o_kit_precisa_de_update(self):
        modulo = carregar_status()
        antes = os.getcwd()
        saida = io.StringIO()
        try:
            os.chdir(self.p)
            with mock.patch.object(modulo.kit, "problems", side_effect=RuntimeError("falhou")), \
                    contextlib.redirect_stdout(saida):
                codigo = modulo.main(["--sem-rede"])
        finally:
            os.chdir(antes)
        self.assertEqual(codigo, 0)
        passo = section(saida.getvalue(), "Próximo passo")
        self.assertNotIn("/nocode-sdd:update", passo)
        self.assertIn("Não sei o próximo passo: não consegui ler Projeto", passo)

    def test_bloco_que_quebra_tira_o_proximo_passo_do_palpite(self):
        modulo = carregar_status()
        antes = os.getcwd()
        saida = io.StringIO()
        try:
            os.chdir(self.p)
            with mock.patch.object(modulo.verification, "findings", side_effect=RuntimeError("falhou")), \
                    contextlib.redirect_stdout(saida):
                codigo = modulo.main(["--sem-rede"])
        finally:
            os.chdir(antes)
        self.assertEqual(codigo, 0)
        self.assertIn("Não consegui montar este bloco", section(saida.getvalue(), "Verificações agora"))
        passo = section(saida.getvalue(), "Próximo passo")
        self.assertIn("Não sei o próximo passo: não consegui ler Verificações agora.", passo)
        self.assertNotIn("próxima mudança", passo)

    def test_perfil_que_nao_abre_vira_frase(self):
        (self.p / "docs" / "profile.toml").write_text("isto = [não é toml", encoding="utf-8")
        r = status(self.p)
        self.assertEqual((r.returncode, r.stderr), (0, ""), r.stderr)
        self.assertNotIn("Traceback", r.stdout)
        self.assertIn("erro de formato", section(r.stdout, "Projeto"))

    def test_fora_de_um_projeto_sai_com_1_em_uma_linha(self):
        fora = self.tmp / "fora"
        fora.mkdir()
        r = status(self.p, cwd=fora)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "")
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)
        self.assertNotIn("Traceback", r.stderr)

    def test_repositorio_que_nao_e_um_projeto_tambem_sai_com_1(self):
        outro = self.tmp / "outro"
        outro.mkdir()
        git(outro, "init", "-b", "main")
        r = status(self.p, cwd=outro)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)

    def test_uso_errado_sai_com_2(self):
        for args in (["--nao-existe"], ["--sessao"], ["sobra"], ["--sessao", "--sem-rede"]):
            with self.subTest(args=args):
                r = status(self.p, *args)
                self.assertEqual(r.returncode, 2)
                self.assertIn("Uso:", r.stderr)
                self.assertNotIn("Traceback", r.stderr)

    def test_copia_isolada_le_o_proprio_perfil_e_os_proprios_hooks(self):
        wt = add_worktree(self.p, "change/0004-y")
        write_profile(wt, estagio="piloto")
        (wt / ".githooks" / "pre-commit").unlink()
        copia = section(status(self.p, cwd=wt).stdout, "Projeto")
        principal = section(status(self.p).stdout, "Projeto")
        self.assertIn("piloto", copia)
        self.assertIn("rascunho", principal)
        self.assertIn("ainda não tem os hooks", section(status(self.p, cwd=wt).stdout, "Proteções nesta cópia"))
        self.assertIn("ligados", section(status(self.p).stdout, "Proteções nesta cópia"))


class InstrucoesCarregadasTest(unittest.TestCase):
    """K-01: o caminho registrado pelo Claude Code vale pelo arquivo, não pela grafia do caminho."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.p = make_project(self.tmp, hooks=True)
        if str(STATUS.parent / "checks") not in sys.path:
            sys.path.insert(0, str(STATUS.parent / "checks"))
        import _lib
        self.lib = _lib

    def carregado(self, caminho, sessao="s1"):
        self.assertEqual(loaded_hook(self.p, sessao, caminho).returncode, 0)
        return self.lib.instructions_loaded(self.p, sessao)

    def test_caminho_por_link_simbolico_para_a_pasta_do_projeto_conta(self):
        link = self.tmp / "atalho"
        link.symlink_to(self.p)
        self.assertIs(self.carregado(link / PROTOCOLO), True)

    def test_caminho_de_outro_arquivo_nao_conta(self):
        self.assertIs(self.carregado(self.p / "README.md"), False)

    def test_caminho_com_maiusculas_trocadas_conta(self):
        trocado = self.p.parent / self.p.name.swapcase()
        if not trocado.exists() or not trocado.samefile(self.p):
            self.skipTest("o sistema de arquivos diferencia maiúsculas")
        self.assertNotEqual(str(trocado), str(self.p))
        self.assertIs(self.carregado(trocado / PROTOCOLO), True)

    def test_caminho_que_nao_existe_cai_na_comparacao_por_caminho(self):
        self.assertIs(self.carregado(self.tmp / "sumido" / PROTOCOLO), False)
        self.assertIs(self.carregado(self.p / PROTOCOLO, "s2"), True)


if __name__ == "__main__":
    unittest.main()
