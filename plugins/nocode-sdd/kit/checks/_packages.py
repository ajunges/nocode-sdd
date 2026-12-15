# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""R-07: o agente só instala pacote novo com a confirmação da pessoa.

Módulo importado pelo `pretool`; não é executável. Só biblioteca padrão. Reconhece os comandos
de instalação de uma linha de terminal, separa o que o projeto já tem do que é novo e, em npm e
PyPI, consulta o registro oficial: nome que não existe é negado; os demais pedem a confirmação,
com a idade do pacote na frase. Cada consulta tem limite de 5 segundos, as de uma mesma instalação
rodam em paralelo com um prazo de 20 segundos para a regra inteira, e nada disso derruba o guard.

Limites conhecidos: só vê o comando escrito na linha (não um script, `make` nem `npm run`);
a instalação sem nome compara o manifesto da raiz da cópia, não o de uma subpasta; pacote
antigo e malicioso passa; o comentário do shell não é separado do comando, e as palavras dele
são lidas como argumentos (nome de pacote a conferir); as aspas de dentro de um `$(..)` que
está entre aspas não são acompanhadas, e um `#` depois delas pode fazer o texto seguinte ser
lido como comando, com pedido ou recusa a mais; arquivo de requisitos (`-r`,
`--with-requirements`) só é lido se for um `requirements*.txt` da raiz, e as dependências que
um script declara em si mesmo não são lidas; o texto do `-c` de `pnpm dlx` e de `bunx` não é
lido como comando; comando dentro de crases, entregue por `xargs`, dentro de
`function f { .. }` ou com nome montado por expansão (`$'..'`, `${x}`) não é reconhecido, nem
o subcomando do npm abreviado por prefixo (`npm exe`); no `uv`, opção que leva valor num
subcomando e não leva em outro (`--no-binary`, `--editable`) é lida sempre com valor, e pode
levar junto o nome do pacote.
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
TIMEOUT = 5  # segundos, para cada consulta inteira
RULE_LIMIT = 20  # segundos, para todas as consultas de uma instalação
MAX_WORKERS = 8  # consultas ao mesmo tempo
MAX_RESPONSE = 32 * 1024 * 1024  # bytes, da resposta já descomprimida
LEFTOVER = False  # sobrou consulta em andamento depois do prazo (o `pretool` então encerra à força)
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
              "--timeout", "--trusted-host", "--upgrade-strategy", "--progress-bar"}
_UV_VALUE = _PIP_VALUE | {"--python", "-p", "-P", "--index", "--default-index", "--group",
                          "--optional", "--extra", "--resolution", "--directory", "--project",
                          "--exclude-newer", "--index-strategy", "--keyring-provider",
                          "--link-mode", "--config-file", "--with", "-w", "--with-editable",
                          "--with-requirements", "--rev", "--tag", "--branch", "--git",
                          "--env-file", "--package", "--no-group", "--only-group", "--no-extra",
                          "--upgrade-group", "--color", "--prerelease", "--prerelease-package",
                          "--python-platform", "--fork-strategy", "--exclude-newer-package",
                          "--refresh-package", "--reinstall-package", "--no-sources-package",
                          "--no-editable-package", "--no-install-package", "--no-build-package",
                          "--no-binary-package", "--no-build-isolation-package",
                          "--config-setting", "--config-settings-package",
                          "--allow-insecure-host", "--constraints", "-b", "--build-constraints",
                          "--overrides", "--torch-backend", "--bounds", "--marker"}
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
# Opções cujo valor é um endereço de onde instalar, e não o registro oficial (`--registry x`).
_NODE_MIRRORS = {"--registry"}
_PY_MIRRORS = {"-i", "--index-url", "--extra-index-url", "--index", "--default-index"}
_UV_RUN_SKIPS = {"--no-sync", "--frozen", "--no-project", "--script"}
_WRAPPERS = {"sudo", "doas", "env", "command", "time", "nohup", "exec", "nice", "builtin",
             "timeout"}
_DURATION = re.compile(r"^\d+(?:\.\d+)?[smhd]?$")  # o prazo do `timeout 60 comando`
# Palavras do shell que vêm antes do comando: `then npm install x`, `{ npm install x; }`.
_KEYWORDS = {"{", "!", "if", "then", "else", "elif", "do", "while", "until"}
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish"}
_SHELL_C = re.compile(r"^-[A-Za-z]*c[A-Za-z]*$")  # `-c`, `-lc`, `-ce`
# Subcomandos que rodam um pacote como o `npx` e o `bunx`: as opções com valor e as que nomeiam
# o pacote. No npm, `-p` é outra opção (`--parseable`).
_EXEC = {
    ("npm", "exec"): (_VALUES["npm"] | {"-c", "--call"}, ("--package",)),
    ("pnpm", "dlx"): (_VALUES["pnpm"], ("--package",)),
    ("yarn", "dlx"): (_VALUES["yarn"], ("--package", "-p")),
    ("bun", "x"): (_VALUES["bunx"], ("--package", "-p")),
}
# Apelidos que o npm aceita para os subcomandos que instalam (de `lib/utils/cmd-list.js`).
_NPM_ALIASES = {
    **dict.fromkeys(("i", "add", "in", "ins", "inst", "insta", "instal", "isnt", "isnta",
                     "isntal", "isntall", "it", "install-test"), "install"),
    **dict.fromkeys(("clean-install", "ic", "install-clean", "isntall-clean", "cit", "sit",
                     "install-ci-test", "clean-install-test"), "ci"),
    **dict.fromkeys(("up", "upgrade", "u", "udpate"), "update"),
    "x": "exec",
}
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_ARCHIVE = re.compile(r"\.(tgz|tar|gz|zip|whl)$", re.I)
_NPM_NAME = re.compile(r"^(?:@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*$", re.I)
_PY_NAME = re.compile(r"^([A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)(.*)$", re.S)
_PROGRAMS = {"npm", "pnpm", "yarn", "bun", "npx", "pnpx", "bunx", "pip", "python", "uv", "uvx",
             "pipx", "poetry", "cargo", "go", "gem", "bundle", "composer", "brew"}


_QUOTING = re.compile(r"[\\'\"]")
# Aspas e barras de um trecho de linha, menos a barra do fim, que continua a linha.
_INERT = re.compile(r"['\"]|\\(?=[^\r])")
_HEREDOC = re.compile(r"<<(-?)[ \t]*(?:(['\"])(.*?)\2|\\?([^\s;&|<>()'\"]+))")


def without_inert_quotes(command: str) -> str:
    """O comando sem as aspas que o shell não lê como aspas: as de um comentário e as do corpo
    de um heredoc. Sem isto, dois comentários com apóstrofo fazem a leitura por palavras tratar
    o comando que está entre eles como texto entre aspas.

    Só tira aspas e barras, nunca texto: as palavras de um comentário continuam na análise.
    O trecho pode não ser comentário para o shell (`${x:+ #}`, crases), e tirar as aspas dele
    separaria o que elas juntavam; por isso esta leitura soma à do comando como está, não a
    substitui (`readings`). Acompanha as aspas como o `shlex`."""
    out: list[str] = []
    quote, pending, i, size = "", [], 0, len(command)
    while i < size:
        char = command[i]
        if quote:
            if char == "\\" and quote == '"':
                out.append(command[i:i + 2])
                i += 2
                continue
            if char == quote:
                quote = ""
        elif char == "\\":
            out.append(command[i:i + 2])
            i += 2
            continue
        elif char in "'\"":
            quote = char
        elif char == "#" and (not out or out[-1] in (" ", "\t", "\r", "\n", ";", "&", "|", "(")):
            end = command.find("\n", i)
            end = size if end < 0 else end
            out.append(_INERT.sub("", command[i:end]))
            i = end
            continue
        elif command.startswith("<<<", i):
            out.append("<<<")
            i += 3
            continue
        elif char == "<" and (found := _HEREDOC.match(command, i)):
            pending.append((found.group(1), found.group(3) if found.group(2) else found.group(4)))
            out.append(found.group())
            i = found.end()
            continue
        elif char == "\n" and pending:
            for dash, word in pending:  # o corpo de cada heredoc aberto na linha, até o delimitador
                while i < size:
                    end = command.find("\n", i + 1)
                    end = size if end < 0 else end
                    line = command[i + 1:end]
                    out.append("\n" + _INERT.sub("", line))
                    i = end
                    if (line.lstrip("\t") if dash else line) == word:
                        break
            pending = []
            continue
        out.append(char)
        i += 1
    return "".join(out)


def readings(command: str) -> list[str]:
    """As leituras do comando a analisar: como está e sem as aspas inertes. Vale o que qualquer
    uma delas detecta."""
    return list(dict.fromkeys((command, without_inert_quotes(command))))


def _words(command: str) -> list[str]:
    """Palavras da linha, com os operadores do shell (`;`, `&&`, `|`, `>`...) como palavras à parte."""
    text = command.replace("\r", " ").replace("\n", " ; ")
    lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        # Aspa que não fecha. Pode ser erro de sintaxe, mas também uma forma de aspas que esta
        # leitura não acompanha (`$'it\\'s'`): sem saber onde elas valem, a análise segue sem aspas.
        return re.sub(r"([;|&()<>])", r" \1 ", _QUOTING.sub("", text)).split()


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
    while i < len(words) and (words[i] in _KEYWORDS or _ASSIGNMENT.match(words[i])):
        i += 1
    while i < len(words) and _program(words[i]) in _WRAPPERS:  # um ou mais: `sudo env X=1`
        i += 1
        while i < len(words) and _program(words[i]) not in _PROGRAMS | _SHELLS and (
                words[i].startswith("-") or _ASSIGNMENT.match(words[i])
                or words[i - 1].startswith("-") or _DURATION.match(words[i])):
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
    if "@npm:" in token:  # apelido `x@npm:y`: o que se instala é `y`
        token = token.split("@npm:", 1)[1]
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
        sub = _NPM_ALIASES.get(sub, sub)
    if (program, sub) in _EXEC:
        values, runner = _EXEC[(program, sub)]
        positionals, explicit, _, _ = _split_args(args, values, replace=runner)
        return _names("npm", explicit or positionals[1:2]), False
    if program == "npm":
        if sub in ("ci", "update"):
            return [], True
        if sub == "install":
            return _names("npm", rest), not rest
    elif program == "pnpm":
        if sub in ("add", "install", "i"):
            return _names("npm", rest), sub != "add" and not rest
        if sub in ("update", "up", "upgrade"):
            return [], True
    elif program == "yarn":
        if sub == "add":
            return _names("npm", rest), False
        if sub in (None, "install", "upgrade", "up"):
            return [], True
    elif program == "bun":
        if sub in ("add", "install", "i"):
            return _names("npm", rest), sub != "add" and not rest
        if sub == "update":
            return [], True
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


def _uv_run_scan(args: list[str]) -> tuple[bool, bool, int]:
    """Lê as opções do próprio `uv run`: (é `uv run`?, sincroniza?, onde elas terminam).

    Sincroniza o ambiente com o `pyproject.toml` antes de rodar o comando, a não ser com
    `--no-sync`, `--frozen`, `--no-project` ou `--script`. As opções terminam no comando que
    `uv run` roda (ou em `--`): o que vem depois é do programa rodado, não do `uv`."""
    run = skipped = False
    i = 0
    while i < len(args):
        token = args[i]
        if token == "--":
            break
        if token.startswith("-") and len(token) > 1:
            option, equals, _ = token.partition("=")
            if option in _UV_RUN_SKIPS:
                skipped = True
            if option in _UV_VALUE and not equals:
                i += 1
        elif not run:
            if token != "run":
                return False, False, len(args)
            run = True
        else:
            break  # o comando que `uv run` roda; o que vem depois é dele
        i += 1
    return run, run and not skipped, min(i, len(args))


def _python_command(program: str, args: list[str]):
    """pip, python -m pip, uv, uvx, pipx, poetry -> (nomes, instalação sem nome?).

    A instalação sem nome é `True`, ou `"uv-run"` quando só vale com um `pyproject.toml`."""
    if program == "python":
        if args[:2] == ["-m", "pip"] and args[2:3] == ["install"]:
            return _pip_install(args[3:])
        return [], False
    if program == "pip":
        return _pip_install(args[1:]) if args[:1] == ["install"] else ([], False)
    positionals, explicit, with_values, _ = _split_args(
        args, _VALUES[program], replace=("--from", "--spec"), add=("--with", "-w"))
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
        if sub == "run":  # só as opções do próprio `uv run`: `--with` soma pacotes ao ambiente
            _, syncs, end = _uv_run_scan(args)
            _, _, with_values, options = _split_args(args[:end], _UV_VALUE, add=("--with", "-w"))
            if any(o.partition("=")[0] == "--with-requirements" for o in options):
                return _names("pypi", with_values), True
            return _names("pypi", with_values), "uv-run" if syncs else False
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


def _call_texts(args: list[str]):
    """O texto de cada `-c`/`--call` do `npx` e do `npm exec`, que roda num shell."""
    for i, token in enumerate(args):
        option, equals, value = token.partition("=")
        if option in ("-c", "--call"):
            if equals:
                yield value
            elif i + 1 < len(args):
                yield args[i + 1]


def _mirrors(ecosystem: str, args: list[str], options: set[str]) -> list[_Item]:
    """Alvo de fora do registro oficial de cada opção de registro (`--registry x`, `-i=x`)."""
    found = []
    for i, token in enumerate(args):
        option, equals, value = token.partition("=")
        if option in options:
            if not equals:
                value = args[i + 1] if i + 1 < len(args) else ""
            if value:
                found.append(_Item(ecosystem, value, True))
    return found


MAX_WRAP_DEPTH = 3  # o mesmo limite da regra dos hooks de commit, no `pretool`


class TooWrapped(Exception):
    """Comando embrulhado (`bash -c`, `eval`, `npx -c`) além de `MAX_WRAP_DEPTH` níveis."""


def _wrapped(text: str, depth: int):
    """Os comandos do texto que um embrulho roda. Além do limite não relê: levanta `TooWrapped`,
    e o `pretool` nega o comando."""
    if depth >= MAX_WRAP_DEPTH:
        raise TooWrapped
    return _commands(text, depth + 1)


def _commands(command: str, depth: int = 0):
    """(itens, ecossistema da instalação sem nome ou None) de cada comando simples.

    A instalação sem nome é `"npm"`, `"pypi"` ou `"uv-run"` (`pypi`, se há `pyproject.toml`).
    Levanta `TooWrapped` se o comando está embrulhado além de `MAX_WRAP_DEPTH` níveis."""
    for text in readings(command):
        for words in _segments(text):
            # Palavra que começa com `#` pode abrir um comentário: lê também o comando sem ela e sem
            # o que vem depois, para `npm install # nota` contar como instalação sem nome.
            comment = next((i for i, word in enumerate(words) if i and word.startswith("#")), None)
            if comment:
                yield from _commands(shlex.join(words[:comment]), depth)
            start = _find_program(words)
            if start is None:
                continue
            program, args = _program(words[start]), words[start + 1:]
            if program in _SHELLS:
                for i, arg in enumerate(args[:-1]):
                    if _SHELL_C.match(arg):
                        # Tudo o que vem depois das opções (`-c -e`, `-c -o pipefail`, `-c --`): na
                        # leitura sem aspas o comando chega em pedaços.
                        inner = args[i + 1:]
                        while inner and inner[0][:1] in ("-", "+"):
                            valued = inner[0] in ("-o", "+o", "-O", "+O")
                            option, inner = inner[0], inner[2 if valued else 1:]
                            if option == "--":
                                break
                        yield from _wrapped(" ".join(inner), depth)
                        break
            elif program == "eval":
                yield from _wrapped(" ".join(args), depth)
            elif program in ("npm", "pnpm", "yarn", "bun", "npx", "pnpx", "bunx"):
                names, bare = _node_command(program, args)
                if names or bare:
                    names = names + _mirrors("npm", args, _NODE_MIRRORS)
                yield names, "npm" if bare else None
                if program in ("npm", "npx"):
                    for call in _call_texts(args):
                        yield from _wrapped(call, depth)
            elif program in ("pip", "python", "uv", "uvx", "pipx", "poetry"):
                names, bare = _python_command(program, args)
                if names or bare:
                    own = args
                    if program == "uv":  # em `uv run`, só as opções do próprio `uv run`
                        is_run, _, end = _uv_run_scan(args)
                        own = args[:end] if is_run else args
                    names = names + _mirrors("pypi", own, _PY_MIRRORS | ({"--git"} if program == "uv" else set()))
                yield names, "uv-run" if bare == "uv-run" else "pypi" if bare else None
            elif program in _OTHER_COMMANDS:
                yield _other_command(program, args)[0], None


def installs(command: str) -> list[tuple[str, str]]:
    """Ecossistema e nome de cada pacote que a linha nomeia, sem versão, extras nem opções."""
    return list(dict.fromkeys((item.ecosystem, item.name) for items, _ in _commands(command)
                              for item in items if not item.remote))


def remote_sources(command: str) -> list[tuple[str, str]]:
    """Ecossistema e alvo de cada instalação que vem de fora do registro oficial: endereço
    (`https://`, `git+...`), `github:`/`gitlab:`/`bitbucket:` e, no npm, `usuario/repositorio`.
    Caminho local (`./x`, `/x`, `file:`) não conta."""
    return list(dict.fromkeys((item.ecosystem, item.name) for items, _ in _commands(command)
                              for item in items if item.remote))


def has_install(command: str) -> bool:
    """A linha traz algum comando de instalação (com nome, sem nome ou de fora do registro)."""
    return any(items or bare for items, bare in _commands(command))


def _bare_ecosystems(command: str, root=None) -> list[str]:
    """Ecossistemas das instalações sem nome. `uv run` só conta com um `pyproject.toml` na raiz
    (sem `root`, conta sempre)."""
    found = []
    for _, bare in _commands(command):
        if bare == "uv-run":
            bare = "pypi" if root is None or (Path(root) / "pyproject.toml").is_file() else None
        if bare:
            found.append(bare)
    return list(dict.fromkeys(found))


def bare_install(command: str) -> str | None:
    """O ecossistema de uma instalação sem nome (`npm install`, `uv sync`, `npm update`), ou None."""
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


# O que vem logo antes de um nome sem escopo que, na verdade, é o fim de `@escopo/nome`.
_SCOPE_BEFORE = re.compile(r"@[a-z0-9][a-z0-9._~-]*/$", re.I)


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


class _Texts:
    """Os textos de `_known_texts`, lidos uma vez só e só até onde alguém precisar deles."""

    def __init__(self, root: Path, ecosystem: str):
        self._pending = _known_texts(Path(root), ecosystem)
        self._read: list[str] = []

    def __iter__(self):
        i = 0
        while True:
            if i == len(self._read):
                text = next(self._pending, None)
                if text is None:
                    return
                self._read.append(text)
            yield self._read[i]
            i += 1


def known(root, ecosystem: str, name: str, texts=None) -> bool:
    """O projeto já tem o pacote: aparece, com limite de palavra, nos arquivos de `_known_texts`.

    Um nome sem escopo (`react-dialog`) não conta quando só existe o pacote com escopo
    (`@radix-ui/react-dialog`). `texts` (de `_Texts`) evita reler os arquivos a cada nome."""
    pattern = _name_pattern(ecosystem, name)
    unscoped = ecosystem == "npm" and not name.startswith("@")
    if texts is None:
        texts = _known_texts(Path(root), ecosystem)
    for text in texts:
        for found in pattern.finditer(text):
            if not unscoped or not _SCOPE_BEFORE.search(text[max(0, found.start() - 80):found.start()]):
                return True
    return False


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


class _TooBig(Exception):
    """A resposta, já descomprimida, passou de `MAX_RESPONSE`."""


def _read_body(response, deadline: float) -> bytes:
    """Lê a resposta aos poucos (o que já chegou), descomprimindo o gzip em fluxo. Levanta
    `TimeoutError` passado o prazo e `_TooBig` passado o teto, medido depois de descomprimir."""
    import zlib
    headers = getattr(response, "headers", None)
    gzipped = headers is not None and "gzip" in str(headers.get("Content-Encoding") or "").lower()
    unzip = zlib.decompressobj(16 + zlib.MAX_WBITS) if gzipped else None
    read = getattr(response, "read1", None) or response.read
    chunks, size = [], 0
    while chunk := read(65536):
        if time.monotonic() > deadline:
            raise TimeoutError("prazo esgotado")
        if unzip:
            chunk = unzip.decompress(chunk, MAX_RESPONSE - size + 1)
        size += len(chunk)
        if size > MAX_RESPONSE:
            raise _TooBig
        chunks.append(chunk)
    if unzip:
        chunks.append(unzip.flush())
        if size + len(chunks[-1]) > MAX_RESPONSE:
            raise _TooBig
    return b"".join(chunks)


def _registry_query(ecosystem: str, name: str, limit: float | None = None) -> tuple[str, date | None]:
    """Como `registry_info`, com um quarto resultado, `("sem_conexao", None)`: não conectou, a
    rede falhou antes da resposta ou o registro respondeu 5xx. É o único que cala o registro para
    os demais nomes da chamada. `limit` é o instante (`time.monotonic`) em que a regra inteira
    para de esperar."""
    if ecosystem not in REGISTRY_NAMES:
        return "sem_resposta", None
    if ecosystem == "pypi":
        name = re.sub(r"[-_.]+", "-", name).lower()
    # Importados aqui: o `pretool` importa este módulo a cada ferramenta, e só uma consulta de
    # registro precisa da rede, da compressão e (em `_lookup`) das threads.
    import http.client
    import zlib
    from urllib.error import HTTPError, URLError
    from urllib.request import Request, urlopen
    deadline = time.monotonic() + TIMEOUT
    if limit is not None:
        deadline = min(deadline, limit)
    try:
        request = Request(_registry_url(ecosystem, name), headers={"Accept-Encoding": "gzip"})
        with urlopen(request, timeout=max(0.1, min(TIMEOUT, deadline - time.monotonic()))) as response:
            try:
                body = _read_body(response, deadline)
            except (TimeoutError, _TooBig):
                # Chegou com sucesso, mas não deu para ler tudo: o pacote existe, a idade não foi vista.
                return "existe", None
            except (zlib.error, OSError, ValueError, http.client.HTTPException):
                return "sem_resposta", None
        data = json.loads(body)
    except HTTPError as exc:
        exc.close()
        if exc.code == 404:
            return "nao_existe", None
        return ("sem_conexao" if exc.code >= 500 else "sem_resposta"), None
    except URLError as exc:
        return ("nao_existe" if isinstance(exc.reason, FileNotFoundError) else "sem_conexao"), None
    except ValueError:  # endereço inválido, ou a resposta não é JSON
        return "sem_resposta", None
    except (OSError, http.client.HTTPException):
        return "sem_conexao", None
    created = _first_published(ecosystem, data)
    return ("existe", created) if created else ("sem_resposta", None)


def registry_info(ecosystem: str, name: str) -> tuple[str, date | None]:
    """`("existe", primeira publicação)`, `("existe", None)`, `("nao_existe", None)` ou
    `("sem_resposta", None)`.

    Só `nao_existe` quando o registro diz que não há o nome (404; arquivo ausente em `file://`).
    `("existe", None)`: a resposta chegou com sucesso, mas passou do prazo ou do teto no meio
    da leitura. Falha de rede, resposta que não é JSON ou sem a data: `sem_resposta`.
    """
    state, created = _registry_query(ecosystem, name)
    return ("sem_resposta", None) if state == "sem_conexao" else (state, created)


def _lookup(items: list[tuple[str, str]]) -> dict[tuple[str, str], tuple[str, date | None]]:
    """Consulta o registro de cada (ecossistema, nome), até `MAX_WORKERS` ao mesmo tempo, com
    `RULE_LIMIT` segundos para o conjunto. O que não terminou no prazo, ou deu erro, fica como
    `sem_resposta`. Só uma falha de conexão cala o registro para os nomes seguintes."""
    global LEFTOVER
    LEFTOVER = False
    deadline = time.monotonic() + RULE_LIMIT
    results = {item: ("sem_resposta", None) for item in items}
    silent: set[str] = set()

    def one(item):
        if item[0] in silent:
            return "sem_resposta", None
        state, created = _registry_query(item[0], item[1], deadline)
        if state == "sem_conexao":
            silent.add(item[0])
            return "sem_resposta", None
        return state, created

    if len(items) == 1:
        try:
            results[items[0]] = one(items[0])
        except Exception:  # a consulta nunca derruba o guard
            pass
        return results
    from concurrent.futures import ThreadPoolExecutor, wait
    pool = ThreadPoolExecutor(max_workers=max(1, min(MAX_WORKERS, len(items))))
    try:
        futures = {pool.submit(one, item): item for item in items}
        done, pending = wait(futures, timeout=max(0.0, deadline - time.monotonic()))
    except (RuntimeError, OSError):  # sem como criar a thread
        pool.shutdown(wait=False, cancel_futures=True)
        LEFTOVER = True  # pode haver consulta já submetida
        return results
    for future in done:
        try:
            results[futures[future]] = future.result()
        except Exception:
            pass
    pool.shutdown(wait=False, cancel_futures=True)
    LEFTOVER = any(not future.done() for future in pending)  # cancelada conta como terminada
    return results


# ---------------------------------------------------------------------------------------------
# Decisão

# Textos provisórios, a substituir pelos do autor.
NOT_FOUND = ("O pacote {} não existe no registro oficial de {}. "
             "O nome pode ter sido inventado: confira antes de tentar de novo.")
WANT = "O agente quer instalar {}, que ainda não {} parte do projeto."
SINCE = "{} existe no registro oficial desde {}."
OLD_ONE = "{} existe no registro oficial há mais de {} dias."
OLD_MANY = "Existem no registro oficial há mais de {} dias: {}."
YOUNG = "{} foi publicado há {} dias: pacote muito novo pede cuidado."
NO_AGE = "{} existe no registro oficial; não consegui conferir há quanto tempo."
UNCHECKED = "Não consegui conferir {} no registro oficial."
NOT_CHECKED = "Este tipo de pacote não é conferido no registro: {}."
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
    for ecosystem in _bare_ecosystems(command, root):
        try:
            wanted += [(ecosystem, name) for name in sorted(declared(root, ecosystem))]
        except ValueError as exc:
            unreadable.append(str(exc))
    wanted = list(dict.fromkeys(wanted))
    texts: dict[str, _Texts] = {}
    return [(eco, name) for eco, name in wanted
            if not known(root, eco, name, texts.setdefault(eco, _Texts(root, eco)))], unreadable


def check(root, command: str) -> tuple[str, str] | None:
    """Decisão do guard para a linha de terminal: ("deny" | "ask", frase) ou None.

    Sai sem ler arquivo nem chamar o git quando a linha não traz comando de instalação.
    A frase começa pelo que pede atenção (de fora do registro, muito novo, não conferido) e
    deixa para o fim, numa sentença só, o que existe há mais de `YOUNG_DAYS` dias.
    """
    if not has_install(command):
        return None
    new, unreadable = _new_packages(root, command)
    remote = list(dict.fromkeys(target for _, target in remote_sources(command)))
    if not new and not unreadable and not remote:
        return None
    found = _lookup([item for item in new if item[0] in REGISTRY_NAMES])
    missing, young, no_age, unchecked, not_checked, old = [], [], [], [], [], []
    for ecosystem, name in new:
        if ecosystem not in REGISTRY_NAMES:
            not_checked.append(name)
            continue
        state, created = found[(ecosystem, name)]
        if state == "nao_existe":
            missing.append(NOT_FOUND.format(name, REGISTRY_NAMES[ecosystem]))
        elif state != "existe":
            unchecked.append(name)
        elif created is None:
            no_age.append(NO_AGE.format(name))
        elif (days := (date.today() - created).days) < YOUNG_DAYS:
            young.append(YOUNG.format(name, days))
        else:
            old.append((name, created))
    if missing:
        return "deny", " ".join(missing)
    head = []
    if new:
        head.append(WANT.format(_join([name for _, name in new]), "fazem" if len(new) > 1 else "faz"))
    elif unreadable:
        head.append(WANT_BARE)
    head += [UNREADABLE.format(name) for name in unreadable]
    sentences = []
    if remote:
        # Sem credencial na frase: `https://usuario:senha@host/x` aparece como `https://host/x`.
        shown = [re.sub(r"(://)[^/@\s]*@", r"\1", target) for target in remote]
        sentences.append(OUTSIDE.format(_join(shown)))
    sentences += young + no_age
    if unchecked:
        sentences.append(UNCHECKED.format(_join(unchecked)))
    if not_checked:
        sentences.append(NOT_CHECKED.format(", ".join(not_checked)))
    if len(new) == 1 and old:
        name, created = old[0]
        sentences.append(SINCE.format(name, f"{_MONTHS[created.month - 1]} de {created.year}"))
    elif len(old) == 1:
        sentences.append(OLD_ONE.format(old[0][0], YOUNG_DAYS))
    elif old:
        sentences.append(OLD_MANY.format(YOUNG_DAYS, ", ".join(name for name, _ in old)))
    return "ask", " ".join([*head, *sentences, CONFIRM])
