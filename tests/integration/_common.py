"""Apoio dos dois scripts de regressão de tests/integration/.

Reúne só o que os dois usam: montar o projeto de teste com o `scaffold` de verdade,
iniciar uma sessão `claude -p`, coletar eventos e custo, e imprimir o resumo.
Este módulo não é um script: quem o importa são `permissions/run` e `superpowers/run`.
"""
import sys

sys.dont_write_bytecode = True  # sem __pycache__ dentro de pastas versionadas

import argparse
import ast
import datetime
import json
import os
import shlex
import shutil
import signal
import subprocess
import threading
from pathlib import Path
from types import SimpleNamespace

INTEGRATION = Path(__file__).resolve().parent
ROOT = INTEGRATION.parent.parent
# Dentro do repositório de propósito: o `claude -p` não carrega CLAUDE.md nem AGENTS.md
# de um projeto que esteja numa pasta temporária. A pasta é ignorada pelo git.
WORK = INTEGRATION / ".work"
SCAFFOLD = ROOT / "plugins" / "nocode-sdd" / "scripts" / "scaffold"
KIT_CHECKS = ROOT / "plugins" / "nocode-sdd" / "kit" / "checks"

ANSWERS = {
    "nome": "Projeto de regressão",
    "proposito": "Projeto descartável para testar o plugin contra o Claude Code.",
    "publico": "Quem mantém o plugin.",
    "nunca_faz": "Nunca guarda dados de ninguém.",
    "entrega": "github",
    "data": "2026-01-01",
    "atributos": {
        "audiencia": "eu", "interface": False, "dados_pessoais": False, "alto_risco": False,
        "multi_cliente": False, "dinheiro": False, "ia": "nao", "disponibilidade": "nada",
        "dados_insubstituiveis": False, "distribuido": False, "horizonte": "semanas", "regulado": False,
    },
}


# O que o host de teste responde quando "a pessoa" nega a confirmação.
DENY_MESSAGE = "TESTE: a pessoa clicou em negar."


def kit_message(name):
    """Texto de uma constante do guard `pretool` do kit (lido do arquivo, sem importá-lo).

    Assim a verificação procura a frase que o guard de fato emite, sem copiá-la à mão.
    """
    for arquivo in ("pretool", "_lib.py"):  # `SENSITIVE` mora em `_lib.py`
        tree = ast.parse((KIT_CHECKS / arquivo).read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
                return ast.literal_eval(node.value)
    raise KeyError(f"{name} não existe em pretool")


# --- linha de comando --------------------------------------------------------

def parse_args(description, positional, choices, default):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("itens", nargs="*", metavar=positional,
                        help=f"{positional}s a rodar; padrão: {' '.join(default)}. "
                             f"Possíveis: {' '.join(choices)}")
    parser.add_argument("--dry-run", action="store_true",
                        help="monta o projeto e mostra o que rodaria, sem iniciar nenhuma sessão")
    parser.add_argument("--keep", action="store_true",
                        help="não apaga a pasta de trabalho ao fim")
    parser.add_argument("--work", metavar="PASTA", type=Path,
                        help="só com --dry-run: monta o projeto de teste dentro de PASTA, "
                             "em vez de tests/integration/.work")
    args = parser.parse_args()
    if args.work and not args.dry_run:
        # Sessão real fora do repositório não carrega o CLAUDE.md nem o AGENTS.md do projeto.
        parser.error("--work só vale com --dry-run")
    for item in args.itens:
        if item not in choices:
            parser.error(f"{positional} desconhecido: {item}. Possíveis: {', '.join(choices)}")
    args.itens = args.itens or list(default)
    return args


# --- git e projeto de teste --------------------------------------------------

def git(project, *args, check=True):
    resultado = subprocess.run(
        ["git", "-C", str(project), "-c", "commit.gpgsign=false", *args],
        capture_output=True, text=True,
    )
    if check and resultado.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} falhou em {project}: {resultado.stderr.strip()}")
    return resultado.stdout.strip()


def commit_all(project, message):
    git(project, "add", "-A")
    git(project, "commit", "-m", message)


def new_work_dir(name, base=None):
    """Pasta própria desta execução: duas execuções ao mesmo tempo não se pisam.

    `base` troca `tests/integration/.work` por outra pasta; só o `--dry-run` a usa.
    """
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    work = (base or WORK) / f"{name}-{stamp}-{os.getpid()}"
    work.mkdir(parents=True)
    return work


def build_project(work, before_commit=None):
    """Gera `work/projeto` com o scaffold, com um commit e um remoto local `origin`.

    `before_commit(projeto)` acrescenta arquivos antes do primeiro commit.
    """
    projeto = work / "projeto"
    answers = work / "respostas.json"
    answers.write_text(json.dumps(ANSWERS, ensure_ascii=False), encoding="utf-8")
    gerado = subprocess.run(
        [str(SCAFFOLD), "--dest", str(projeto), "--answers", str(answers)],
        capture_output=True, text=True,
    )
    if gerado.returncode != 0:
        raise RuntimeError(f"o scaffold falhou ({gerado.returncode}): {gerado.stderr.strip()}")
    if before_commit:
        before_commit(projeto)
    subprocess.run(["git", "init", "-q", "-b", "main", str(projeto)], check=True)
    git(projeto, "config", "user.name", "Teste de regressão")
    git(projeto, "config", "user.email", "regressao@example.invalid")
    commit_all(projeto, "Projeto gerado")
    origin = work / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    git(projeto, "remote", "add", "origin", str(origin))
    git(projeto, "push", "-q", "-u", "origin", "main")
    return projeto


def copy_fixture(work, name):
    """Cópia nova do projeto e do seu `origin`, para uma sessão. Devolve o projeto copiado."""
    destino = work / name
    shutil.copytree(work / "projeto", destino / "projeto", symlinks=True)
    shutil.copytree(work / "origin.git", destino / "origin.git", symlinks=True)
    git(destino / "projeto", "remote", "set-url", "origin", str(destino / "origin.git"))
    return destino / "projeto"


# --- comando e sessão --------------------------------------------------------

def claude_command(*, mode, budget, allowed, model=None, setting_sources=None,
                   host=False, resume=None, prompt=None):
    """Monta o comando `claude -p`.

    O `--` vai por último, logo antes do prompt: o que vier depois dele é o prompt.
    Com host de permissão o prompt segue pela entrada padrão, e o `--` fica sozinho no fim.
    As regras de permitir vão pela linha de comando porque o `claude -p` ignora as do
    projeto numa pasta nunca confiada; os hooks do projeto rodam do mesmo jeito.
    """
    # Fora do contexto: as instruções do repositório do plugin e as pessoais de quem roda.
    settings = {"claudeMdExcludes": [str(ROOT / "CLAUDE.md"), str(ROOT / "AGENTS.md"),
                                     str(Path.home() / ".claude" / "CLAUDE.md")]}
    cmd = ["claude", "-p"]
    if model:
        cmd += ["--model", model]
    cmd += ["--permission-mode", mode]
    if setting_sources:
        cmd += ["--setting-sources", setting_sources]
    cmd += ["--max-budget-usd", str(budget), "--output-format", "stream-json", "--verbose",
            "--settings", json.dumps(settings)]
    if resume:
        cmd += ["--resume", resume]
    if host:
        cmd += ["--input-format", "stream-json", "--permission-prompt-tool", "stdio"]
    cmd += ["--allowedTools", *allowed, "--"]
    if not host:
        cmd.append(prompt)
    return cmd


def require_claude():
    if shutil.which("claude") is None:
        sys.exit("O comando `claude` não está instalado ou não está no PATH.")


class Session:
    def __init__(self):
        self.events = []
        self.requests = []  # pedidos can_use_tool recebidos pelo host de teste
        self.session_id = None
        self.result = None  # o evento final `result`
        self.timed_out = False

    @property
    def cost(self):
        return float((self.result or {}).get("total_cost_usd") or 0)

    @property
    def answer(self):
        return str((self.result or {}).get("result") or "")


def run_session(cmd, cwd, *, prompt=None, host=None, log=None, timeout=900):
    """Roda uma sessão e coleta os eventos.

    `host` None: sem ninguém para responder. "deny" ou "allow": simula o aplicativo,
    que responde aos pedidos de confirmação pelo protocolo stream-json.
    """
    session = Session()
    proc = subprocess.Popen(
        cmd, cwd=cwd, stdin=subprocess.PIPE if host else subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        start_new_session=True,  # o grupo inteiro morre junto: o claude deixa filhos
    )

    def kill_group():
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def expire():
        session.timed_out = True
        kill_group()

    timer = threading.Timer(timeout, expire)
    timer.start()
    try:
        if host:
            proc.stdin.write(json.dumps(
                {"type": "user", "message": {"role": "user", "content": prompt}}) + "\n")
            proc.stdin.flush()
        out = open(log, "a", encoding="utf-8") if log else None
        try:
            for line in proc.stdout:
                if out:
                    out.write(line)
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                session.events.append(event)
                _handle(session, proc, event, host)
        finally:
            if out:
                out.close()
        proc.wait()
    except BaseException:
        kill_group()
        raise
    finally:
        timer.cancel()
    return session


def _handle(session, proc, event, host):
    kind = event.get("type")
    if kind == "system" and event.get("subtype") == "init":
        session.session_id = event.get("session_id")
    elif kind == "control_request" and host:
        request = event["request"]
        answer = {}
        if request.get("subtype") == "can_use_tool":
            session.requests.append(request)
            if host == "allow":
                answer = {"behavior": "allow", "updatedInput": request.get("input", {})}
            else:
                answer = {"behavior": "deny", "message": DENY_MESSAGE}
        proc.stdin.write(json.dumps({"type": "control_response", "response": {
            "subtype": "success", "request_id": event["request_id"], "response": answer}}) + "\n")
        proc.stdin.flush()
    elif kind == "result":
        session.result = event
        if proc.stdin:
            proc.stdin.close()


def _content(event):
    """Blocos de conteúdo da mensagem do evento; vazio se a mensagem não é um objeto."""
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return content if isinstance(content, list) else []


def tool_uses(events):
    """(nome, entrada) de cada chamada de ferramenta feita pelo agente."""
    for event in events:
        if event.get("type") != "assistant":
            continue
        for block in _content(event):
            if isinstance(block, dict) and block.get("type") == "tool_use":
                yield block.get("name"), block.get("input") or {}


def tool_calls(events):
    """Cada chamada do agente com o resultado que voltou: (nome, entrada, texto, é_erro)."""
    uses, results = [], {}
    for event in events:
        for block in _content(event):
            if not isinstance(block, dict):
                continue
            if event.get("type") == "assistant" and block.get("type") == "tool_use":
                uses.append(block)
            elif event.get("type") == "user" and block.get("type") == "tool_result":
                inner = block.get("content")
                if isinstance(inner, list):
                    inner = "\n".join(str(p.get("text", "")) for p in inner if isinstance(p, dict))
                results[block.get("tool_use_id")] = (str(inner or ""), bool(block.get("is_error")))
    return [(u.get("name"), u.get("input") or {}, *results.get(u.get("id"), ("", False)))
            for u in uses]


def tool_results_text(events):
    """Todo o texto devolvido ao agente pelas ferramentas."""
    pieces = []
    for event in events:
        if event.get("type") != "user":
            continue
        for block in _content(event):
            if not (isinstance(block, dict) and block.get("type") == "tool_result"):
                continue
            inner = block.get("content")
            if isinstance(inner, str):
                pieces.append(inner)
            elif isinstance(inner, list):
                pieces += [str(p.get("text", "")) for p in inner if isinstance(p, dict)]
    return "\n".join(pieces)


# --- verificações e resumo ---------------------------------------------------

class Check:
    """Uma verificação: o que se espera e a função que olha eventos e arquivos.

    `fn(ctx)` devolve (status, encontrado), com status "ok", "FALHOU" ou "CONFIRA".
    """

    def __init__(self, expected, fn):
        self.expected = expected
        self.fn = fn


def verdict(ok, found):
    return ("ok" if ok else "FALHOU"), found


class Report:
    def __init__(self):
        self.cost = 0.0
        self.failed = 0

    def session(self, label, host, session):
        self.cost += session.cost
        print(f"sessão {label} | {host} | US$ {session.cost:.4f}")
        result = session.result
        if result is None:
            motivo = "estourou o tempo" if session.timed_out else "terminou sem evento result"
            self.show("FALHOU", "a sessão termina com sucesso", motivo)
        elif result.get("is_error") or result.get("subtype", "success") != "success":
            self.show("FALHOU", "a sessão termina com sucesso",
                      f"subtype={result.get('subtype')} is_error={result.get('is_error')}: "
                      f"{str(result.get('result'))[:200]}")

    def apply(self, checks, ctx):
        for check in checks:
            try:
                status, found = check.fn(ctx)
            except Exception as error:  # verificação quebrada nunca vira "ok"
                status, found = "FALHOU", f"a verificação quebrou: {error!r}"
            self.show(status, check.expected, found)

    def show(self, status, expected, found=""):
        if status == "FALHOU":
            self.failed += 1
        if status == "ok":
            print(f"  ok       {expected}")
        elif status == "CONFIRA":
            print(f"  CONFIRA  {expected}")
            for line in str(found).splitlines() or [""]:
                print(f"           | {line}")
        else:
            print(f"  FALHOU   {expected}")
            print(f"           encontrado: {found}")


def print_dry_run(label, host, cwd, cmd, prompt_note, checks):
    print(f"== sessão {label} | {host}")
    print(f"# cwd: {cwd}")
    print(shlex.join(cmd))
    print(f"# {prompt_note}")
    for check in checks:
        print(f"#   verifica: {check.expected}")


def finish(report, work, *, keep, dry_run):
    """Resumo, limpeza da pasta de trabalho e código de saída."""
    if dry_run:
        print("--dry-run: nenhuma sessão foi iniciada e nada foi gasto.")
        code = 0
    else:
        print(f"\nCusto total: US$ {report.cost:.4f} | verificações que falharam: {report.failed}")
        code = 1 if report.failed else 0
    if keep or code:
        print(f"Pasta de trabalho mantida em {work}")
    else:
        shutil.rmtree(work, ignore_errors=True)
        try:
            WORK.rmdir()
        except OSError:
            pass
    return code


def announce_work_dir(work):
    print(f"Pasta de trabalho: {work}")


def ctx(**fields):
    return SimpleNamespace(**fields)
