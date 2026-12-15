# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Base compartilhada dos scripts de verificação do kit.

Módulo importado pelos outros scripts de `scripts/checks/`; não é executável.
Só biblioteca padrão.
"""
import hashlib
import os
import re
import signal
import subprocess
import tomllib
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

_CHANGE_BRANCH = re.compile(r"^change/(\d{4}-[a-z0-9][a-z0-9-]*)$")
_ARCHIVE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}-(.+)$")


# Variáveis que o git define ao rodar um hook e que apontam para o repositório de quem
# chamou (`git rev-parse --local-env-vars`). Herdadas, desviariam o git do kit. Ficam de fora
# as de configuração (GIT_CONFIG_PARAMETERS, GIT_CONFIG_COUNT, GIT_CONFIG_KEY_n, GIT_CONFIG_VALUE_n):
# a área protegida do aplicativo entrega por elas o proxy de rede e o safe.directory.
GIT_LOCAL_VARS = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_OBJECT_DIRECTORY", "GIT_DIR",
    "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE", "GIT_GRAFT_FILE", "GIT_INDEX_FILE",
    "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE", "GIT_PREFIX", "GIT_SHALLOW_FILE",
    "GIT_COMMON_DIR",
)


# Arquivos de regras e verificações, cada um com o papel que a frase mostra à pessoa.
# Vale o primeiro padrão que casar: o mais específico vem antes.
SENSITIVE = (
    ("AGENTS.md", "as instruções que o agente segue neste projeto"),
    ("CLAUDE.md", "o arquivo que carrega as instruções do projeto"),
    (".claude/**", "a configuração das proteções do projeto no aplicativo"),
    (".githooks/**", "as verificações que rodam a cada alteração registrada no projeto"),
    ("scripts/checks/**", "as proteções e os comandos de aprovação do projeto"),
    ("scripts/check", "o comando das verificações rápidas"),
    ("scripts/test", "o comando que roda os testes"),
    ("scripts/accept", "o comando que roda os testes de aceite"),
    ("scripts/build", "o comando que constrói o projeto"),
    ("scripts/**", "um comando do projeto"),
    (".github/**", "a verificação automática que roda no GitHub"),
    ("docs/product.md", "a descrição do produto"),
    ("docs/profile.toml", "o perfil do projeto"),
    ("components.toml", "o registro dos componentes do projeto"),
    (".gitleaks.toml", "a configuração da varredura de segredos"),
    (".gitleaksignore", "a lista do que a varredura de segredos deixa passar"),
)


def matches(pattern: str, parts: tuple[str, ...]) -> bool:
    """Diz se o padrão (`a/b` exato ou `a/**` para tudo abaixo) casa com o caminho em `parts`."""
    names = tuple(pattern.casefold().removesuffix("/**").split("/"))
    if pattern.endswith("/**"):
        return len(parts) > len(names) and parts[:len(names)] == names
    return parts == names


def git_env(keep_index=False):
    """Ambiente atual sem as variáveis que prendem o git a outro repositório.

    Com `keep_index`, mantém `GIT_INDEX_FILE`, para o git ver o índice de um commit em curso.
    """
    return {
        k: v for k, v in os.environ.items()
        if k not in GIT_LOCAL_VARS or (keep_index and k == "GIT_INDEX_FILE")
    }


def network_env():
    """`git_env()` para o git que fala com o remoto: nunca pede senha nem abre janela."""
    return {
        **git_env(), "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "",
        "SSH_ASKPASS_REQUIRE": "never", "GCM_INTERACTIVE": "never",
    }


def git_output(folder, *args):
    """Roda git em `folder`; devolve a saída sem quebra de linha, ou None se falhar."""
    result = subprocess.run(
        ["git", "-C", str(folder), *args], capture_output=True, text=True, env=git_env(), stdin=subprocess.DEVNULL,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip()


TERM_WAIT = 2  # segundos entre pedir que a busca pare e matá-la


def detached_git(root, *args):
    """Inicia git em `root`, mudo e em grupo de processos próprio, com o ambiente de rede."""
    return subprocess.Popen(
        ["git", "-C", str(root), *args],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        env=network_env(), start_new_session=True,
    )


def fetch_main(root, seconds, extra=()):
    """`git fetch origin refs/heads/main` em `root`, mudo e com limite de tempo; True se deu certo.

    `extra` são argumentos a mais para o `git fetch`: opções vão antes de `origin`, e o que vem
    depois do `refs/heads/main` (refspecs) o acompanha. O `start` chama sem `extra`.

    Passado o limite, pede ao git que pare (para ele desfazer o que deixou pela metade) e, se
    ele não para, mata o grupo de processos dele. Nunca pede senha nem abre janela.
    """
    options = [arg for arg in extra if arg.startswith("-")]
    refspecs = [arg for arg in extra if not arg.startswith("-")]
    process = detached_git(root, "fetch", "--quiet", *options, "origin", "refs/heads/main", *refspecs)
    try:
        return process.wait(timeout=seconds) == 0
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=TERM_WAIT)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        return False


def gitleaks_path():
    """O executável do gitleaks: o de `NOCODE_SDD_GITLEAKS` (vazia desliga) ou o que está no PATH."""
    if "NOCODE_SDD_GITLEAKS" in os.environ:
        return os.environ["NOCODE_SDD_GITLEAKS"] or None
    import shutil  # aqui e não no topo: o módulo traz o zlib, e `_packages` importa `_lib` sem ele
    return shutil.which("gitleaks")


def project_files(root):
    """Caminhos (relativos à raiz) rastreados e os não rastreados que o .gitignore não exclui."""
    # Sem `strip` (um nome pode começar ou terminar por espaço) e sem exigir UTF-8 (nome em outra codificação).
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True, env=git_env(), stdin=subprocess.DEVNULL,
    )
    if result.returncode != 0:
        raise OSError("o git não respondeu à lista de arquivos")
    listing = result.stdout.decode("utf-8", errors="surrogateescape")
    return sorted(set(listing.split("\0")) - {""})


def hooks_state(root):
    """Estado dos hooks de git da cópia em `root`.

    Só a configuração local do repositório conta: um `core.hooksPath` global da máquina não
    é lido, porque é a configuração local que o `setup` e o `start` gravam.

    `"sem-hooks"`: a cópia não tem `.githooks/pre-commit`, ou o git falhou por outro motivo que
    não "sem valor". `"ligados"`: `core.hooksPath`, resolvido a partir da raiz da cópia, é a
    pasta `.githooks` dela. `"desligados"`: sem valor local. `"outro:<valor>"`: aponta para
    outro lugar.
    """
    root = Path(root)
    if not (root / ".githooks" / "pre-commit").is_file():
        return "sem-hooks"
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "config", "--local", "--get", "--type=path", "core.hooksPath"],
            capture_output=True, text=True, env=git_env(), stdin=subprocess.DEVNULL,
        )
    except OSError:
        return "sem-hooks"
    if result.returncode == 1:  # o git diz que não há a chave
        return "desligados"
    value = result.stdout.strip()
    if result.returncode != 0:
        return "sem-hooks"
    if not value:
        return "desligados"
    try:
        ours = (root / value).resolve() == (root / ".githooks").resolve()
    except (OSError, RuntimeError):
        ours = False
    return "ligados" if ours else f"outro:{value}"


def main_folder(folder):
    """Pasta principal do repositório de `folder`: a primeira de `git worktree list`."""
    listing = git_output(folder, "worktree", "list", "--porcelain") or ""
    for line in listing.splitlines():
        if line.startswith("worktree "):
            return Path(line.removeprefix("worktree "))
    return None


def worktree_roots(folder):
    """Pastas de todas as cópias do repositório de `folder` (a principal primeiro), resolvidas."""
    listing = git_output(folder, "worktree", "list", "--porcelain") or ""
    return [Path(line.removeprefix("worktree ")).resolve()
            for line in listing.splitlines() if line.startswith("worktree ")]


def copy_root(path):
    """Raiz da cópia do repositório que contém `path`, ou None fora de um repositório.

    `path` pode ainda não existir: sobe até a primeira pasta existente.
    """
    folder = Path(path).resolve()
    while not folder.is_dir():
        if folder.parent == folder:
            return None
        folder = folder.parent
    top = git_output(folder, "rev-parse", "--show-toplevel")
    return Path(top).resolve() if top else None


def current_branch(root):
    """Branch atual; com HEAD destacado, GITHUB_HEAD_REF (CI) se definido; senão None."""
    ref = git_output(root, "symbolic-ref", "-q", "HEAD")
    if ref and ref.startswith("refs/heads/"):
        return ref.removeprefix("refs/heads/")
    return os.environ.get("GITHUB_HEAD_REF") or None


def active_change(root):
    """Id da mudança ativa ("0002-nome" para a branch change/0002-nome), ou None."""
    match = _CHANGE_BRANCH.match(current_branch(root) or "")
    return match.group(1) if match else None


def change_dir(root, change_id):
    """Pasta da mudança: changes/<id> ou changes/archive/<data>-<id>; None se não existe."""
    open_dir = Path(root) / "changes" / change_id
    if open_dir.is_dir():
        return open_dir
    for folder in _archived(root):
        match = _ARCHIVE_PREFIX.match(folder.name)
        if match and match.group(1) == change_id:
            return folder
    return None


def change_id_of(folder):
    """Id da mudança a partir da pasta: changes/<id> ou changes/archive/<data>-<id>."""
    folder = Path(folder)
    match = _ARCHIVE_PREFIX.match(folder.name) if folder.parent.name == "archive" else None
    return match.group(1) if match else folder.name


def _subdirs(folder):
    if not folder.is_dir():
        return []
    return sorted(f for f in folder.iterdir() if f.is_dir())


def _archived(root):
    return _subdirs(Path(root) / "changes" / "archive")


def all_change_dirs(root):
    """Mudanças abertas e depois arquivadas, cada grupo em ordem de nome."""
    opened = [f for f in _subdirs(Path(root) / "changes") if f.name != "archive"]
    return opened + _archived(root)


def sha256_of(path):
    """SHA-256 hexadecimal do conteúdo do arquivo."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# --- Registros de aprovação (changes/<id>/approvals.toml) ---

STAGES = ("gate1", "congelamento", "gate2")
APPROVALS = "approvals.toml"
REPORT = "reports/acceptance.xml"
_KINDS = STAGES + ("reabertura",)
_JUNIT_CRITERION = re.compile(r"(?i)ac[-_](\d{4})[-_](\d{2})")


class ApprovalsError(Exception):
    """O registro de aprovações não pôde ser lido ou não tem o formato esperado."""


def _check_record(record):
    if not isinstance(record, dict):
        raise ApprovalsError("há um registro que não é uma tabela")
    kind = record.get("tipo")
    if kind not in _KINDS:
        raise ApprovalsError(f"registro com tipo desconhecido: {kind!r}")
    if not isinstance(record.get("em"), datetime):
        raise ApprovalsError(f"registro {kind} sem data e hora (em)")
    files = record.get("arquivos")
    if not isinstance(files, dict) or not all(isinstance(v, str) for v in files.values()):
        raise ApprovalsError(f"registro {kind} sem a tabela arquivos (caminho = hash)")
    if kind == "reabertura" and record.get("anula") not in STAGES:
        raise ApprovalsError("registro de reabertura sem estágio válido em anula")
    if kind == "reabertura" and not isinstance(record.get("motivo"), str):
        raise ApprovalsError("registro de reabertura sem motivo")
    criteria = record.get("criterios", [])
    if not isinstance(criteria, list) or not all(isinstance(c, str) for c in criteria):
        raise ApprovalsError(f"registro {kind} com criterios inválido")
    if kind == "congelamento" and not criteria:
        raise ApprovalsError("registro de congelamento sem a lista de criterios")


def parse_records(text):
    """Registros de um texto de approvals.toml, em ordem.

    Levanta ApprovalsError se o texto não é TOML ou não tem o formato esperado.
    """
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ApprovalsError(f"não foi possível ler {APPROVALS}: {error}") from error
    records = data.get("registro", [])
    if set(data) - {"registro"} or not isinstance(records, list):
        raise ApprovalsError(f"{APPROVALS} não tem o formato esperado")
    for record in records:
        _check_record(record)
    return records


def load_records(change_dir):
    """Registros de approvals.toml, em ordem; lista vazia se o arquivo não existe.

    Levanta ApprovalsError se o arquivo não abre, não é TOML ou não tem o formato esperado.
    """
    path = Path(change_dir) / APPROVALS
    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ApprovalsError(f"não foi possível ler {APPROVALS}: {error}") from error
    return parse_records(text)


def valid_record(records, kind):
    """O último registro do tipo que nenhuma reabertura posterior anula, ou None.

    Reabrir um estágio anula os registros desse estágio e dos seguintes
    gravados antes da reabertura.
    """
    rank = STAGES.index(kind)
    for i in range(len(records) - 1, -1, -1):
        if records[i]["tipo"] != kind:
            continue
        annulled = any(
            later["tipo"] == "reabertura" and STAGES.index(later["anula"]) <= rank
            for later in records[i + 1:]
        )
        if not annulled:
            return records[i]
    return None


def _toml_str(text):
    """Texto como string básica de TOML, com escape."""
    escapes = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}
    out = []
    for ch in text:
        if ch in escapes:
            out.append(escapes[ch])
        elif ord(ch) < 0x20 or ord(ch) == 0x7F:
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def append_record(change_dir, kind, files, **extra):
    """Acrescenta um registro ao fim de approvals.toml, sem tocar no que já existe.

    `files` mapeia caminho (relativo à raiz da cópia, com barras) para sha256.
    `extra`: criterios (congelamento) ou anula e motivo (reabertura).
    Levanta ApprovalsError, sem gravar, se o arquivo atual não é legível.
    """
    path = Path(change_dir) / APPROVALS
    load_records(change_dir)
    now = datetime.now().astimezone().replace(microsecond=0)
    lines = ["[[registro]]", f"tipo = {_toml_str(kind)}", f"em = {now.isoformat()}"]
    for key, value in extra.items():
        if isinstance(value, str):
            lines.append(f"{key} = {_toml_str(value)}")
        else:
            lines.append(f"{key} = [{', '.join(_toml_str(v) for v in value)}]")
    lines.append("[registro.arquivos]")
    # Caminho ao lado de hash parece chave ao gitleaks quando o nome traz "api", "auth", "token" ou
    # "secret": a marca, comentário para o TOML, evita o falso alarme no commit e no CI.
    lines += [f"{_toml_str(name)} = {_toml_str(digest)}  # gitleaks:allow" for name, digest in files.items()]
    block = "\n".join(lines) + "\n"
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    if existing:
        block = ("" if existing.endswith("\n") else "\n") + "\n" + block
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(block)


def recorded_path(root, change_dir, recorded):
    """Caminho atual de um caminho gravado num registro.

    `changes/<id>/...` vale para a pasta atual da mudança (aberta ou arquivada);
    qualquer outro caminho é relativo à raiz da cópia.
    """
    change_dir = Path(change_dir)
    prefix = f"changes/{change_id_of(change_dir)}/"
    if recorded.startswith(prefix):
        return change_dir / recorded[len(prefix):]
    return Path(root) / recorded


def changed_files(root, change_dir, record):
    """Caminhos gravados no registro cujo arquivo falta ou mudou de hash."""
    changed = []
    for recorded, digest in record["arquivos"].items():
        path = recorded_path(root, change_dir, recorded)
        if not path.is_file() or sha256_of(path) != digest:
            changed.append(recorded)
    return changed


def criteria_ids(acceptance_md, number):
    """Identificadores AC-<number>-NN de acceptance.md, em ordem e sem repetição."""
    text = Path(acceptance_md).read_text(encoding="utf-8", errors="replace")
    found = re.findall(rf"\bAC-{re.escape(number)}-\d{{2}}\b", text)
    return list(dict.fromkeys(found))


def junit_results(report):
    """Para cada critério (AC-0001-01), os estados dos testes que o citam no relatório JUnit.

    Estado: failed (filho failure ou error), skipped ou passed.
    Levanta xml.etree.ElementTree.ParseError ou OSError se o relatório não abre.
    """
    results = {}
    for case in ET.parse(report).getroot().iter("testcase"):
        tags = {child.tag for child in case}
        if tags & {"failure", "error"}:
            state = "failed"
        elif "skipped" in tags:
            state = "skipped"
        else:
            state = "passed"
        text = f"{case.get('classname', '')} {case.get('name', '')}"
        for number, seq in _JUNIT_CRITERION.findall(text):
            results.setdefault(f"AC-{number}-{seq}", []).append(state)
    return results


def frozen_test_files(root, exclude=None):
    """Caminhos de tests/acceptance/ citados em congelamento válido de qualquer mudança.

    Considera mudanças abertas e arquivadas; `exclude` é o id de uma mudança a ignorar.
    Levanta ApprovalsError se o registro de alguma mudança não é legível.
    """
    frozen = set()
    for folder in all_change_dirs(root):
        if change_id_of(folder) == exclude:
            continue
        record = valid_record(load_records(folder), "congelamento")
        if record:
            frozen |= {name for name in record["arquivos"] if name.startswith("tests/acceptance/")}
    return frozen


_FIRST_TASK = re.compile(r"^#{2,4}\s+(Task|Tarefa)\s+1\b")


def first_task_is_freeze(tasks_md):
    """A primeira tarefa do plano (Task 1 ou Tarefa 1) menciona "congelamento"."""
    for line in Path(tasks_md).read_text(encoding="utf-8", errors="replace").splitlines():
        if _FIRST_TASK.match(line):
            return "congelamento" in line.lower()
    return False


# --- Registro das instruções carregadas por sessão (K-01) ---

SESSIONS = Path("nocode-sdd") / "sessions"
_SESSION_ID = re.compile(r"[A-Za-z0-9_-]+")
PROTOCOL = "scripts/checks/protocol.md"


def session_log(root, session_id):
    """Arquivo de registro da sessão, na pasta comum do git (fora dos arquivos versionados).

    None se o id tem algo além de letras, números, `-` e `_`, ou se o git não responde.
    """
    if not isinstance(session_id, str) or not _SESSION_ID.fullmatch(session_id):
        return None
    common = git_output(root, "rev-parse", "--git-common-dir")
    if not common:
        return None
    return (Path(root) / common).resolve() / SESSIONS / session_id


def instructions_loaded(root, session_id):
    """Se a sessão carregou o protocolo do projeto: None sem registro, True ou False.

    Vale o `scripts/checks/protocol.md` de qualquer cópia do repositório; num projeto que ainda
    não tem esse arquivo, o `AGENTS.md` da raiz de uma cópia.
    """
    log = session_log(root, session_id)
    if log is None or not log.is_file():
        return None
    try:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    name = PROTOCOL if (Path(root) / PROTOCOL).is_file() else "AGENTS.md"
    wanted = {copy / name for copy in worktree_roots(root) + [_resolved(root)]}
    identities = {identity for identity in map(_identity, wanted) if identity}
    return any(_is_wanted(line, wanted, identities) for line in lines if line)


def _identity(path):
    """(dispositivo, inode) do arquivo, ou None se ele não pode ser examinado."""
    try:
        info = os.stat(path)
    except (OSError, ValueError):
        return None
    return info.st_dev, info.st_ino


def _is_wanted(line, wanted, identities):
    """Compara pelo arquivo (o macOS não normaliza maiúsculas no caminho); sem `stat`, pelo caminho resolvido."""
    identity = _identity(line)
    if identity:
        return identity in identities
    return _resolved(line) in wanted


def _resolved(path):
    try:
        return Path(path).resolve()
    except (OSError, RuntimeError):
        return Path(path)
