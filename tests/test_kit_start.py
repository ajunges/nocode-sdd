"""Testes do guard de início de sessão (`start`), sempre pelo invólucro `guard`."""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    add_origin, add_worktree, git, make_project, push_from_clone, run_check_script, run_guard, start_hook,
)

SEM_UV = {"NOCODE_SDD_UV": "/nao/existe", "PATH": "/usr/bin:/bin"}


def head(folder, ref="HEAD"):
    return git(folder, "rev-parse", ref).stdout.strip()


class StartTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.p = make_project(self.tmp, hooks=True)
        self.origin = add_origin(self.p)

    def quieto(self, r):
        """O guard nunca bloqueia e nunca fala."""
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        self.assertEqual(r.stderr, "")

    def test_start_liga_os_hooks_desligados_e_continua_mudo(self):
        git(self.p, "config", "--unset", "core.hooksPath")
        self.quieto(start_hook(self.p))
        self.assertEqual(git(self.p, "config", "--get", "core.hooksPath").stdout.strip(), ".githooks")

    def test_start_liga_os_hooks_a_partir_de_uma_copia_isolada(self):
        git(self.p, "config", "--unset", "core.hooksPath")
        wt = add_worktree(self.p, "change/0002-x")
        self.quieto(start_hook(self.p, cwd=wt))
        self.assertEqual(git(self.p, "config", "--get", "core.hooksPath").stdout.strip(), ".githooks")

    def test_start_liga_os_hooks_mesmo_com_um_hookspath_global_na_maquina(self):
        git(self.p, "config", "--unset", "core.hooksPath")
        global_ = self.tmp / "gitconfig-global"
        global_.write_text("[core]\n\thooksPath = /caminho/de/outra/ferramenta\n", encoding="utf-8")
        self.quieto(start_hook(self.p, env={"GIT_CONFIG_GLOBAL": str(global_)}))
        self.assertEqual(git(self.p, "config", "--local", "--get", "core.hooksPath").stdout.strip(),
                         ".githooks")

    def test_start_nao_troca_um_hookspath_que_aponta_para_outro_lugar(self):
        git(self.p, "config", "core.hooksPath", "outra")
        self.quieto(start_hook(self.p))
        self.assertEqual(git(self.p, "config", "--get", "core.hooksPath").stdout.strip(), "outra")

    def test_main_atras_avanca(self):
        enviado = push_from_clone(self.origin)
        self.quieto(start_hook(self.p))
        self.assertEqual(head(self.p), enviado)

    def test_sessao_em_copia_isolada_avanca_a_pasta_principal(self):
        wt = add_worktree(self.p, "change/0002-x")
        antes = head(wt)
        enviado = push_from_clone(self.origin)
        self.quieto(start_hook(self.p, cwd=wt))
        self.assertEqual(head(self.p), enviado)
        self.assertEqual(head(wt), antes)

    def test_pasta_principal_em_outra_branch_nao_muda(self):
        antes = head(self.p)
        git(self.p, "checkout", "-b", "outra")
        push_from_clone(self.origin)
        self.quieto(start_hook(self.p))
        self.assertEqual(head(self.p, "main"), antes)
        self.assertEqual(head(self.p, "outra"), antes)

    def test_alteracao_pendente_no_mesmo_arquivo_fica_intacta(self):
        antes = head(self.p)
        (self.p / "README.md").write_text("alterado aqui\n", encoding="utf-8")
        push_from_clone(self.origin, name="README.md", content="alterado lá\n")
        self.quieto(start_hook(self.p))
        self.assertEqual(head(self.p), antes)
        self.assertEqual((self.p / "README.md").read_text(encoding="utf-8"), "alterado aqui\n")

    def confere_que_o_autostash_nao_mistura(self):
        antes = head(self.p)
        (self.p / "README.md").write_text("alterado aqui\n", encoding="utf-8")
        push_from_clone(self.origin, name="README.md", content="alterado lá\n")
        self.quieto(start_hook(self.p))
        self.assertEqual(head(self.p), antes)
        self.assertEqual((self.p / "README.md").read_text(encoding="utf-8"), "alterado aqui\n")
        self.assertEqual(git(self.p, "stash", "list").stdout, "")

    def test_autostash_do_merge_nao_mistura_a_alteracao_pendente(self):
        git(self.p, "config", "merge.autoStash", "true")
        self.confere_que_o_autostash_nao_mistura()

    def test_autostash_do_rebase_nao_mistura_a_alteracao_pendente(self):
        git(self.p, "config", "pull.rebase", "true")
        git(self.p, "config", "rebase.autoStash", "true")
        self.confere_que_o_autostash_nao_mistura()

    def test_alteracao_pendente_em_outro_arquivo_e_preservada(self):
        (self.p / "README.md").write_text("alterado aqui\n", encoding="utf-8")
        enviado = push_from_clone(self.origin)
        self.quieto(start_hook(self.p))
        self.assertEqual(head(self.p), enviado)
        self.assertEqual((self.p / "README.md").read_text(encoding="utf-8"), "alterado aqui\n")

    def test_main_com_commit_proprio_nao_muda(self):
        (self.p / "local.txt").write_text("local\n", encoding="utf-8")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "Commit só local")
        local = head(self.p)
        push_from_clone(self.origin)
        self.quieto(start_hook(self.p))
        self.assertEqual(head(self.p), local)

    def test_sem_origin_nao_faz_nada(self):
        git(self.p, "remote", "remove", "origin")
        antes = head(self.p)
        self.quieto(start_hook(self.p))
        self.assertEqual(head(self.p), antes)

    def test_origin_inalcancavel_nao_fala(self):
        antes = head(self.p)
        git(self.p, "remote", "set-url", "origin", str(self.tmp / "nao-existe.git"))
        self.quieto(start_hook(self.p))
        self.assertEqual(head(self.p), antes)

    def test_fora_de_repositorio_nao_faz_nada(self):
        fora = self.tmp / "fora"
        fora.mkdir()
        self.quieto(start_hook(self.p, cwd=fora))

    def test_entrada_invalida_nao_quebra(self):
        for entrada in ("", "isto não é json", "[]", json.dumps({"cwd": 7})):
            enviado = push_from_clone(self.origin, content=f"{entrada!r}\n")
            self.quieto(start_hook(self.p, stdin=entrada))
            self.assertEqual(head(self.p), enviado, entrada)

    def test_remoto_que_nao_responde_volta_no_limite(self):
        antes = head(self.p)
        git(self.p, "remote", "set-url", "origin", "ssh://exemplo.invalid/x")
        inicio = time.monotonic()
        r = start_hook(self.p, env={"GIT_SSH_COMMAND": "sh -c 'sleep 30' --",
                                    "NOCODE_SDD_START_TIMEOUT": "1"})
        self.assertLess(time.monotonic() - inicio, 15)
        self.quieto(r)
        self.assertEqual(head(self.p), antes)

    def test_gravacao_demorada_nao_e_interrompida_nem_deixa_trava(self):
        # Um filtro lento segura a gravação dos arquivos além do tempo que o guard espera.
        git(self.p, "config", "filter.lento.smudge", "sh -c 'sleep 6; cat'")
        push_from_clone(self.origin, name=".gitattributes", content="*.lento filter=lento\n")
        self.quieto(start_hook(self.p))
        enviado = push_from_clone(self.origin, name="a.lento", content="conteúdo\n")
        inicio = time.monotonic()
        r = start_hook(self.p, env={"NOCODE_SDD_START_TIMEOUT": "1"})
        self.assertLess(time.monotonic() - inicio, 15)
        self.quieto(r)
        while head(self.p) != enviado and time.monotonic() - inicio < 30:
            time.sleep(0.5)
        self.assertEqual(head(self.p), enviado)
        self.assertFalse((self.p / ".git" / "index.lock").exists())
        self.assertEqual(git(self.p, "status", "--porcelain").stdout, "")

    def test_start_rodado_direto_sai_com_0_e_mudo_mesmo_com_a_gravacao_passando_da_espera(self):
        # Sem o invólucro `guard`, que descarta a saída: um erro do próprio script apareceria aqui.
        git(self.p, "config", "filter.lento.smudge", "sh -c 'sleep 6; cat'")
        push_from_clone(self.origin, name=".gitattributes", content="*.lento filter=lento\n")
        self.quieto(start_hook(self.p))
        enviado = push_from_clone(self.origin, name="a.lento", content="conteúdo\n")
        evento = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(self.p)})
        inicio = time.monotonic()
        self.quieto(run_check_script(self.p, "start", evento))
        while head(self.p) != enviado and time.monotonic() - inicio < 30:
            time.sleep(0.5)
        self.assertEqual(head(self.p), enviado)

    def test_limite_invalido_volta_ao_padrao(self):
        enviado = push_from_clone(self.origin)
        self.quieto(start_hook(self.p, env={"NOCODE_SDD_START_TIMEOUT": "abc"}))
        self.assertEqual(head(self.p), enviado)

    def test_sem_uv_nao_bloqueia_nem_fala(self):
        evento = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(self.p)})
        self.quieto(run_guard(self.p, "start", evento, env=SEM_UV))

    def test_sem_o_script_nao_bloqueia_nem_fala(self):
        (self.p / "scripts" / "checks" / "start").unlink()
        self.quieto(start_hook(self.p))

    def test_tag_chamada_main_nao_impede_o_avanco(self):
        git(self.p, "tag", "main")
        git(self.origin, "tag", "main")
        enviado = push_from_clone(self.origin)
        self.quieto(start_hook(self.p))
        self.assertEqual(head(self.p, "refs/heads/main"), enviado)

    def test_git_dir_herdado_nao_desvia_o_guard(self):
        outro = make_project(self.tmp / "outro")
        enviado = push_from_clone(self.origin)
        herdado = {"GIT_DIR": str(outro / ".git"), "GIT_WORK_TREE": str(outro),
                   "GIT_INDEX_FILE": str(outro / ".git" / "index")}
        self.quieto(start_hook(self.p, env=herdado))
        self.assertEqual(head(self.p), enviado)


if __name__ == "__main__":
    unittest.main()
