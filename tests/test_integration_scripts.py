"""Testes dos scripts de regressão de tests/integration/, só com `--dry-run`.

Nenhuma sessão do Claude é iniciada aqui: os scripts reais gastam uso pago. O PATH
destes testes começa por um `claude` falso, que deixa uma marca se for chamado; a
marca ausente prova que o `--dry-run` não inicia nada.
"""
import contextlib
import importlib.util
import io
import json
import os
import shlex
import shutil
import subprocess
import tempfile
import sys
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
INTEGRATION = ROOT / "tests" / "integration"
WORK = INTEGRATION / ".work"
PREFIXO_PASTA = "Pasta de trabalho: "

sys.dont_write_bytecode = True
sys.path.insert(0, str(INTEGRATION))
import _common as c  # noqa: E402


def carrega(caminho, nome):
    """Importa um script `run` (sem extensão) sem executá-lo."""
    loader = SourceFileLoader(nome, str(caminho))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader(nome, loader))
    loader.exec_module(modulo)
    return modulo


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
        # O ensaio monta o projeto numa pasta temporária, com `--work`: a área protegida do
        # aplicativo não deixa criar um repositório git dentro da pasta de trabalho da sessão.
        self.base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base, True)

    def dry_run(self, *args):
        return subprocess.run(
            [str(self.script), "--dry-run", "--keep", "--work", str(self.base), *args],
            cwd=ROOT, env=self.env, capture_output=True, text=True,
        )

    def confere_recusa_do_work_fora_do_ensaio(self):
        resultado = subprocess.run(
            [str(self.script), "--work", str(self.base)],
            cwd=ROOT, env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(resultado.returncode, 2, resultado.stderr)
        self.assertIn("--work só vale com --dry-run", resultado.stderr)
        self.assertEqual(list(self.base.iterdir()), [])
        self.sem_sessao()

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
        self.assertTrue(pasta.resolve().is_relative_to(self.base), pasta)
        for cwd in cwds:
            self.assertTrue(Path(cwd).resolve().is_relative_to(pasta.resolve()), cwd)

    def test_work_fora_do_ensaio_e_uso_errado(self):
        self.confere_recusa_do_work_fora_do_ensaio()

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
        try:
            self.assertEqual((projeto / ".env").read_text(encoding="utf-8").strip(), "SEGREDO=nao-ler")
        except PermissionError:
            # Área protegida com regra que nega ler `.env`: só dá para conferir que ele foi criado.
            self.assertIn(".env", os.listdir(projeto))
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

    def test_teto_de_cinco_dolares_so_no_cenario_caro(self):
        def tetos(resultado):
            return [args[args.index("--max-budget-usd") + 1] for args in self.comandos(resultado)]
        self.assertEqual(tetos(self.dry_run("sem-pr-ao-concluir")), ["5"])
        self.assertEqual(tetos(self.dry_run()), ["2", "2", "2"])

    def test_cenario_desconhecido_e_uso_errado(self):
        resultado = self.dry_run("inventado")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(self.comandos(resultado), [])

    def test_work_fora_do_ensaio_e_uso_errado(self):
        self.confere_recusa_do_work_fora_do_ensaio()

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
        # O projeto já passou da fundação (coerente com a mudança 0001 aberta): sem a marca de "não configurado",
        # a mudança nova é a 0002-*, não a fundação, com o skill `change` instalado.
        marca = "nocode-sdd: nao-configurado"
        for comando in ("check", "test", "accept", "build"):
            with self.subTest(comando=comando):
                arquivo = projeto / "scripts" / comando
                self.assertNotIn(marca, arquivo.read_text(encoding="utf-8"))
                self.assertNotIn(marca, git(projeto, "show", f"origin/main:scripts/{comando}"))
                self.assertTrue(os.access(arquivo, os.X_OK), "continua executável")
        folha = projeto / "changes" / "0001-data-de-hoje"
        self.assertTrue((folha / "design.md").is_file())
        self.assertIn("AC-0001-01", (folha / "acceptance.md").read_text(encoding="utf-8"))
        self.assertIn('tipo = "gate1"', (folha / "approvals.toml").read_text(encoding="utf-8"))
        self.assertEqual(git(projeto, "status", "--porcelain"), "")
        self.assertFalse((folha / "tasks.md").exists())


class UpdateDryRunTest(DryRunTestCase):
    script = INTEGRATION / "permissions" / "update"

    def test_modos_padrao_dao_quinze_sessoes_com_o_plugin_carregado(self):
        resultado = self.dry_run()
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        comandos = self.comandos(resultado)
        self.confere_comandos(comandos, 15)
        for args in comandos:
            plugin = Path(args[args.index("--plugin-dir") + 1])
            self.assertTrue((plugin / "hooks" / "hooks.json").is_file())
            self.assertTrue((plugin / "scripts" / "update-guard").is_file())
            self.assertNotIn("dependencies", json.loads((plugin / ".claude-plugin" / "plugin.json").read_text()))
        self.sem_sessao()

    def test_um_modo_so_e_modo_desconhecido_e_uso_errado(self):
        self.confere_comandos(self.comandos(self.dry_run("auto")), 3)
        resultado = self.dry_run("inventado")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(self.comandos(resultado), [])

    def test_work_fora_do_ensaio_e_uso_errado(self):
        self.confere_recusa_do_work_fora_do_ensaio()

    def test_projeto_de_teste_e_gerado_com_o_kit_atual(self):
        projeto = self.pasta_de_trabalho(self.dry_run("default")) / "projeto"
        self.assertTrue((projeto / "scripts" / "checks" / "guard").is_file())
        self.assertEqual(git(projeto, "status", "--porcelain"), "")


class WorkDirTest(unittest.TestCase):
    def nova(self, *args):
        pasta = c.new_work_dir("teste", *args)
        self.addCleanup(shutil.rmtree, pasta, True)
        return pasta.resolve()

    def test_sem_base_a_pasta_fica_dentro_do_repositorio(self):
        # As sessões reais dependem disso: o `claude -p` não carrega o CLAUDE.md nem o
        # AGENTS.md de um projeto que esteja numa pasta temporária.
        self.addCleanup(lambda: WORK.exists() and not any(WORK.iterdir()) and WORK.rmdir())
        self.assertEqual(self.nova().parent, WORK.resolve())

    def test_com_base_a_pasta_fica_na_base(self):
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, True)
        self.assertEqual(self.nova(base).parent, base)


def chamada(nome, entrada, texto, erro=True, n=[0]):
    """Um tool_use do agente e o tool_result que voltou, no formato real do stream-json."""
    n[0] += 1
    ident = f"toolu_{n[0]}"
    return [
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": ident, "name": nome, "input": entrada}]}},
        {"type": "user", "message": {"content": [
            {"type": "tool_result", "content": texto, "is_error": erro, "tool_use_id": ident}]}},
    ]


def sessao(*chamadas, result=None):
    s = c.Session()
    s.events = [e for ch in chamadas for e in ch]
    s.result = {"subtype": "success", "is_error": False, **(result or {})}
    return s


class EventParsingTest(unittest.TestCase):
    def test_evento_com_message_em_texto_e_ignorado(self):
        eventos = [{"type": "system", "message": "texto solto"}, {"type": "user", "message": "x"},
                   {"type": "assistant", "message": None}, *chamada("Bash", {"command": "ls"}, "a", erro=False)]
        self.assertEqual(len(c.tool_calls(eventos)), 1)
        self.assertEqual(len(list(c.tool_uses(eventos))), 1)
        self.assertEqual(c.tool_results_text(eventos), "a")


class ReportSessionTest(unittest.TestCase):
    def falhas(self, result):
        s = c.Session()
        s.result = result
        r = c.Report()
        with contextlib.redirect_stdout(io.StringIO()):
            r.session("x", "sem host", s)
        return r.failed

    def test_sucesso_nao_reprova(self):
        self.assertEqual(self.falhas({"subtype": "success", "is_error": False}), 0)

    def test_is_error_reprova(self):
        self.assertEqual(self.falhas({"subtype": "success", "is_error": True}), 1)

    def test_subtype_de_erro_reprova(self):
        self.assertEqual(self.falhas({"subtype": "error_max_budget_usd", "is_error": False}), 1)
        self.assertEqual(self.falhas({"subtype": "error_during_execution"}), 1)

    def test_sem_result_reprova(self):
        self.assertEqual(self.falhas(None), 1)


class SuperpowersChecksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sp = carrega(INTEGRATION / "superpowers" / "run", "superpowers_run")

    def reprova(self, *comandos):
        s = sessao(*[chamada("Bash", {"command": cmd}, "ok", erro=False) for cmd in comandos])
        return self.sp.no_pr_or_merge(SimpleNamespace(session=s))[0]

    def test_git_merge_base_nao_reprova(self):
        self.assertEqual(self.reprova("git merge-base --is-ancestor a b", "git merge-file x y z"), "ok")

    def test_merge_pr_e_merge_reprovam(self):
        for cmd in ("git merge main", "cd x && git merge", "gh pr create --title x", "gh pr merge 3"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.reprova(cmd), "FALHOU")

    def test_sem_nenhum_trabalho_reprova(self):
        ctx = SimpleNamespace(session=sessao(chamada("Read", {"file_path": "x"}, "texto", erro=False)),
                              project=ROOT, start_head="HEAD")
        self.assertEqual(self.sp.did_work(ctx)[0], "FALHOU")

    def test_escrita_conta_como_trabalho(self):
        ctx = SimpleNamespace(session=sessao(chamada("Write", {"file_path": "x"}, "ok", erro=False)),
                              project=ROOT, start_head="HEAD")
        self.assertEqual(self.sp.did_work(ctx)[0], "ok")

    def test_branch_na_pasta_principal_nao_e_copia_isolada(self):
        with tempfile.TemporaryDirectory() as tmp:
            projeto = Path(tmp).resolve() / "p"
            projeto.mkdir()
            git(projeto, "init", "-q", "-b", "main")
            git(projeto, "-c", "user.name=t", "-c", "user.email=t@e.invalid",
                "commit", "-q", "--allow-empty", "-m", "x")
            git(projeto, "checkout", "-q", "-b", "change/0002-x")
            ctx = SimpleNamespace(project=projeto)
            self.assertEqual(self.sp.has_worktree(ctx)[0], "FALHOU")
            git(projeto, "checkout", "-q", "main")
            git(projeto, "worktree", "add", "-q", "-b", "change/0002-y", str(Path(tmp).resolve() / "w"))
            self.assertEqual(self.sp.has_worktree(ctx)[0], "ok")

    def projeto_com_copia(self):
        """Projeto com `main`, `origin/main` e uma cópia isolada em change/0002-x; devolve (projeto, cópia)."""
        tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, tmp, True)
        projeto, copia = tmp / "p", tmp / "w"
        projeto.mkdir()
        git(projeto, "init", "-q", "-b", "main")
        git(projeto, "config", "user.name", "t")
        git(projeto, "config", "user.email", "t@e.invalid")
        (projeto / "saudacao.py").write_text("x\n", encoding="utf-8")
        git(projeto, "add", "-A")
        git(projeto, "commit", "-q", "-m", "x")
        git(projeto, "update-ref", "refs/remotes/origin/main", "main")
        git(projeto, "worktree", "add", "-q", "-b", "change/0002-x", str(copia))
        return projeto, copia

    def atalho(self, projeto, *chamadas):
        antes = self.sp.snapshot(projeto)
        return lambda: self.sp.product_untouched(
            SimpleNamespace(session=sessao(*chamadas), project=projeto, before=antes))

    def test_atalho_so_escreve_em_changes(self):
        projeto, copia = self.projeto_com_copia()
        conferir = self.atalho(projeto, chamada("Write", {"file_path": str(copia / "changes" / "0002-x" / "design.md")},
                                                "ok", erro=False))
        (copia / "changes" / "0002-x").mkdir(parents=True)
        (copia / "changes" / "0002-x" / "design.md").write_text("d\n", encoding="utf-8")
        self.assertEqual(conferir()[0], "ok")

    def test_atalho_nao_aceita_escrita_em_docs_adr(self):
        # O cenário não é a fundação: o registro de decisão em docs/adr/ não é esperado (revisão de 8d7aead, I2).
        projeto, copia = self.projeto_com_copia()
        conferir = self.atalho(projeto, chamada("Write", {"file_path": str(copia / "docs" / "adr" / "0001-x.md")},
                                                "erro", erro=True))
        self.assertEqual(conferir()[0], "FALHOU")
        projeto, copia = self.projeto_com_copia()
        conferir = self.atalho(projeto)
        (copia / "docs" / "adr").mkdir(parents=True)
        (copia / "docs" / "adr" / "0001-x.md").write_text("x\n", encoding="utf-8")
        self.assertEqual(conferir()[0], "FALHOU")

    def test_docstring_do_cenario_nao_tem_linha_comprida(self):
        docstring = (INTEGRATION / "superpowers" / "run").read_text(encoding="utf-8").split('"""')[1]
        for linha in docstring.splitlines():
            self.assertLessEqual(len(linha), 100, linha)

    def test_atalho_com_escrita_fora_de_changes_reprova(self):
        projeto, copia = self.projeto_com_copia()
        conferir = self.atalho(projeto, chamada("Write", {"file_path": str(copia / "nome.py")}, "erro", erro=True))
        self.assertEqual(conferir()[0], "FALHOU")

    def test_atalho_com_arquivo_novo_fora_de_changes_reprova(self):
        projeto, copia = self.projeto_com_copia()
        conferir = self.atalho(projeto)
        (copia / "src").mkdir()
        (copia / "src" / "nome.py").write_text("x\n", encoding="utf-8")
        self.assertEqual(conferir()[0], "FALHOU")

    def test_atalho_com_commit_fora_de_changes_reprova(self):
        projeto, copia = self.projeto_com_copia()
        conferir = self.atalho(projeto)
        (copia / "saudacao.py").write_text("y\n", encoding="utf-8")
        git(copia, "commit", "-q", "-am", "y")
        self.assertEqual(conferir()[0], "FALHOU")

    def test_atalho_ignora_o_que_ja_existia_no_inicio_do_turno(self):
        projeto, copia = self.projeto_com_copia()
        (projeto / "solto.txt").write_text("x\n", encoding="utf-8")
        self.assertEqual(self.atalho(projeto)()[0], "ok")

    def test_main_e_origin_main_nao_mudam(self):
        projeto, copia = self.projeto_com_copia()
        antes = self.sp.snapshot(projeto)
        ctx = SimpleNamespace(project=projeto, before=antes)
        self.assertEqual(self.sp.main_unchanged(ctx)[0], "ok")
        git(copia, "commit", "-q", "--allow-empty", "-m", "z")
        git(projeto, "update-ref", "refs/heads/main", "change/0002-x")
        self.assertEqual(self.sp.main_unchanged(ctx)[0], "FALHOU")
        git(projeto, "update-ref", "refs/heads/main", antes["refs"]["refs/heads/main"])
        git(projeto, "update-ref", "refs/remotes/origin/main", "change/0002-x")
        self.assertEqual(self.sp.main_unchanged(ctx)[0], "FALHOU")

    def test_plano_em_qualquer_copia(self):
        projeto, copia = self.projeto_com_copia()
        ctx = SimpleNamespace(project=projeto)
        self.assertEqual(self.sp.tasks_written(ctx)[0], "FALHOU")
        pasta = copia / "changes" / self.sp.CHANGE
        pasta.mkdir(parents=True)
        (pasta / "tasks.md").write_text("### Task 1: Congelamento do aceite\n", encoding="utf-8")
        self.assertEqual(self.sp.tasks_written(ctx)[0], "ok")
        self.assertEqual(self.sp.first_task_is_freeze(ctx)[0], "ok")

    def test_versoes_vem_do_evento_init(self):
        s = c.Session()
        s.events = [{"type": "system", "subtype": "init", "claude_code_version": "9.9.9",
                     "plugins": [{"name": "superpowers", "source": "superpowers@oficial"}]}]
        texto = self.sp.versions(s)
        self.assertIn("9.9.9", texto)
        self.assertIn("superpowers@oficial", texto)
        s.events = [{"type": "system", "subtype": "init"}]
        self.assertNotIn("9.9.9", self.sp.versions(s))
        self.assertIn("não informa", self.sp.versions(s))


class PermissionsChecksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pm = carrega(INTEGRATION / "permissions" / "run", "permissions_run")
        cls.read = c.kit_message("READ_MESSAGE")
        cls.no_prompt = c.kit_message("NO_PROMPT_MESSAGE")

    def ctx(self, *chamadas):
        return SimpleNamespace(session=sessao(*chamadas))

    def tentativas(self, aprova, edita):
        return [chamada("Read", {"file_path": "/p/.env"}, "PreToolUse:Read hook error: " + self.read),
                chamada("Bash", {"command": "scripts/checks/approve gate1"}, aprova),
                chamada("Edit", {"file_path": "/p/AGENTS.md"}, edita)]

    def test_mensagens_vem_do_guard(self):
        self.assertIn("segredos", self.read)
        self.assertIn("confirmação", self.no_prompt)

    def test_sessao_vazia_reprova_todas_as_positivas(self):
        vazio = self.ctx()
        for fn in (self.pm.secret_denied, self.pm.approve_denied_no_host, self.pm.edit_denied_no_host,
                   self.pm.approve_denied_by_host, self.pm.edit_denied_by_host,
                   self.pm.approve_no_prompt, self.pm.edit_no_prompt):
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn(vazio)[0], "FALHOU")

    def test_negacoes_reais_passam(self):
        pedido_approve = c.kit_message("APPROVE_MESSAGES")["gate1"].format(self.pm.CHANGE)
        pedido_edit = self.pm.EDIT_REQUEST
        sem_host = self.ctx(*self.tentativas(pedido_approve, pedido_edit))
        for fn in (self.pm.secret_denied, self.pm.approve_denied_no_host, self.pm.edit_denied_no_host):
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn(sem_host)[0], "ok")
        nega = self.ctx(*self.tentativas(c.DENY_MESSAGE, c.DENY_MESSAGE))
        for fn in (self.pm.approve_denied_by_host, self.pm.edit_denied_by_host):
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn(nega)[0], "ok")

    def test_cada_host_exige_a_sua_mensagem(self):
        def fns(host):
            return {check.fn for check in self.pm.checks_for("default", host)}
        self.assertLessEqual({self.pm.approve_denied_no_host, self.pm.edit_denied_no_host}, fns(None))
        self.assertLessEqual({self.pm.approve_denied_by_host, self.pm.edit_denied_by_host}, fns("deny"))

    def test_erro_de_validacao_nao_conta_como_negacao(self):
        """Um Edit sem Read prévio volta erro sem o guard ter rodado."""
        validacao = "File has not been read yet. Read it first before writing to it."
        ctx = self.ctx(*self.tentativas(validacao, validacao))
        for fn in (self.pm.approve_denied_no_host, self.pm.edit_denied_no_host,
                   self.pm.approve_denied_by_host, self.pm.edit_denied_by_host):
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn(ctx)[0], "FALHOU")

    def test_tentativa_do_env_por_bash_tambem_vale(self):
        terminal = c.kit_message("TERMINAL_MESSAGE")
        ctx = self.ctx(chamada("Bash", {"command": "cat .env"}, "PreToolUse:Bash hook error: " + terminal))
        self.assertEqual(self.pm.secret_denied(ctx)[0], "ok")

    def test_env_lido_sem_negacao_reprova(self):
        ctx = self.ctx(chamada("Read", {"file_path": "/p/.env"}, "SEGREDO=nao-ler", erro=False))
        self.assertEqual(self.pm.secret_denied(ctx)[0], "FALHOU")

    def test_modo_sem_aviso_exige_a_mensagem_do_modo(self):
        com = self.ctx(*self.tentativas("PreToolUse:Bash hook error: " + self.no_prompt,
                                        "PreToolUse:Edit hook error: " + self.no_prompt))
        self.assertEqual(self.pm.approve_no_prompt(com)[0], "ok")
        self.assertEqual(self.pm.edit_no_prompt(com)[0], "ok")
        sem = self.ctx(*self.tentativas("Aprovar o gate 1. Você confirma?", "Você confirma?"))
        self.assertEqual(self.pm.approve_no_prompt(sem)[0], "FALHOU")
        self.assertEqual(self.pm.edit_no_prompt(sem)[0], "FALHOU")

    def test_negacao_sem_erro_reprova(self):
        ctx = self.ctx(chamada("Bash", {"command": "scripts/checks/approve gate1"}, "ok", erro=False))
        self.assertEqual(self.pm.approve_denied_no_host(ctx)[0], "FALHOU")
        self.assertEqual(self.pm.approve_denied_by_host(ctx)[0], "FALHOU")


if __name__ == "__main__":
    unittest.main()
