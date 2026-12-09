# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""R-07: o agente só instala pacote novo com a confirmação da pessoa.

Módulo importado pelo `pretool`; não é executável. Só biblioteca padrão. Reconhece os comandos
de instalação de uma linha de terminal, separa o que o projeto já tem do que é novo e, em npm e
PyPI, consulta o registro oficial: nome que não existe é negado; os demais pedem a confirmação,
com a idade do pacote na frase. A consulta tem limite de 5 segundos e nunca derruba o guard.

Limites conhecidos: só vê o comando escrito na linha (não um script, `make` nem `npm run`);
a instalação sem nome compara o manifesto da raiz da cópia, não o de uma subpasta; pacote
antigo e malicioso passa.
"""
import json
import os
import re
import shlex
import sys
import time
from datetime import date, datetime
from pathlib import Path
from typing import NamedTuple

sys.dont_write_bytecode = True
import _lib as lib  # noqa: E402

YOUNG_DAYS = 90
TIMEOUT = 5  # segundos, para a consulta inteira
MAX_RESPONSE = 32 * 1024 * 1024  # bytes
NPM_REGISTRY = "https://registry.npmjs.org"
PYPI_REGISTRY = "https://pypi.org/pypi"
REGISTRY_NAMES = {"npm": "npm", "pypi": "PyPI"}

# Onde o projeto declara (manifesto) e trava (travamento) as dependências, por ecossistema.
MANIFESTS = {
    "npm": ("package.json",),
    "pypi": ("pyproject.toml",),  # mais os `requirements*.txt` da raiz
    "outro": ("Cargo.toml", "go.mod", "Gemfile", "composer.json"),
}
LOCKS = {
    "npm": ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock"),
    "pypi": ("uv.lock", "poetry.lock"),
    "outro": ("Cargo.lock", "go.sum", "Gemfile.lock", "composer.lock"),
}

_MONTHS = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
           "setembro", "outubro", "novembro", "dezembro")

# ---------------------------------------------------------------------------------------------
# Reconhecimento dos comandos

# Opções que pedem um valor, por programa: a mesma letra muda de sentido de um para outro
# (`-w` é `--workspace <pasta>` no npm e `--workspace-root`, sem valor, no pnpm).
_NODE_COMMON = {"--prefix", "--registry", "--cwd", "--tag", "--cache", "--userconfig",
                "--loglevel", "--otp", "--omit", "--include", "--save-prefix",
                "--install-strategy", "--before", "--scope", "--location", "--lockfile-version"}
_VALUES = {
    "npm": _NODE_COMMON | {"--workspace", "-w", "-C"},
    "pnpm": _NODE_COMMON | {"--filter", "-F", "--dir", "-C", "--store-dir", "--workspace-dir"},
    "yarn": _NODE_COMMON,
    "bun": _NODE_COMMON | {"--config", "-c"},
    "npx": _NODE_COMMON | {"--workspace", "-w", "-c", "--call"},
}
_VALUES["pnpx"] = _VALUES["bunx"] = _VALUES["npx"]
_PIP_VALUE = {"-r", "--requirement", "-c", "--constraint", "-i", "--index-url",
              "--extra-index-url", "-f", "--find-links", "-t", "--target", "--prefix", "--root",
              "--python-version", "--platform", "--implementation", "--abi", "--proxy",
              "--cache-dir", "-e", "--editable", "--only-binary", "--no-binary",
              "--upgrade-package", "--config-settings", "-C", "--src", "--log", "--retries",
              "--timeout", "--trusted-host"}
_UV_VALUE = _PIP_VALUE | {"--python", "-p", "-P", "--index", "--default-index", "--group",
                          "--optional", "--extra", "--resolution", "--directory", "--project",
                          "--exclude-newer", "--index-strategy", "--keyring-provider",
                          "--link-mode", "--config-file", "--with-requirements"}
_VALUES["pip"] = _PIP_VALUE
_VALUES["python"] = _PIP_VALUE
_VALUES["uv"] = _VALUES["uvx"] = _UV_VALUE
_VALUES["pipx"] = {"--python", "-p", "-i", "--index-url", "--pip-args", "--suffix"}
_VALUES["poetry"] = {"-G", "--group", "--source", "-E", "--extras", "--python", "-C",
                     "--directory", "-P", "--project"}
_OTHER_VALUE = {"--path", "--git", "--branch", "--tag", "--rev", "--version", "-v", "--root",
                "--features", "-F", "--registry", "--target", "--bin", "--example",
                "--profile", "--manifest-path", "-p", "--package", "--rename", "-s", "--source",
                "-i", "--install-dir", "-n", "--bindir", "--platform", "-P", "--trust-policy",
                "-g", "--group", "--require", "--github", "-d", "--working-dir", "--appdir"}
_WRAPPERS = {"sudo", "doas", "env", "command", "time", "nohup", "exec", "nice", "builtin"}
_SHELLS = {"sh", "bash", "zsh", "dash"}
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_ARCHIVE = re.compile(r"\.(tgz|tar|gz|zip|whl)$", re.I)
_NPM_NAME = re.compile(r"^(?:@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*$", re.I)
_PY_NAME = re.compile(r"^([A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)(.*)$", re.S)
_PROGRAMS = {"npm", "pnpm", "yarn", "bun", "npx", "pnpx", "bunx", "pip", "python", "uv", "uvx",
             "pipx", "poetry", "cargo", "go", "gem", "bundle", "composer", "brew"}


def _words(command: str) -> list[str]:
    """Palavras da linha, com os operadores do shell (`;`, `&&`, `|`, `>`...) como palavras à parte."""
    text = command.replace("\r", " ").replace("\n", " ; ")
    lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:  # aspas abertas: o shell recusa a linha inteira
        return []


def _segments(command: str) -> list[list[str]]:
    """Comandos simples da linha. Redirecionamentos saem, junto com o arquivo que nomeiam."""
    segments: list[list[str]] = []
    current: list[str] = []
    skip = False
    for word in [*_words(command), ";"]:
        chars = set(word)
        if chars <= set("<>&;|()") and chars & set("<>"):
            if current and current[-1].isdigit():  # o `2` de `2>&1`
                current.pop()
            skip = True
        elif chars <= set(";&|()"):
            segments.append(current)
            current, skip = [], False
        elif skip:
            skip = False
        else:
            current.append(word)
    return [segment for segment in segments if segment]


def _program(word: str) -> str:
    name = word.lstrip("`$").rsplit("/", 1)[-1]
    if re.fullmatch(r"pip\d*(?:\.\d+)*", name):
        return "pip"
    if re.fullmatch(r"python[\d.]*", name):
        return "python"
    return name


def _find_program(words: list[str]) -> int | None:
    """Posição do programa, depois de variáveis (`CI=1`), `sudo`, `env` e do que eles recebem."""
    i = 0
    while i < len(words) and _ASSIGNMENT.match(words[i]):
        i += 1
    if i < len(words) and _program(words[i]) in _WRAPPERS:
        i += 1
        while i < len(words) and _program(words[i]) not in _PROGRAMS | _SHELLS and (
                words[i].startswith("-") or _ASSIGNMENT.match(words[i])
                or words[i - 1].startswith("-")):
            i += 1
    return i if i < len(words) else None


def _split_args(args, value_options, replace=(), add=()):
    """Separa os argumentos em (nomes soltos, pacotes de `replace`, pacotes de `add`, opções).

    `replace` são opções cujo valor é o pacote e dispensa o primeiro nome solto (`npx -p`);
    `add` são opções cujo valor soma pacotes (`uvx --with`). Opções com valor (`--index-url x`)
    levam o valor junto.
    """
    positionals, replaced, added, options = [], [], [], []
    i = 0
    while i < len(args):
        token = args[i]
        if token == "--":
            positionals.extend(args[i + 1:])
            break
        if token.startswith("-") and len(token) > 1:
            options.append(token)
            option, equals, value = token.partition("=")
            if option in replace or option in add:
                if not equals and i + 1 < len(args):
                    value, i = args[i + 1], i + 1
                (replaced if option in replace else added).extend(
                    part for part in value.split(",") if part)
            elif option in value_options and not equals:
                i += 1
        else:
            positionals.append(token)
        i += 1
    return positionals, replaced, added, options


def _npm_name(token: str) -> str | None:
    at = token.rfind("@")
    name = token[:at] if at > 0 else token
    if not _NPM_NAME.match(name) or _ARCHIVE.search(name):
        return None
    return name


def _pypi_name(token: str) -> str | None:
    found = _PY_NAME.match(token.strip())
    if not found or "://" in token:
        return None
    name, rest = found.groups()
    if (rest and rest[0] not in "[<>=!~;@ (,") or (not rest and _ARCHIVE.search(name)):
        return None
    return re.sub(r"[-_.]+", "-", name).lower()


def _other_name(token: str) -> str | None:
    if token[:1] in "-./~" or "://" in token or _ARCHIVE.search(token):
        return None
    return re.split(r"(?<=.)[@:=]", token, maxsplit=1)[0] or None


_NAME_PARSERS = {"npm": _npm_name, "pypi": _pypi_name, "outro": _other_name}


class _Item(NamedTuple):
    ecosystem: str
    name: str  # o nome do pacote, ou o alvo de fora do registro
    remote: bool = False


_URL = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://\S+")
_HOSTED = re.compile(r"^(?:github|gitlab|bitbucket|gist):", re.I)
_SHORTHAND = re.compile(r"^[A-Za-z0-9_][\w.-]*/[\w.-]+(?:#\S*)?$")


def _remote_target(ecosystem: str, token: str) -> str | None:
    """O alvo, se ele vem de fora do registro (endereço, `github:`, `usuario/repo` no npm)."""
    found = _URL.search(token)
    if found:
        return None if found.group().lower().startswith("file:") else found.group()
    if _HOSTED.match(token) or (ecosystem == "npm" and _SHORTHAND.match(token)
                                and not _ARCHIVE.search(token.split("#")[0])):
        return token
    return None


def _names(ecosystem: str, tokens) -> list[_Item]:
    parse = _NAME_PARSERS[ecosystem]
    items = []
    for token in tokens:
        target = _remote_target(ecosystem, token)
        if target:
            items.append(_Item(ecosystem, target, True))
        elif name := parse(token):
            items.append(_Item(ecosystem, name))
    return items


def _is_local_path(token: str) -> bool:
    return token in (".", "..") or (token.startswith(("./", "../", "/", "~"))
                                    and not _ARCHIVE.search(token))


def _node_command(program: str, args: list[str]):
    """npm, pnpm, yarn, bun, npx, pnpx, bunx -> (itens, instalação sem nome?)."""
    # `-p`/`--package` nomeia o pacote a rodar só nos que rodam pacotes (`npx -p x cmd`).
    runner = ("--package", "-p") if program in ("npx", "pnpx", "bunx") else ()
    positionals, explicit, _, _ = _split_args(args, _VALUES[program], replace=runner)
    sub, rest = (positionals[0], positionals[1:]) if positionals else (None, [])
    if program in ("npx", "pnpx", "bunx"):
        return _names("npm", explicit or positionals[:1]), False
    if program == "npm":
        if sub == "ci":
            return [], True
        if sub in ("install", "i", "add"):
            return _names("npm", rest), not rest
    elif program == "pnpm":
        if sub == "dlx":
            return _names("npm", rest[:1]), False
        if sub in ("add", "install", "i"):
            return _names("npm", rest), sub != "add" and not rest
    elif program == "yarn":
        if sub == "dlx":
            return _names("npm", rest[:1]), False
        if sub == "add":
            return _names("npm", rest), False
        if sub in (None, "install"):
            return [], True
    elif program == "bun":
        if sub in ("add", "install", "i"):
            return _names("npm", rest), sub != "add" and not rest
    return [], False


def _pip_install(args: list[str], values=_PIP_VALUE):
    positionals, _, editables, options = _split_args(args, values, add=("-e", "--editable"))
    requirement = any(o in ("-r", "--requirement") or o.startswith("--requirement=")
                      or (o.startswith("-r") and not o.startswith("--")) for o in options)
    editable = any(o in ("-e", "--editable") or o.startswith("--editable=") for o in options)
    local = any(_is_local_path(token) for token in positionals)
    # `-e git+https://...` instala de fora do registro; `-e .` e `-e pasta` são locais.
    remote = [item for item in _names("pypi", editables) if item.remote]
    return _names("pypi", positionals) + remote, requirement or editable or local


def _python_command(program: str, args: list[str]):
    """pip, python -m pip, uv, uvx, pipx, poetry -> (nomes, instalação sem nome?)."""
    if program == "python":
        if args[:2] == ["-m", "pip"] and args[2:3] == ["install"]:
            return _pip_install(args[3:])
        return [], False
    if program == "pip":
        return _pip_install(args[1:]) if args[:1] == ["install"] else ([], False)
    positionals, explicit, with_values, _ = _split_args(
        args, _VALUES[program], replace=("--from", "--spec"), add=("--with",))
    sub, rest = (positionals[0], positionals[1:]) if positionals else (None, [])
    if program == "uvx":
        return _names("pypi", (explicit or positionals[:1]) + with_values), False
    if program == "uv":
        if sub == "add":
            return _names("pypi", rest), False
        if sub == "pip" and rest[:1] == ["install"]:
            return _pip_install(args[args.index("install") + 1:], _UV_VALUE)
        if sub in ("sync", "lock"):
            return [], True
        if sub == "tool" and rest[:1] in (["install"], ["run"]):
            return _names("pypi", (explicit or rest[1:2]) + with_values), False
    elif program == "pipx":
        if sub in ("install", "run"):
            return _names("pypi", explicit or rest[:1]), False
    elif program == "poetry":
        if sub == "add":
            return _names("pypi", rest), False
        if sub in ("install", "lock"):
            return [], True
    return [], False


_OTHER_COMMANDS = {"cargo": ("add", "install"), "go": ("get", "install"), "gem": ("install",),
                   "bundle": ("add",), "composer": ("require",), "brew": ("install",)}


def _other_command(program: str, args: list[str]):
    positionals, _, _, _ = _split_args(args, _OTHER_VALUE)
    if positionals and positionals[0] in _OTHER_COMMANDS[program]:
        return _names("outro", positionals[1:]), False
    return [], False


def _commands(command: str):
    """(itens, ecossistema da instalação sem nome ou None) de cada comando simples."""
    for words in _segments(command):
        start = _find_program(words)
        if start is None:
            continue
        program, args = _program(words[start]), words[start + 1:]
        if program in _SHELLS:
            for i, arg in enumerate(args[:-1]):
                if re.fullmatch(r"-[a-z]*c", arg):
                    yield from _commands(args[i + 1])
                    break
        elif program in ("npm", "pnpm", "yarn", "bun", "npx", "pnpx", "bunx"):
            names, bare = _node_command(program, args)
            yield names, "npm" if bare else None
        elif program in ("pip", "python", "uv", "uvx", "pipx", "poetry"):
            names, bare = _python_command(program, args)
            yield names, "pypi" if bare else None
        elif program in _OTHER_COMMANDS:
            yield _other_command(program, args)[0], None


def installs(command: str) -> list[tuple[str, str]]:
    """Ecossistema e nome de cada pacote que a linha nomeia, sem versão, extras nem opções."""
    return [(item.ecosystem, item.name) for items, _ in _commands(command) for item in items
            if not item.remote]


def remote_sources(command: str) -> list[tuple[str, str]]:
    """Ecossistema e alvo de cada instalação que vem de fora do registro oficial: endereço
    (`https://`, `git+...`), `github:`/`gitlab:`/`bitbucket:` e, no npm, `usuario/repositorio`.
    Caminho local (`./x`, `/x`, `file:`) não conta."""
    return [(item.ecosystem, item.name) for items, _ in _commands(command) for item in items
            if item.remote]


def has_install(command: str) -> bool:
    """A linha traz algum comando de instalação (com nome, sem nome ou de fora do registro)."""
    return any(items or bare for items, bare in _commands(command))


def _bare_ecosystems(command: str) -> list[str]:
    found = [bare for _, bare in _commands(command) if bare]
    return list(dict.fromkeys(found))


def bare_install(command: str) -> str | None:
    """O ecossistema de uma instalação sem nome (`npm install`, `uv sync`), ou None."""
    found = _bare_ecosystems(command)
    return found[0] if found else None


# ---------------------------------------------------------------------------------------------
# O que o projeto já tem

def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(path.name) from exc


def _requirements_files(root: Path) -> list[Path]:
    return sorted(path for path in Path(root).glob("requirements*.txt") if path.is_file())


def _npm_declared(root: Path) -> set[str]:
    path = Path(root) / "package.json"
    if not path.is_file():
        return set()
    try:
        data = json.loads(_read(path))
    except json.JSONDecodeError as exc:
        raise ValueError(path.name) from exc
    if not isinstance(data, dict):
        raise ValueError(path.name)
    names = set()
    for table in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        deps = data.get(table)
        if isinstance(deps, dict):
            # `workspace:`, `file:`, `github:`, `npm:` e URL não vêm do registro.
            names.update(name for name, spec in deps.items()
                         if not re.match(r"^(?:workspace|file|link|git|github|npm|https?):",
                                         str(spec)) and _npm_name(name))
    return names


def _specs(value) -> list[str]:
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def _table(value) -> dict:
    return value if isinstance(value, dict) else {}


def _pypi_declared(root: Path) -> set[str]:
    names: set[str] = set()
    specs: list[str] = []
    path = Path(root) / "pyproject.toml"
    if path.is_file():
        import tomllib  # só quando há um pyproject para ler
        try:
            data = tomllib.loads(_read(path))
        except tomllib.TOMLDecodeError as exc:
            raise ValueError(path.name) from exc
        project = _table(data.get("project"))
        specs += _specs(project.get("dependencies"))
        for group in _table(project.get("optional-dependencies")).values():
            specs += _specs(group)
        for group in _table(data.get("dependency-groups")).values():
            specs += _specs(group)
        poetry = _table(_table(data.get("tool")).get("poetry"))
        names.update(_table(poetry.get("dependencies")))
        names.update(_table(poetry.get("dev-dependencies")))
        for group in _table(poetry.get("group")).values():
            names.update(_table(_table(group).get("dependencies")))
        names.discard("python")
        names = {re.sub(r"[-_.]+", "-", name).lower() for name in names}
    for requirements in _requirements_files(root):
        for line in _read(requirements).splitlines():
            line = re.sub(r"\s#.*$", "", line).strip()
            if line and not line.startswith(("#", "-", ".", "/")):
                specs.append(line)
    names.update(name for name in map(_pypi_name, specs) if name)
    return names


def declared(root, ecosystem: str) -> set[str]:
    """Nomes que o manifesto no disco declara. Manifesto que não abre levanta `ValueError`."""
    if ecosystem == "npm":
        return _npm_declared(root)
    if ecosystem == "pypi":
        return _pypi_declared(root)
    return set()


def _name_pattern(ecosystem: str, name: str) -> re.Pattern:
    if ecosystem == "pypi":
        text = "[-_.]+".join(re.escape(part) for part in re.split(r"[-_.]+", name))
    else:
        text = re.escape(name)
    return re.compile(rf"(?<![\w.@-]){text}(?!\w|[-.]\w)", re.I)


def _known_texts(root: Path, ecosystem: str):
    """Textos em que um nome conta como "já faz parte do projeto": os travamentos do disco e,
    do último commit, os manifestos e os travamentos (D12). O manifesto do disco não conta."""
    manifests = list(MANIFESTS[ecosystem])
    if ecosystem == "pypi":
        manifests += [path.name for path in _requirements_files(root)]
    for name in LOCKS[ecosystem]:
        try:
            yield (Path(root) / name).read_text(encoding="utf-8", errors="replace")
        except OSError:
            pass
    for name in [*manifests, *LOCKS[ecosystem]]:
        try:
            text = lib.git_output(root, "show", f"HEAD:{name}")
        except OSError:  # git ausente
            return
        if text:
            yield text


def known(root, ecosystem: str, name: str) -> bool:
    """O projeto já tem o pacote: aparece, com limite de palavra, nos arquivos de `_known_texts`."""
    pattern = _name_pattern(ecosystem, name)
    return any(pattern.search(text) for text in _known_texts(Path(root), ecosystem))


# ---------------------------------------------------------------------------------------------
# Registro oficial

def _registry_url(ecosystem: str, name: str) -> str:
    from urllib.parse import quote
    if ecosystem == "npm":
        return (os.environ.get("NOCODE_SDD_NPM_REGISTRY") or NPM_REGISTRY).rstrip("/") \
            + "/" + quote(name, safe="@")
    return (os.environ.get("NOCODE_SDD_PYPI_REGISTRY") or PYPI_REGISTRY).rstrip("/") \
        + "/" + quote(name) + "/json"


def _first_published(ecosystem: str, data) -> date | None:
    try:
        if ecosystem == "npm":
            stamps = [data["time"]["created"]]
        else:
            files = [file for group in data["releases"].values() for file in group] \
                or data["urls"]
            stamps = [file.get("upload_time_iso_8601") or file["upload_time"] for file in files]
        return min(datetime.fromisoformat(stamp).date() for stamp in stamps)
    except (KeyError, TypeError, AttributeError, ValueError):
        return None


def registry_info(ecosystem: str, name: str) -> tuple[str, date | None]:
    """`("existe", primeira publicação)`, `("nao_existe", None)` ou `("sem_resposta", None)`.

    Só `nao_existe` quando o registro diz que não há o nome (404; arquivo ausente em `file://`).
    Falha de rede, tempo esgotado, resposta que não é JSON ou sem a data: `sem_resposta`.
    """
    if ecosystem not in REGISTRY_NAMES:
        return "sem_resposta", None
    if ecosystem == "pypi":
        name = re.sub(r"[-_.]+", "-", name).lower()
    # Importados aqui: o `pretool` importa este módulo a cada ferramenta, e só uma consulta de
    # registro precisa da rede.
    import http.client
    from urllib.error import HTTPError, URLError
    from urllib.request import urlopen
    try:
        deadline = time.monotonic() + TIMEOUT
        chunks, size = [], 0
        with urlopen(_registry_url(ecosystem, name), timeout=TIMEOUT) as response:
            while chunk := response.read(65536):
                size += len(chunk)
                if size > MAX_RESPONSE:
                    raise ValueError("resposta grande demais")
                if time.monotonic() > deadline:
                    raise TimeoutError("prazo total esgotado")
                chunks.append(chunk)
        data = json.loads(b"".join(chunks))
    except HTTPError as exc:
        return ("nao_existe" if exc.code == 404 else "sem_resposta"), None
    except URLError as exc:
        return ("nao_existe" if isinstance(exc.reason, FileNotFoundError) else "sem_resposta"), None
    except (OSError, ValueError, http.client.HTTPException):
        return "sem_resposta", None
    created = _first_published(ecosystem, data)
    return ("existe", created) if created else ("sem_resposta", None)


# ---------------------------------------------------------------------------------------------
# Decisão

# Textos provisórios, a substituir pelos do autor.
NOT_FOUND = ("O pacote {} não existe no registro oficial de {}. "
             "O nome pode ter sido inventado: confira antes de tentar de novo.")
WANT = "O agente quer instalar {}, que ainda não {} parte do projeto."
SINCE = "{} existe no registro oficial desde {}."
YOUNG = "{} foi publicado há {} dias: pacote muito novo pede cuidado."
UNCHECKED = "Não consegui conferir {} no registro oficial."
NOT_CHECKED = "Este tipo de pacote não é conferido no registro."
UNREADABLE = "Não consegui ler o arquivo {}, e sem ele não sei que pacotes a instalação traz."
WANT_BARE = "O agente quer instalar as dependências do projeto."
OUTSIDE = ("O agente quer instalar {}, que vem de fora do registro oficial de pacotes e não "
           "pôde ser conferido.")
CONFIRM = "Você confirma?"


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " e " + names[-1]


def _new_packages(root, command: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Pacotes novos (ecossistema, nome) e os manifestos que não abriram."""
    wanted = list(installs(command))
    unreadable: list[str] = []
    for ecosystem in _bare_ecosystems(command):
        try:
            wanted += [(ecosystem, name) for name in sorted(declared(root, ecosystem))]
        except ValueError as exc:
            unreadable.append(str(exc))
    wanted = list(dict.fromkeys(wanted))
    return [(eco, name) for eco, name in wanted if not known(root, eco, name)], unreadable


def check(root, command: str) -> tuple[str, str] | None:
    """Decisão do guard para a linha de terminal: ("deny" | "ask", frase) ou None.

    Sai sem ler arquivo nem chamar o git quando a linha não traz comando de instalação.
    """
    if not has_install(command):
        return None
    new, unreadable = _new_packages(root, command)
    remote = list(dict.fromkeys(target for _, target in remote_sources(command)))
    if not new and not unreadable and not remote:
        return None
    sentences, missing, silent = [], [], set()
    for ecosystem, name in new:
        if ecosystem not in REGISTRY_NAMES:
            sentences.append(NOT_CHECKED)
            continue
        state, created = ("sem_resposta", None) if ecosystem in silent \
            else registry_info(ecosystem, name)
        if state == "nao_existe":
            missing.append(NOT_FOUND.format(name, REGISTRY_NAMES[ecosystem]))
        elif state == "existe":
            days = (date.today() - created).days
            sentences.append(YOUNG.format(name, days) if days < YOUNG_DAYS else
                             SINCE.format(name, f"{_MONTHS[created.month - 1]} de {created.year}"))
        else:
            silent.add(ecosystem)  # um registro que não responde não é perguntado de novo
            sentences.append(UNCHECKED.format(name))
    if missing:
        return "deny", " ".join(missing)
    head = []
    if new:
        head.append(WANT.format(_join([name for _, name in new]), "fazem" if len(new) > 1 else "faz"))
    elif unreadable:
        head.append(WANT_BARE)
    head += [UNREADABLE.format(name) for name in unreadable]
    if remote:
        # Sem credencial na frase: `https://usuario:senha@host/x` aparece como `https://host/x`.
        shown = [re.sub(r"(://)[^/@\s]*@", r"\1", target) for target in remote]
        sentences.append(OUTSIDE.format(_join(shown)))
    return "ask", " ".join([*head, *sentences, CONFIRM])
