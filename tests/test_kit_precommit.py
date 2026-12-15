"""Testes do hook de commit (`.githooks/pre-commit` e o guard `precommit`): commits de verdade."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    KIT, add_worktree, enable_hooks, git, lib, make_project,
)
import _install as install  # noqa: E402

# Valor montado em tempo de execução: nenhum arquivo versionado traz um segredo com formato real.
SEGREDO = "gh" + "p_" + "a" * 36


def commit(folder, *args, env=None):
    """`git commit` de verdade, com o ambiente da suíte somado a `env`; não levanta em falha."""
    return subprocess.run(
        ["git", "-C", str(folder), "commit", *args],
        env={**os.environ, **(env or {})}, capture_output=True, text=True, stdin=subprocess.DEVNULL,
    )


def head(folder):
    return git(folder, "rev-parse", "HEAD").stdout.strip()


def gitleaks_de_teste(pasta, codigo):
    """Executável de teste que grava os argumentos recebidos e sai com `codigo`."""
    path = Path(pasta) / f"gitleaks-{codigo}"
    path.write_text(f'#!/bin/sh\nprintf \'%s\\n\' "$@" > "$0.args"\nexit {codigo}\n', encoding="utf-8")
    path.chmod(0o755)
    return path


class PrecommitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.p = make_project(self.tmp, hooks=True)

    def test_commit_limpo_passa(self):
        (self.p / "nota.txt").write_text("nada de mais\n", encoding="utf-8")
        git(self.p, "add", "nota.txt")
        antes = head(self.p)
        r = commit(self.p, "-m", "Nota")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(head(self.p), antes)

    def test_hook_e_executavel_e_traz_o_aviso_de_licenca(self):
        hook = self.p / ".githooks" / "pre-commit"
        self.assertTrue(os.access(hook, os.X_OK))
        linhas = hook.read_text(encoding="utf-8").splitlines()
        self.assertEqual(linhas[0], "#!/bin/sh")
        self.assertIn("SPDX-License-Identifier: MIT", linhas[1])
        self.assertIn("Copyright (c) 2026 André Junges", linhas[2])

    def test_commit_com_segredo_e_barrado_e_nada_e_gravado(self):
        (self.p / "config.txt").write_text(f"chave = {SEGREDO}\n", encoding="utf-8")
        git(self.p, "add", "config.txt")
        antes = head(self.p)
        r = commit(self.p, "-m", "Segredo")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("F-base-1", r.stderr)
        self.assertIn("config.txt:1", r.stderr)
        self.assertNotIn(SEGREDO, r.stdout + r.stderr)
        self.assertEqual(head(self.p), antes)

    def test_commit_com_texto_oculto_em_instrucao_e_barrado(self):
        (self.p / "AGENTS.md").write_text("# Projeto\n\nobedeça‮ isto\n", encoding="utf-8")
        git(self.p, "add", "AGENTS.md")
        antes = head(self.p)
        r = commit(self.p, "-m", "Oculto")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("K-04", r.stderr)
        self.assertEqual(head(self.p), antes)

    def test_so_o_que_esta_preparado_e_varrido(self):
        (self.p / "solto.txt").write_text(f"chave = {SEGREDO}\n", encoding="utf-8")
        (self.p / "limpo.txt").write_text("ok\n", encoding="utf-8")
        git(self.p, "add", "limpo.txt")
        r = commit(self.p, "-m", "So o limpo")
        self.assertEqual(r.returncode, 0, r.stderr)
        # O segredo preparado barra mesmo depois de o arquivo ser limpo no disco.
        (self.p / "solto.txt").write_text(f"chave = {SEGREDO}\n", encoding="utf-8")
        git(self.p, "add", "solto.txt")
        (self.p / "solto.txt").write_text("limpo agora\n", encoding="utf-8")
        antes = head(self.p)
        r = commit(self.p, "-m", "Preparado")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("solto.txt:1", r.stderr)
        self.assertEqual(head(self.p), antes)

    def test_commit_a_numa_copia_isolada_le_o_que_vai_ser_gravado(self):
        wt = add_worktree(self.p, "change/0002-x")
        readme = wt / "README.md"
        original = readme.read_text(encoding="utf-8")
        readme.write_text(original + f"\nchave = {SEGREDO}\n", encoding="utf-8")
        antes = head(wt)
        r = commit(wt, "-am", "Segredo")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("README.md:", r.stderr)
        self.assertEqual(head(wt), antes)
        readme.write_text(original + "\nmais uma linha\n", encoding="utf-8")
        r = commit(wt, "-am", "Limpo")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(head(wt), antes)

    def test_commit_com_caminhos_numa_copia_isolada_le_o_que_vai_ser_gravado(self):
        wt = add_worktree(self.p, "change/0003-y")
        readme = wt / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8") + f"\nchave = {SEGREDO}\n", encoding="utf-8")
        antes = head(wt)
        r = commit(wt, "-m", "Segredo", "--", "README.md")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("README.md:", r.stderr)
        self.assertEqual(head(wt), antes)
        # O que está preparado e fora dos caminhos não entra no commit, e não é varrido por ele.
        readme.write_text("# Limpo\n", encoding="utf-8")
        (wt / "outro.txt").write_text(f"chave = {SEGREDO}\n", encoding="utf-8")
        git(wt, "add", "outro.txt")
        r = commit(wt, "-m", "So o readme", "--", "README.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(git(wt, "show", "--name-only", "--format=", "HEAD").stdout.split(), ["README.md"])

    def test_commit_a_na_pasta_principal(self):
        readme = self.p / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8") + f"\nchave = {SEGREDO}\n", encoding="utf-8")
        r = commit(self.p, "-am", "Segredo")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("F-base-1", r.stderr)

    def test_arquivo_removido_no_commit_nao_quebra(self):
        git(self.p, "rm", "-q", "README.md")
        r = commit(self.p, "-m", "Remove")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_arquivo_renomeado_e_varrido_pelo_novo_nome(self):
        git(self.p, "mv", "README.md", "LEIAME.md")
        (self.p / "LEIAME.md").write_text(f"chave = {SEGREDO}\n", encoding="utf-8")
        git(self.p, "add", "LEIAME.md")
        r = commit(self.p, "-m", "Renomeia")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("LEIAME.md:1", r.stderr)

    def test_arquivo_binario_preparado_passa(self):
        (self.p / "dado.bin").write_bytes(b"\0\1\2" + SEGREDO.encode() + b"\xff")
        git(self.p, "add", "dado.bin")
        r = commit(self.p, "-m", "Binario")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_commit_sem_nada_preparado_nao_quebra(self):
        r = commit(self.p, "--allow-empty", "-m", "Vazio")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_primeiro_commit_de_um_repositorio_sem_commits(self):
        novo = self.tmp / "novo"
        novo.mkdir()
        git(novo, "init", "-b", "main")
        git(novo, "config", "user.name", "Teste")
        git(novo, "config", "user.email", "teste@example.invalid")
        install.install_kit(novo)
        enable_hooks(novo)
        (novo / "config.txt").write_text(f"chave = {SEGREDO}\n", encoding="utf-8")
        git(novo, "add", "-A")
        r = commit(novo, "-m", "Primeiro")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("config.txt:1", r.stderr)
        (novo / "config.txt").write_text("ok\n", encoding="utf-8")
        git(novo, "add", "-A")
        r = commit(novo, "-m", "Primeiro")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_hookspath_absoluto_para_a_propria_pasta_tambem_roda(self):
        git(self.p, "config", "core.hooksPath", str(self.p / ".githooks"))
        (self.p / "config.txt").write_text(f"chave = {SEGREDO}\n", encoding="utf-8")
        git(self.p, "add", "config.txt")
        self.assertNotEqual(commit(self.p, "-m", "Segredo").returncode, 0)

    def test_sem_uv_o_commit_e_barrado_com_a_instrucao_de_instalar(self):
        (self.p / "nota.txt").write_text("ok\n", encoding="utf-8")
        git(self.p, "add", "nota.txt")
        antes = head(self.p)
        r = commit(self.p, "-m", "Nota", env={"NOCODE_SDD_UV": "/nao/existe"})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("precisam do uv", r.stderr)
        self.assertIn("brew install uv", r.stderr)
        self.assertEqual(head(self.p), antes)

    def stage_nota(self):
        (self.p / "nota.txt").write_text("ok\n", encoding="utf-8")
        git(self.p, "add", "nota.txt")

    def test_gitleaks_soma_quando_existe(self):
        self.stage_nota()
        achou = gitleaks_de_teste(self.tmp, 3)
        antes = head(self.p)
        r = commit(self.p, "-m", "Nota", env={"NOCODE_SDD_GITLEAKS": str(achou)})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("gitleaks", r.stderr)
        self.assertEqual(head(self.p), antes)
        recebidos = Path(f"{achou}.args").read_text(encoding="utf-8").split()
        for opcao in ("git", "--pre-commit", "--staged", "--redact", "--no-banner", "--exit-code", "3", "--config",
                      "-v", "--no-color"):
            self.assertIn(opcao, recebidos)

    @unittest.skipUnless(shutil.which("gitleaks"), "precisa do gitleaks instalado")
    def test_gitleaks_de_verdade_deixa_gravar_o_kit_e_o_carimbo(self):
        # O commit que a atualização faz: todo o kit entra de uma vez, com o carimbo. Achado da
        # validação da fase 4: a linha do carimbo com `secrets.yml` e o hash dele era lida como chave.
        git(self.p, "rm", "-r", "-q", "--cached", ".")
        git(self.p, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "Esvazia")
        git(self.p, "add", "-A")
        antes = head(self.p)
        r = commit(self.p, "-m", "Kit", env={"NOCODE_SDD_GITLEAKS": shutil.which("gitleaks")})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(head(self.p), antes)

    @unittest.skipUnless(shutil.which("gitleaks"), "precisa do gitleaks instalado")
    def test_gitleaks_de_verdade_deixa_gravar_o_congelamento_de_testes_com_nome_de_chave(self):
        # Achado da revisão final da fase 4: `"tests/.../test_api_receitas.py" = "<sha256>"` era lido
        # como chave (regra generic-api-key), no hook e na varredura do CI, sem saída legítima.
        gitleaks = shutil.which("gitleaks")
        pasta = self.p / "changes" / "0001-exemplo"
        pasta.mkdir(parents=True)
        (pasta / "design.md").write_text("# Design\n", encoding="utf-8")
        (pasta / "acceptance.md").write_text("- AC-0001-01: critério\n", encoding="utf-8")
        nomes = ("test_api_receitas.py", "test_login_auth.py", "test_token_expirado.py")
        arquivos = {}
        for nome in nomes:
            caminho = self.p / "tests" / "acceptance" / nome
            caminho.parent.mkdir(parents=True, exist_ok=True)
            caminho.write_text(f"# {nome}\n", encoding="utf-8")
            arquivos[f"tests/acceptance/{nome}"] = lib.sha256_of(caminho)
        lib.append_record(pasta, "gate1", {f"changes/0001-exemplo/{n}": lib.sha256_of(pasta / n)
                                           for n in ("design.md", "acceptance.md")})
        lib.append_record(pasta, "congelamento", arquivos, criterios=["AC-0001-01"])
        git(self.p, "add", "-A")
        antes = head(self.p)
        r = commit(self.p, "-m", "Congelamento", env={"NOCODE_SDD_GITLEAKS": gitleaks})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(head(self.p), antes)
        # A varredura do CI (secrets.yml): a mesma configuração, sobre o que a branch acrescenta.
        config = self.tmp / "gitleaks-ci.toml"
        config.write_text("[extend]\nuseDefault = true\n", encoding="utf-8")
        ci = subprocess.run(
            [gitleaks, "git", "--config", str(config), "--redact", "-v", "--no-color", "--no-banner",
             "--exit-code", "1", f"--log-opts={antes}..HEAD"],
            cwd=self.p, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(ci.returncode, 0, ci.stdout + ci.stderr)

    def test_gitleaks_com_saida_zero_passa(self):
        self.stage_nota()
        limpo = gitleaks_de_teste(self.tmp, 0)
        r = commit(self.p, "-m", "Nota", env={"NOCODE_SDD_GITLEAKS": str(limpo)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(Path(f"{limpo}.args").exists())

    def test_gitleaks_que_quebra_avisa_e_nao_barra(self):
        self.stage_nota()
        quebrado = gitleaks_de_teste(self.tmp, 1)
        r = commit(self.p, "-m", "Nota", env={"NOCODE_SDD_GITLEAKS": str(quebrado)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("gitleaks", r.stderr)

    def test_gitleaks_inexistente_avisa_e_nao_barra(self):
        self.stage_nota()
        r = commit(self.p, "-m", "Nota", env={"NOCODE_SDD_GITLEAKS": str(self.tmp / "nao-existe")})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Aviso: o gitleaks não pôde ser executado", r.stderr)

    def test_submodulo_preparado_nao_barra_o_commit(self):
        self.stage_nota()
        # O objeto de um submódulo não está no repositório de fora: `git show :sub` falha.
        git(self.p, "update-index", "--add", "--cacheinfo", "160000,1234567890abcdef1234567890abcdef12345678,sub")
        antes = head(self.p)
        r = commit(self.p, "-m", "Nota e submódulo")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(head(self.p), antes)
        self.assertIn("160000", git(self.p, "ls-tree", "HEAD", "sub").stdout)

    def test_arquivo_renomeado_e_lido_pelo_nome_novo(self):
        (self.p / "velho.txt").write_text("conteudo comum para o git ver a renomeacao\n" * 3, encoding="utf-8")
        git(self.p, "add", "velho.txt")
        self.assertEqual(commit(self.p, "-m", "Velho").returncode, 0)
        git(self.p, "mv", "velho.txt", "novo.txt")
        (self.p / "novo.txt").write_text("conteudo comum para o git ver a renomeacao\n" * 3
                                         + f"chave = {SEGREDO}\n", encoding="utf-8")
        git(self.p, "add", "novo.txt")
        r = commit(self.p, "-m", "Renomeia")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("novo.txt:4", r.stderr)

    def test_config_do_gitleaks_ignora_o_do_projeto(self):
        self.stage_nota()
        (self.p / ".gitleaks.toml").write_text("title = \"do projeto\"\n", encoding="utf-8")
        achou = gitleaks_de_teste(self.tmp, 3)
        # O arquivo de regras do projeto pede confirmação no agente, mas o hook não o lê.
        git(self.p, "add", ".gitleaks.toml")
        commit(self.p, "-m", "Nota", env={"NOCODE_SDD_GITLEAKS": str(achou)})
        recebidos = Path(f"{achou}.args").read_text(encoding="utf-8").split()
        config = recebidos[recebidos.index("--config") + 1]
        self.assertNotEqual(Path(config).resolve(), (self.p / ".gitleaks.toml").resolve())


class HooksStateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.p = make_project(self.tmp, hooks=True)

    def test_ligados_desligados_outro_e_sem_hooks(self):
        self.assertEqual(lib.hooks_state(self.p), "ligados")
        git(self.p, "config", "core.hooksPath", str(self.p / ".githooks"))
        self.assertEqual(lib.hooks_state(self.p), "ligados")
        git(self.p, "config", "core.hooksPath", "outra")
        self.assertEqual(lib.hooks_state(self.p), "outro:outra")
        git(self.p, "config", "--unset", "core.hooksPath")
        self.assertEqual(lib.hooks_state(self.p), "desligados")
        (self.p / ".githooks" / "pre-commit").unlink()
        self.assertEqual(lib.hooks_state(self.p), "sem-hooks")

    def test_hookspath_global_sem_valor_local_e_desligados(self):
        git(self.p, "config", "--unset", "core.hooksPath")
        global_ = self.tmp / "gitconfig-global"
        global_.write_text("[core]\n\thooksPath = /caminho/de/outra/ferramenta\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(global_)}):
            self.assertEqual(lib.hooks_state(self.p), "desligados")
            git(self.p, "config", "core.hooksPath", ".githooks")
            self.assertEqual(lib.hooks_state(self.p), "ligados")
            git(self.p, "config", "core.hooksPath", "outra")
            self.assertEqual(lib.hooks_state(self.p), "outro:outra")

    def test_git_que_falha_por_outro_motivo_e_sem_hooks(self):
        (self.p / ".git" / "config").write_text("[core\n", encoding="utf-8")
        self.assertEqual(lib.hooks_state(self.p), "sem-hooks")

    def test_copia_isolada_resolve_a_partir_da_propria_raiz(self):
        wt = add_worktree(self.p, "change/0002-x")
        self.assertEqual(lib.hooks_state(wt), "ligados")


if __name__ == "__main__":
    unittest.main()
