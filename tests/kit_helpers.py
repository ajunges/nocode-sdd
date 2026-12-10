"""Apoio dos testes do kit: projetos git descartáveis e execução dos scripts."""
import json
import os
import shutil
import tempfile
import subprocess
import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import quoteattr

# Os testes não herdam a configuração do git da máquina (hooks de commit, assinatura,
# aliases): ela mudaria o resultado de uma máquina para outra.
_EMPTY_GIT_CONFIG = tempfile.NamedTemporaryFile(prefix="gitconfig-vazio-", delete=True)
os.environ["GIT_CONFIG_GLOBAL"] = _EMPTY_GIT_CONFIG.name
os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
# O hook de commit soma o gitleaks quando ele existe na máquina; vazia, a variável o desliga,
# e a suíte não depende do que está instalado. O teste do gitleaks define a sua.
os.environ["NOCODE_SDD_GITLEAKS"] = ""

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "nocode-sdd"
KIT = PLUGIN / "kit"

# Os testes importam `_lib` direto da pasta do kit; sem isto, o Python
# deixaria um __pycache__ dentro do plugin.
sys.dont_write_bytecode = True
sys.path.insert(0, str(KIT / "checks"))
sys.path.insert(0, str(PLUGIN / "scripts"))
import _install as install  # noqa: E402
import _lib as lib  # noqa: E402
import _profile  # noqa: E402


def git(project, *args):
    return subprocess.run(
        ["git", "-C", str(project), *args],
        check=True, capture_output=True, text=True,
    )


def _copy_files(source, target):
    target.mkdir(parents=True, exist_ok=True)
    for f in sorted(source.iterdir()):
        if f.is_file():
            shutil.copy2(f, target / f.name)


def write_check(project, body):
    """Sobrescreve scripts/check com um script `sh` (executável) com esse corpo."""
    path = Path(project) / "scripts" / "check"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


def enable_hooks(project):
    """Liga os hooks do projeto, como o `setup` faz: `core.hooksPath` aponta para `.githooks`."""
    git(project, "config", "core.hooksPath", ".githooks")


def make_project(tmp, branch="main", stage="rascunho", configured=True, hooks=False):
    """Cria um repositório com o kit instalado (e carimbado), tudo num commit, na branch pedida.

    Grava um perfil válido no `stage`. Com `configured`, tira a marca de "não configurado"
    dos quatro comandos copiados, como a mudança de fundação fará. Com `hooks`, liga os hooks de
    git depois do commit inicial; por padrão ficam desligados, porque cada commit pelo hook custa
    uma partida do `uv` e só os testes em que o hook é o objeto precisam dele.
    """
    project = Path(tmp).resolve() / "project"
    project.mkdir(parents=True)
    git(project, "init", "-b", "main")
    git(project, "config", "user.name", "Teste")
    git(project, "config", "user.email", "teste@example.invalid")
    install.install_kit(project)
    (project / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    (project / "README.md").write_text(
        "# Projeto de teste\n\n## Como rodar\n\nAinda não definido.\n\n"
        "## Onde está publicado\n\nAinda não está publicado.\n\n"
        "## Como desligar\n\nNão se aplica.\n", encoding="utf-8")
    (project / "docs").mkdir(exist_ok=True)
    (project / "docs" / "product.md").write_text(
        "# O produto\n\n## Propósito\n\nTeste.\n\n## Para quem\n\nTestes.\n\n"
        "## O que o produto nunca faz\n\nNada.\n", encoding="utf-8")
    _copy_files(KIT / "commands", project / "scripts")
    if configured:
        for name in (c.removeprefix("scripts/") for c in _profile.COMMANDS):
            path = project / "scripts" / name
            linhas = path.read_text(encoding="utf-8").splitlines(keepends=True)
            path.write_text("".join(l for l in linhas if _profile.MARKER not in l), encoding="utf-8")
    write_profile(project, estagio=stage)
    git(project, "add", "-A")
    git(project, "commit", "-m", "Projeto de teste")
    if branch != "main":
        git(project, "checkout", "-b", branch)
    if hooks:
        enable_hooks(project)
    return project


def add_worktree(project, branch):
    """Cria a cópia isolada em .claude/worktrees/<nome>, a partir da main."""
    name = branch.removeprefix("change/")
    path = Path(project) / ".claude" / "worktrees" / name
    git(project, "worktree", "add", "-b", branch, str(path), "main")
    return path


def add_change(project, change_id="0001-exemplo", criteria=("AC-0001-01", "AC-0001-02")):
    """Cria design.md e acceptance.md da mudança, faz o commit e devolve a pasta."""
    folder = Path(project) / "changes" / change_id
    folder.mkdir(parents=True)
    (folder / "design.md").write_text(f"# Design {change_id}\n", encoding="utf-8")
    linhas = [f"# Aceite {change_id}", ""] + [f"- {c}: critério" for c in criteria]
    (folder / "acceptance.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-m", f"Adiciona a mudança {change_id}")
    return folder


def run(project, script, *args, cwd=None, env=None):
    """Roda scripts/checks/<script>; sem GITHUB_HEAD_REF herdado do ambiente."""
    child_env = {**os.environ, **(env or {})}
    if not (env and "GITHUB_HEAD_REF" in env):
        child_env.pop("GITHUB_HEAD_REF", None)
    return subprocess.run(
        [str(Path(project) / "scripts" / "checks" / script), *args],
        cwd=cwd or project, env=child_env, capture_output=True, text=True,
    )


def write_junit(project, results, root_tag="testsuites"):
    """Grava reports/acceptance.xml; valores: passed, failed ou skipped."""
    casos = []
    for name, status in results.items():
        corpo = {"passed": "", "failed": "<failure/>", "skipped": "<skipped/>"}[status]
        casos.append(f"<testcase name={quoteattr(name)}>{corpo}</testcase>")
    suite = f'<testsuite name="acceptance">{"".join(casos)}</testsuite>'
    xml = suite if root_tag == "testsuite" else f"<{root_tag}>{suite}</{root_tag}>"
    path = Path(project) / "reports" / "acceptance.xml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('<?xml version="1.0" encoding="utf-8"?>\n' + xml + "\n", encoding="utf-8")


def run_guard(project, name, stdin, env=None):
    """Roda `scripts/checks/guard <name>` com `stdin`; não levanta em saída diferente de 0.

    Com `env`, ele SUBSTITUI o ambiente inteiro; se faltar HOME, aponta para uma
    pasta vazia, para que ~/.local/bin e ~/.cargo/bin não tenham um uv.
    """
    child_env = None
    home = None
    if env is not None:
        child_env = dict(env)
        for var in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM"):
            child_env.setdefault(var, os.environ[var])
        if "HOME" not in child_env:
            home = tempfile.TemporaryDirectory()
            child_env["HOME"] = home.name
    else:
        child_env = {k: v for k, v in os.environ.items() if k != "GITHUB_HEAD_REF"}
    try:
        return subprocess.run(
            [str(Path(project) / "scripts" / "checks" / "guard"), name],
            input=stdin, cwd=project, env=child_env, capture_output=True, text=True,
        )
    finally:
        if home:
            home.cleanup()


def read_event(rel):
    """JSON de um evento PreToolUse de `Read` para o caminho `rel`."""
    return json.dumps({
        "hook_event_name": "PreToolUse", "tool_name": "Read",
        "tool_input": {"file_path": rel}, "permission_mode": "default",
    })


def pretool(project, tool, tool_input, mode="default", cwd=None, env=None):
    """Roda `guard pretool` com o evento; devolve (decisão ou None, motivo).

    `env` é somado ao ambiente herdado.

    Saída diferente de 0 levanta AssertionError: guard quebrado nunca pode
    parecer uma negação.
    """
    cwd = Path(cwd) if cwd else Path(project)
    event = {
        "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input,
        "permission_mode": mode, "cwd": str(cwd),
    }
    if mode is None:
        del event["permission_mode"]
    event = json.dumps(event)
    child_env = {k: v for k, v in os.environ.items() if k != "GITHUB_HEAD_REF"}
    child_env.update(env or {})
    result = subprocess.run(
        [str(Path(project) / "scripts" / "checks" / "guard"), "pretool"],
        input=event, cwd=cwd, env=child_env, capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise AssertionError(f"guard saiu com {result.returncode}: {result.stderr}")
    if not result.stdout.strip():
        return None, ""
    saida = json.loads(result.stdout)["hookSpecificOutput"]
    return saida["permissionDecision"], saida["permissionDecisionReason"]


def approve_and_freeze(project, change_dir):
    """Aprova o gate 1 e grava o congelamento, como o `freeze` fará.

    Cria e faz o commit de tests/acceptance/test_ac_<número>.py; o congelamento
    guarda os hashes de acceptance.md e desse arquivo, com todos os critérios.
    """
    project, change_dir = Path(project), Path(change_dir)
    resultado = run(project, "approve", "gate1")
    if resultado.returncode != 0:
        raise AssertionError(f"approve gate1 falhou: {resultado.stderr}")
    number = change_dir.name[:4]
    teste = project / "tests" / "acceptance" / f"test_ac_{number}.py"
    teste.parent.mkdir(parents=True, exist_ok=True)
    teste.write_text("# teste de aceite de exemplo\n", encoding="utf-8")
    git(project, "add", str(teste))
    git(project, "commit", "-m", f"Adiciona o teste de aceite {number}")
    acceptance = change_dir / "acceptance.md"
    lib.append_record(
        change_dir, "congelamento",
        {p.relative_to(project).as_posix(): lib.sha256_of(p) for p in (acceptance, teste)},
        criterios=lib.criteria_ids(acceptance, number),
    )


def walk_to_gate2(project, change_dir):
    """Percorre tudo até o gate 2: congelamento, relatório verde, report.md e `approve gate2`."""
    project, change_dir = Path(project), Path(change_dir)
    approve_and_freeze(project, change_dir)
    criterios = lib.criteria_ids(change_dir / "acceptance.md", change_dir.name[:4])
    write_junit(project, {c.lower().replace("-", "_"): "passed" for c in criterios})
    (change_dir / "report.md").write_text("# Relatório\n\nImpedimentos: nenhum\n", encoding="utf-8")
    resultado = run(project, "approve", "gate2")
    if resultado.returncode != 0:
        raise AssertionError(f"approve gate2 falhou: {resultado.stderr}")


def stop_hook(project, cwd=None, stop_hook_active=False, env=None, session_id=None):
    """Roda `guard stop` com um evento Stop; `env` é somado ao ambiente herdado."""
    cwd = Path(cwd) if cwd else Path(project)
    event = {"hook_event_name": "Stop", "cwd": str(cwd), "stop_hook_active": stop_hook_active}
    if session_id is not None:
        event["session_id"] = session_id
    event = json.dumps(event)
    child_env = {k: v for k, v in os.environ.items() if k != "GITHUB_HEAD_REF"}
    child_env.update(env or {})
    return subprocess.run(
        [str(Path(project) / "scripts" / "checks" / "guard"), "stop"],
        input=event, cwd=cwd, env=child_env, capture_output=True, text=True,
    )


def add_origin(project):
    """Cria `<pai>/origin.git` a partir do projeto, registra-o como `origin` e busca."""
    project = Path(project)
    origin = project.parent / "origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(project), str(origin)],
                   check=True, capture_output=True, text=True)
    git(project, "remote", "add", "origin", str(origin))
    git(project, "fetch", "origin")
    return origin


def push_from_clone(origin, name="f.txt", content="novo\n"):
    """Envia à `main` de `origin` um commit feito num clone à parte; devolve o hash."""
    origin = Path(origin)
    clone = Path(tempfile.mkdtemp(dir=origin.parent, prefix="clone-"))
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)],
                   check=True, capture_output=True, text=True)
    git(clone, "config", "user.name", "Teste")
    git(clone, "config", "user.email", "teste@example.invalid")
    (clone / name).write_text(content, encoding="utf-8")
    git(clone, "add", "-A")
    git(clone, "commit", "-m", "Mudança entregue por outro caminho")
    git(clone, "push", "origin", "HEAD:refs/heads/main")
    return git(clone, "rev-parse", "HEAD").stdout.strip()


def start_hook(project, cwd=None, env=None, stdin=None):
    """Roda `guard start` com um evento SessionStart (ou com `stdin`); `env` é somado ao herdado."""
    cwd = Path(cwd) if cwd else Path(project)
    if stdin is None:
        stdin = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(cwd)})
    child_env = {k: v for k, v in os.environ.items() if k != "GITHUB_HEAD_REF"}
    child_env.update(env or {})
    return subprocess.run(
        [str(Path(project) / "scripts" / "checks" / "guard"), "start"],
        input=stdin, cwd=cwd, env=child_env, capture_output=True, text=True,
    )


def loaded_hook(project, session_id, file_path, cwd=None, env=None, stdin=None):
    """Roda `guard loaded` com um evento InstructionsLoaded (ou com `stdin`); `env` é somado ao herdado."""
    cwd = Path(cwd) if cwd else Path(project)
    if stdin is None:
        stdin = json.dumps({
            "hook_event_name": "InstructionsLoaded", "session_id": session_id,
            "file_path": str(file_path), "cwd": str(cwd),
        })
    child_env = {k: v for k, v in os.environ.items() if k != "GITHUB_HEAD_REF"}
    child_env.update(env or {})
    return subprocess.run(
        [str(Path(project) / "scripts" / "checks" / "guard"), "loaded"],
        input=stdin, cwd=cwd, env=child_env, capture_output=True, text=True,
    )


def run_check_script(project, script, stdin, cwd=None, env=None):
    """Roda `scripts/checks/<script>` direto, sem o invólucro `guard`, com `stdin`; `env` é somado ao herdado."""
    cwd = Path(cwd) if cwd else Path(project)
    child_env = {k: v for k, v in os.environ.items() if k != "GITHUB_HEAD_REF"}
    child_env.update(env or {})
    return subprocess.run(
        [str(Path(project) / "scripts" / "checks" / script)],
        input=stdin, cwd=cwd, env=child_env, capture_output=True, text=True,
    )


def status(project, *args, cwd=None, env=None):
    """Roda `scripts/status`; `env` é somado ao ambiente herdado."""
    cwd = Path(cwd) if cwd else Path(project)
    child_env = {k: v for k, v in os.environ.items() if k != "GITHUB_HEAD_REF"}
    child_env.update(env or {})
    return subprocess.run(
        [str(Path(project) / "scripts" / "status"), *args],
        cwd=cwd, env=child_env, capture_output=True, text=True,
    )


SCAFFOLD = ROOT / "plugins" / "nocode-sdd" / "scripts" / "scaffold"


def scaffold(dest, answers):
    """Roda o `scaffold` de verdade; devolve o CompletedProcess."""
    return subprocess.run(
        [str(SCAFFOLD), "--dest", str(dest), "--answers", str(answers)],
        capture_output=True, text=True,
    )


def tree(path):
    """Caminho relativo -> (conteúdo, bit de execução), sem `.git`."""
    path = Path(path)
    resultado = {}
    for f in sorted(path.rglob("*")):
        rel = f.relative_to(path)
        if ".git" in rel.parts or not f.is_file():
            continue
        resultado[rel.as_posix()] = (f.read_bytes(), bool(f.stat().st_mode & 0o100))
    return resultado


def init_git(path):
    """Inicia um repositório em `path` com um commit de tudo que já existe."""
    git(path, "init", "-b", "main")
    git(path, "config", "user.name", "Teste")
    git(path, "config", "user.email", "teste@example.invalid")
    git(path, "add", "-A")
    git(path, "commit", "-m", "Projeto gerado")
    enable_hooks(path)


PROFILE_ANSWERS = {
    "audiencia": "eu", "interface": False, "dados_pessoais": False, "alto_risco": False,
    "multi_cliente": False, "dinheiro": False, "ia": "nao", "disponibilidade": "nada",
    "dados_insubstituiveis": False, "distribuido": False, "horizonte": "semanas", "regulado": False,
}


def write_profile(project, estagio="rascunho", dados_reais=False, excecoes=None, **atributos):
    """Grava docs/profile.toml com um perfil válido; `atributos` trocam as respostas de tudo não."""
    perfil = _profile.new_profile({**PROFILE_ANSWERS, **atributos}, "github", date(2026, 12, 6))
    perfil["estagio"] = estagio
    perfil["dados_reais"] = dados_reais
    if excecoes:
        perfil["excecoes"] = excecoes
    save_profile(project, _profile.render(perfil))


def save_profile(project, text):
    """Grava o texto em docs/profile.toml, como o agente faria com a saída de `render`."""
    path = Path(project) / _profile.PROFILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def profile_cli(project, *args, cwd=None):
    """Roda scripts/checks/profile."""
    return run(project, "profile", *args, cwd=cwd)


KIT_UPDATE = PLUGIN / "scripts" / "kit-update"
ANSWERS = ROOT / "tests" / "fixtures" / "scaffold" / "answers.json"
OLD_FIXTURES = ROOT / "tests" / "fixtures" / "update" / "0.2.6"
# Os arquivos de scripts/checks/ que a 0.2.6 publicou, copiados do commit 4bf93a4 sem alteração (o CI faz
# checkout raso: nenhum teste lê o histórico do git). Os executáveis da lista voltam com o bit de execução.
OLD_CHECKS = OLD_FIXTURES / "checks"
OLD_EXECUTABLES = {"approve", "archive", "freeze", "guard", "pretool", "profile", "stop", "verify"}
UPDATE_BRANCH = "kit/atualizacao"


def kit_update(project, *args, env=None):
    """Roda `kit-update <args> --dest <project>`; `env` é somado ao ambiente herdado."""
    child_env = {k: v for k, v in os.environ.items() if k != "GITHUB_HEAD_REF"}
    child_env.update(env or {})
    return subprocess.run(
        [str(KIT_UPDATE), *args, "--dest", str(project)],
        env=child_env, capture_output=True, text=True,
    )


def make_old_project(tmp, branch=UPDATE_BRANCH, alter_verify=True):
    """Um projeto como a 0.2.6 o deixaria: gerado e depois recuado, num repositório com um commit.

    Gera com o `scaffold` de hoje; apaga o carimbo, os hooks de git, o `scripts/status`, o fluxo de
    segredos e os arquivos de `scripts/checks/`; põe no lugar os `scripts/checks/` reais da 0.2.6 e troca
    `.claude/settings.json`, `AGENTS.md` e `.gitignore` pelos que a 0.2.6 gerou (tudo em
    `tests/fixtures/update/0.2.6/`). Com `alter_verify`, acrescenta uma linha a `scripts/checks/verify`,
    como quem alterou o arquivo à mão. Depois do commit, vai para a `branch` (a cópia da atualização,
    onde o `apply` roda); `branch=None` deixa na `main`.
    """
    project = Path(tmp).resolve() / "antigo"
    resultado = scaffold(project, ANSWERS)
    if resultado.returncode != 0:
        raise AssertionError(f"scaffold falhou: {resultado.stderr}")
    (project / "scripts/checks/KIT.toml").unlink()
    for caminho in (project / "scripts/checks").iterdir():
        caminho.unlink()
    for caminho in OLD_CHECKS.iterdir():
        destino = project / "scripts/checks" / caminho.name
        shutil.copyfile(caminho, destino)
        destino.chmod(0o755 if caminho.name in OLD_EXECUTABLES else 0o644)
    shutil.rmtree(project / ".githooks")
    (project / "scripts/status").unlink()
    (project / ".github/workflows/secrets.yml").unlink()
    for nome, destino in (("settings.json", ".claude/settings.json"), ("AGENTS.md", "AGENTS.md"),
                          ("gitignore", ".gitignore")):
        shutil.copyfile(OLD_FIXTURES / nome, project / destino)
    if alter_verify:
        with (project / "scripts/checks/verify").open("a", encoding="utf-8") as f:
            f.write("# alterado à mão neste projeto\n")
    git(project, "init", "-b", "main")
    git(project, "config", "user.name", "Teste")
    git(project, "config", "user.email", "teste@example.invalid")
    git(project, "add", "-A")
    git(project, "commit", "-m", "Projeto antigo")
    if branch:
        git(project, "switch", "-c", branch)
    return project


def section(output, title):
    """As linhas do bloco cujo título contém `title`, até a próxima linha em branco."""
    for bloco in output.split("\n\n"):
        if title in bloco.strip().split("\n")[0]:
            return bloco
    return ""
