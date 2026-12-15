"""Testes da regra de confirmação da pessoa do `pretool` (arquivos sensíveis e `approve`)."""
import importlib.machinery
import importlib.util
import shlex
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    KIT, add_change, add_worktree, git, make_project, pretool, run,
)


def carrega_pretool():
    """O módulo do `pretool` (script sem extensão), para medir o `hooks_rule` sem o `uv`."""
    caminho = str(KIT / "checks" / "pretool")
    carregador = importlib.machinery.SourceFileLoader("pretool_teste", caminho)
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader("pretool_teste", carregador))
    carregador.exec_module(modulo)
    return modulo

RODA_SOZINHO = (
    "O comando de aprovação roda sozinho, sem outros comandos na mesma linha e sem os "
    "caracteres ; | & < > $ nem crase: scripts/checks/approve gate1. "
    "Citar o arquivo dele num comando já conta: para ler ou buscar, use as ferramentas de "
    "leitura e de busca de arquivos."
)
LUGAR_ERRADO = (
    "O comando de aprovação roda a partir da pasta da mudança: "
    "a raiz da cópia do projeto em que a branch é change/<id>."
)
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

    def test_nega_o_que_pula_ou_desliga_os_hooks(self):
        for comando in ("git commit --no-verify -m x", "git commit -nm x", "git commit -anm x",
                        "git push --no-verify", "git -c core.hooksPath=/dev/null commit -m x",
                        "git config core.hooksPath outra", "git config --unset core.hooksPath",
                        "git commit -m x -n", "git add -A && git commit -sn -m x",
                        "git -c CORE.HOOKSPATH=/dev/null commit -m x",
                        "git config core.hooksPath outra && ls",
                        "ls && git config core.hooksPath outra",
                        "git config core.hooksPath .githooks outra",
                        "git add .\ngit commit -n -m x",
                        "git config core.hooksPath outra\ngit add .",
                        "git commit -m 'a; b' -n"):
            decisao, motivo = pretool(self.p, "Bash", {"command": comando})
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("pula ou desliga as verificações que rodam a cada commit", motivo)

    def test_frase_da_recusa_diz_que_citar_conta_e_traz_a_forma_permitida(self):
        decisao, motivo = pretool(self.p, "Bash", {"command": "git config core.hooksPath outra"})
        self.assertEqual(decisao, "deny")
        self.assertIn("Citar a opção ou a chave `core.hooksPath` num comando já conta", motivo)
        self.assertIn("`git config core.hooksPath .githooks`, sozinho", motivo)

    def test_comando_de_varias_linhas_so_e_negado_se_uma_linha_pula_os_hooks(self):
        for comando in ("git add .\ngit commit -m x\ngit log -n 3", "git status\r\ngit log -n 3\n",
                        "git add . \\\n  && git commit -m x",
                        "git commit -m 'primeira linha\nsegunda linha com -n'"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": comando})[0], comando)

    def test_a_regra_de_core_hookspath_vale_por_trecho_de_comando(self):
        for comando in ("cd x && git config core.hooksPath .githooks",
                        "git init -b main && git config core.hooksPath .githooks && git add -A "
                        "&& git commit -m 'Inicia o projeto com o NoCode SDD'",
                        "git config core.hooksPath .githooks && rm -rf x",
                        "git config --get core.hooksPath | cat",
                        "git config core.hooksPath .githooks\ngit status"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": comando})[0], comando)

    def test_nega_o_commit_embrulhado_com_opcoes_antes_de_c_ou_em_grupo(self):
        for comando in ("bash -lc 'git commit -n -m x'", 'bash -e -c "git commit -nm x"',
                        'bash --norc -c "git commit -nm x"', "sh -ec 'git commit -n -m x'",
                        'zsh -lc "git commit -anm x"', 'dash -c "git commit -nm x"',
                        "/bin/bash -lc 'git commit -n -m x'", "sudo bash -lc 'git commit -n -m x'",
                        "bash -o pipefail -c 'git commit -n -m x'",
                        "bash -lc 'git config core.hooksPath outra'"):
            decisao, motivo = pretool(self.p, "Bash", {"command": comando})
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("pula ou desliga as verificações que rodam a cada commit", motivo)

    def test_nao_nega_o_embrulho_com_opcao_que_so_parece(self):
        for comando in ("bash -lc 'git log -n 5'", "bash -e -c 'ls -n'", "bash --norc -c 'git commit -m x'",
                        "git commit -m x -c outro", "ls -lc x", "npm test -- -c"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": comando})[0], comando)

    def test_embrulho_ate_tres_niveis_e_conferido_e_alem_disso_e_negado(self):
        def embrulha(comando, niveis):
            for _ in range(niveis):
                comando = "bash -c " + shlex.quote(comando)
            return comando
        self.assertIsNone(pretool(self.p, "Bash", {"command": embrulha("git log -n 1", 3)})[0])
        decisao, motivo = pretool(self.p, "Bash", {"command": embrulha("git commit -n -m x", 3)})
        self.assertEqual((decisao, "pula ou desliga" in motivo), ("deny", True))
        decisao, motivo = pretool(self.p, "Bash", {"command": embrulha("git log -n 1", 4)})
        self.assertEqual(decisao, "deny")
        self.assertIn("embrulhado demais para ser conferido", motivo)

    def test_muitos_eval_seguidos_respondem_depressa(self):
        regra = carrega_pretool().hooks_rule
        for comando in ("eval " * 30 + "git commit -n -m x", "eval " * 30 + "git log -n 1",
                        'eval "' * 5 + "git log" + '"' * 5, "eval x; " * 40 + "ls"):
            evento = {"tool_name": "Bash", "tool_input": {"command": comando}}
            inicio = time.monotonic()
            regra(evento)
            self.assertLess(time.monotonic() - inicio, 1, comando[:40])
        self.assertEqual(regra({"tool_name": "Bash", "tool_input": {"command": "eval " * 30 + "ls"}})[0], "deny")

    def test_nega_o_commit_que_pula_os_hooks_dentro_de_um_comando_embrulhado(self):
        for comando in ('bash -c "git commit -nm x"', "sh -c 'git commit -n -m x'",
                        'zsh -c "git commit -nm x"', 'eval "git commit -anm x"',
                        "echo `git commit -n -m x`", "echo $(git commit -nm x)",
                        '/bin/bash -c "git commit -nm x"'):
            decisao, motivo = pretool(self.p, "Bash", {"command": comando})
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("pula ou desliga as verificações que rodam a cada commit", motivo)

    def test_nao_nega_o_embrulhado_que_so_parece(self):
        for comando in ('bash -c "git log -n 5"', 'git commit -m "rodei bash -c com -n"',
                        "sh -c 'npm run build -- -n'", 'bash -c "git commit -m x"',
                        'git commit -m "documenta git commit -n"', 'echo "git commit -n"',
                        'grep "git commit -n" README.md'):
            self.assertIsNone(pretool(self.p, "Bash", {"command": comando})[0], comando)

    def test_nao_nega_o_que_so_parece(self):
        for comando in ("git log -n 5", "git commit -m 'explica a opção -n'",
                        "git config core.hooksPath .githooks", "git config --get core.hooksPath",
                        "npm run build -- -n", "git commit -am x", "git commit -m x && ls -n",
                        "git status; git log -n 3"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": comando})[0], comando)

    def test_cerquilha_no_meio_da_palavra_nao_esconde_o_resto_do_comando(self):
        # Para o shell, `#` só abre comentário no começo de uma palavra: em `a#b` o comando segue.
        for comando in ("echo a#b ; git commit -n -m x", "echo a#b && git config core.hooksPath outra",
                        "ls x#y\ngit commit -nm x", "echo a#b ; git -c core.hooksPath=/dev/null commit -m x",
                        "echo a#b ; bash -c 'git commit -n -m x'"):
            decisao, motivo = pretool(self.p, "Bash", {"command": comando})
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("pula ou desliga as verificações que rodam a cada commit", motivo)
        for comando in ("echo a#b ; git log -n 3", "git status # confere a pasta", "ls # don't"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": comando})[0], comando)

    def test_aspa_solta_em_comentario_ou_heredoc_nao_desarma_a_regra(self):
        # Aspa que não fecha é shell válido num comentário e num heredoc; a análise não pode, por
        # causa dela, deixar de tirar as aspas das outras palavras.
        for comando in ("g'i't commit -n -m x # '", "\"git\" commit -n -m x # it's",
                        "bash -c 'git commit -n -m x' # don't",
                        "git -c core.hooks\"Path\"=/dev/null commit -m x # '",
                        "git commit \"-n\" -m x # '",
                        "cat > n <<'EOF'\ndon't\nEOF\n\"git\" commit -n -m x",
                        "ls # c\ngit commit -n -m x",
                        "# don't forget\ngit commit -n -m x # it's fine",
                        "echo ok # '\ngit -c core.hooksPath=/dev/null commit -m x # '",
                        # Parece comentário e o shell roda: nada pode deixar de ser lido.
                        "git commit -m fix\\ #12 -n", "X=\\ #1 git commit -n -m x",
                        "${X:+ #} git commit -n -m x", "` #`git commit -n -m x",
                        "${X:+ #} git commit -m 'a; b' -n", "${X:+ #} git commit -m a\\;b -n"):
            decisao, motivo = pretool(self.p, "Bash", {"command": comando})
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("pula ou desliga as verificações que rodam a cada commit", motivo)

    def test_nega_o_que_pula_os_hooks_em_outras_formas_de_embrulho(self):
        for comando in ("sh -ce 'git commit --no-verify -m x'", "bash -c -- 'git commit --no-verif -m x'",
                        "echo 'git commit --no-verify -m x' | sh", "sh -ce 'git commit -n -m x'",
                        "bash -c -- 'git commit -n -m x'", 'git commit --no-ver"ify" -m x',
                        "bash -c -e 'git commit -n -m x'", "bash -c -x -- 'git commit -n -m x'",
                        "command /usr/bin/git commit -n -m x", "env A=1 /usr/bin/git commit -nm x",
                        "git commit --no-ver\\ify -m x"):
            decisao, motivo = pretool(self.p, "Bash", {"command": comando})
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("pula ou desliga as verificações que rodam a cada commit", motivo)

    def test_nega_a_opcao_de_pular_os_hooks_abreviada(self):
        # O git aceita o começo de uma opção longa enquanto ele não for ambíguo: `--no-veri` basta.
        for comando in ("git commit --no-verif -m x", "git commit --no-veri -m x", "git push --no-verif",
                        "bash -c 'git commit --no-veri -m x'", "git merge --no-verif outra",
                        "bash -lc 'git commit --no-verify -m x'", 'eval "git push --no-verify"'):
            decisao, motivo = pretool(self.p, "Bash", {"command": comando})
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("pula ou desliga as verificações que rodam a cada commit", motivo)
        for comando in ("git commit --no-edit --amend", "git commit --no-verbose -m x",
                        "git merge --no-verify-signatures outra", "git pull --no-verify-signatures"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": comando})[0], comando)

    def test_nega_o_comando_que_cita_a_variavel_que_troca_ou_desliga_o_gitleaks(self):
        for comando in ("NOCODE_SDD_GITLEAKS= git commit -m x", "env NOCODE_SDD_GITLEAKS= git commit -m x",
                        "export NOCODE_SDD_GITLEAKS=/tmp/falso; git commit -m x",
                        "bash -c 'NOCODE_SDD_GITLEAKS= git commit -m x'",
                        'env "NOCODE_SDD_"GITLEAKS= git commit -m x',
                        "env NOCODE_SDD_GITLEAK\\S= git commit -m x",
                        "grep NOCODE_SDD_GITLEAKS scripts/checks/_lib.py"):
            decisao, motivo = pretool(self.p, "Bash", {"command": comando})
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("`NOCODE_SDD_GITLEAKS`, que troca ou desliga a conferência de segredos", motivo)
            self.assertIn("Citar o nome num comando já conta", motivo)

    def test_arquivos_sensiveis_pedem_confirmacao(self):
        p = self.p
        for rel in ("AGENTS.md", "CLAUDE.md", ".claude/settings.json", "scripts/check",
                    "scripts/checks/pretool", ".githooks/pre-commit",
                    ".github/workflows/pr.yml", "docs/product.md", "docs/profile.toml",
                    "components.toml", ".gitleaks.toml", ".gitleaksignore"):
            decisao, motivo = pretool(p, "Edit", {"file_path": str(p / rel)})
            self.assertEqual(decisao, "ask", rel)
            self.assertIn(rel, motivo)

    def test_frase_do_arquivo_diz_o_papel_e_a_mudanca(self):
        p = self.p
        decisao, motivo = pretool(p, "Edit", {"file_path": str(p / "scripts/accept")})
        self.assertEqual(decisao, "ask")
        self.assertEqual(
            motivo,
            "O agente quer alterar scripts/accept, o comando que roda os testes de aceite, "
            "como parte da mudança 0001-exemplo. Você confirma?")
        for rel, papel in (("scripts/check", "o comando das verificações rápidas"),
                           ("scripts/checks/pretool", "as proteções e os comandos de aprovação"),
                           ("scripts/novo", "um comando do projeto"),
                           (".github/workflows/pr.yml", "a verificação automática que roda no GitHub"),
                           ("AGENTS.md", "as instruções que o agente segue"),
                           ("CLAUDE.md", "o arquivo que carrega as instruções"),
                           (".claude/settings.json", "a configuração das proteções"),
                           (".githooks/pre-commit", "as verificações que rodam a cada alteração registrada"),
                           ("scripts/test", "o comando que roda os testes"),
                           ("docs/product.md", "a descrição do produto"),
                           ("docs/profile.toml", "o perfil do projeto"),
                           ("components.toml", "o registro dos componentes")):
            motivo = pretool(p, "Write", {"file_path": str(p / rel)})[1]
            self.assertIn(f"{rel}, {papel}", motivo, rel)
            self.assertIn("como parte da mudança 0001-exemplo", motivo, rel)

    def test_aviso_do_perfil_diz_mudanca_de_perfil_na_branch_de_perfil(self):
        git(self.p, "checkout", "-b", "profile/2026-12-06-piloto")
        decisao, motivo = pretool(self.p, "Write", {"file_path": str(self.p / "docs/profile.toml")})
        self.assertEqual(decisao, "ask")
        self.assertEqual(motivo, "O agente quer alterar docs/profile.toml, o perfil do projeto, numa mudança de perfil. Você confirma?")
        _, outro = pretool(self.p, "Write", {"file_path": str(self.p / "AGENTS.md")})
        self.assertIn("fora de uma mudança em andamento", outro)

    def test_aviso_do_perfil_so_vale_para_a_branch_que_comeca_com_profile(self):
        for branch in ("feature/profile/x", "myprofile/x"):
            git(self.p, "checkout", "-b", branch)
            motivo = pretool(self.p, "Write", {"file_path": str(self.p / "docs/profile.toml")})[1]
            self.assertNotIn("numa mudança de perfil", motivo, branch)
            self.assertIn("docs/profile.toml, o perfil do projeto, fora de uma mudança em andamento", motivo, branch)

    def test_aviso_de_arquivo_de_regras_diz_atualizacao_das_protecoes_na_branch_do_kit(self):
        git(self.p, "checkout", "-b", "kit/0.3.0")
        decisao, motivo = pretool(self.p, "Write", {"file_path": str(self.p / ".claude/settings.json")})
        self.assertEqual(decisao, "ask")
        self.assertEqual(motivo, "O agente quer alterar .claude/settings.json, a configuração das proteções do projeto "
                                 "no aplicativo, numa atualização das proteções. Você confirma?")

    def test_aviso_da_atualizacao_so_vale_para_a_branch_que_comeca_com_kit(self):
        for branch in ("feature/kit/x", "mykit/x"):
            git(self.p, "checkout", "-b", branch)
            motivo = pretool(self.p, "Write", {"file_path": str(self.p / "AGENTS.md")})[1]
            self.assertNotIn("numa atualização das proteções", motivo, branch)

    def test_frase_do_arquivo_fora_de_uma_mudanca(self):
        main = make_project(self.tmp2)
        decisao, motivo = pretool(main, "Edit", {"file_path": str(main / "scripts/build")})
        self.assertEqual(decisao, "ask")
        self.assertEqual(
            motivo,
            "O agente quer alterar scripts/build, o comando que constrói o projeto, "
            "fora de uma mudança em andamento. Você confirma?")

    def test_frase_do_arquivo_usa_a_mudanca_da_copia_em_que_o_arquivo_esta(self):
        p = self.p
        wt = add_worktree(p, "change/0002-x")
        motivo = pretool(p, "Edit", {"file_path": str(wt / "AGENTS.md")})[1]
        self.assertIn("como parte da mudança 0002-x", motivo)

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
        self.assertIn("Reabrir o gate 1 da mudança 0001-exemplo", motivo)

    def test_frase_da_reabertura_diz_o_estagio_e_nao_traz_o_motivo(self):
        p = self.p
        for estagio, texto in (("gate1", "o gate 1"), ("congelamento", "o congelamento do aceite"),
                               ("gate2", "o gate 2")):
            cmd = f'scripts/checks/approve reabertura {estagio} --motivo "segredo do agente"'
            decisao, motivo = pretool(p, "Bash", {"command": cmd})
            self.assertEqual(decisao, "ask", estagio)
            self.assertEqual(
                motivo,
                f"Reabrir {texto} da mudança 0001-exemplo: o que foi aprovado deixa de valer "
                "até nova aprovação. Você confirma?", estagio)
            self.assertNotIn("segredo do agente", motivo)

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
            self.assertEqual((decisao, motivo), ("deny", RODA_SOZINHO), cmd)

    def test_approve_de_subpasta_e_negado(self):
        p = self.p
        (p / "src").mkdir()
        decisao, motivo = pretool(p, "Bash", {"command": "scripts/checks/approve gate1"}, cwd=p / "src")
        self.assertEqual((decisao, motivo), ("deny", LUGAR_ERRADO))

    def test_approve_na_main_e_negado(self):
        main = make_project(self.tmp2)
        self.assertEqual(pretool(main, "Bash", {"command": "scripts/checks/approve gate1"}),
                         ("deny", LUGAR_ERRADO))

    def test_freeze_archive_e_verify_nao_pedem(self):
        for cmd in ("scripts/checks/freeze", "scripts/checks/archive", "scripts/checks/verify --entrega"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": cmd})[0], cmd)

    def test_comando_que_so_fala_de_aprovar_nao_decide(self):
        self.assertIsNone(pretool(self.p, "Bash", {"command": "echo aprovar"})[0])

    def test_opcao_do_programa_rodado_pelo_uv_run_nao_pede_nem_nega(self):
        for comando in ("uv run python -i x.py", "uv run sed -i s/a/b/ f.txt", "uv run pytest --index foo"):
            for modo in ("default", "dontAsk"):
                self.assertEqual(pretool(self.p, "Bash", {"command": comando}, mode=modo),
                                 (None, ""), (comando, modo))

    def test_modos_sem_aviso_negam_em_vez_de_pedir(self):
        p = self.p
        for modo in ("bypassPermissions", "dontAsk"):
            decisao, motivo = pretool(p, "Bash", {"command": "scripts/checks/approve gate1"}, mode=modo)
            self.assertEqual(decisao, "deny", modo)
            self.assertIn(SEM_AVISO, motivo)
        for modo in ("default", "acceptEdits", "auto", "plan"):
            self.assertEqual(pretool(p, "Edit", {"file_path": str(p / "AGENTS.md")}, mode=modo)[0], "ask", modo)

    def test_modo_ausente_ou_desconhecido_nega_em_vez_de_pedir(self):
        p = self.p
        for modo in ("weird", "", None):
            decisao, motivo = pretool(p, "Bash", {"command": "scripts/checks/approve gate1"}, mode=modo)
            self.assertEqual(decisao, "deny", repr(modo))
            self.assertIn(SEM_AVISO, motivo)

    def test_formas_disfarcadas_do_approve_sao_negadas(self):
        p = self.p
        casos = [(cmd, p) for cmd in (
            "scripts/checks//approve gate1", "scripts/checks/appr\\ove gate1",
            'scripts/checks/"approve" gate1', "scripts/checks/appro''ve gate1",
            "scripts/checks/a*e gate1", "scripts/checks/approv? gate1",
            "cd scripts/checks && ./approve gate1", "/tmp/x/approve gate1",
            'scripts/checks/approve reabertura gate1 --motivo ""',
            "scripts/checks/approve reabertura gate1 --motivo ''")]
        casos.append(("./approve gate1", p / "scripts" / "checks"))
        for cmd, cwd in casos:
            decisao, motivo = pretool(p, "Bash", {"command": cmd}, cwd=cwd)
            self.assertEqual((decisao, motivo), ("deny", RODA_SOZINHO), cmd)

    def test_formas_com_variavel_ou_crase_no_approve_sao_negadas(self):
        p = self.p
        for cmd in ("cd scripts/checks && ./approve $G", "cd scripts/checks && ./approve `x`"):
            self.assertEqual(pretool(p, "Bash", {"command": cmd}), ("deny", RODA_SOZINHO), cmd)

    def test_approve_sem_estagio_visivel_e_negado_quando_resolve_para_o_script(self):
        p = self.p
        checks = p / "scripts" / "checks"
        casos = [("./approve", checks), ("cd scripts/checks && ./approve", p),
                 ("cd scripts/checks && xargs ./approve < args.txt", p),
                 ("pushd scripts/checks; ./approve", p), ("../checks/approve", checks)]
        for cmd, cwd in casos:
            self.assertEqual(pretool(p, "Bash", {"command": cmd}, cwd=cwd),
                             ("deny", RODA_SOZINHO), cmd)

    def test_approve_solto_que_resolve_para_outro_arquivo_nao_decide(self):
        p = self.p
        (p / "src").mkdir()
        (p / "src" / "approve").write_text("x\n")
        self.assertIsNone(pretool(p, "Bash", {"command": "ls src/approve"})[0])

    def test_palavra_approve_solta_em_outro_comando_nao_decide(self):
        for cmd in ("curl -s localhost:3000/api/approve",
                    "git commit -m 'Tela de approve de pedidos'",
                    "pytest -k approve", "ls src/approve"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": cmd})[0], cmd)

    def test_comandos_que_nao_tocam_o_approve_nao_decidem(self):
        for cmd in ("ls scripts/checks/*", "ls scripts/checks", "gh pr review --approve",
                    'git commit -m "aprova a mudança"', "scripts/checks/freeze",
                    "cat changes/0001-exemplo/approvals.toml"):
            self.assertIsNone(pretool(self.p, "Bash", {"command": cmd})[0], cmd)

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
