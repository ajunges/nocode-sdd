# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""K-11: a versão do runtime em uso bate com a fixada no projeto.

Módulo importado pelo `verify`; não é executável. Só biblioteca padrão. Cobre Node, Python
(só sem `uv.lock`, porque com ele o `uv` escolhe a versão) e Ruby. Roda o comando da
ferramenta com limite de 5 segundos; comando ausente, que falha ou que demora vira "não
foi encontrado", nunca erro.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

NODE = ("node", ["node", "--version"])
PYTHON = ("python", ["python3", "--version"])
RUBY = ("ruby", ["ruby", "--version"])

# Arquivo, ferramenta e comando que dá a versão em uso.
PINS = (
    (".nvmrc", *NODE),
    (".node-version", *NODE),
    (".python-version", *PYTHON),
    (".ruby-version", *RUBY),
)
# Nome da ferramenta em `.tool-versions` -> (ferramenta, comando).
TOOL_VERSIONS = ".tool-versions"
TOOL_VERSIONS_NAMES = {"nodejs": NODE, "python": PYTHON, "ruby": RUBY}

LIMIT = 5
NUMBER = re.compile(r"\d+(?:\.\d+)*")


def _read(path):
    try:
        if path.is_file():
            return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        pass
    return ""


def _version(text):
    """A versão como o arquivo a escreve (sem o `v` inicial), ou None se não começa por dígito."""
    text = text.strip().removeprefix("v")
    return text if text[:1].isdigit() else None


def _lines(text):
    """Linhas sem comentário (`#` até o fim) e sem as vazias."""
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            yield line


def pinned(root):
    """(arquivo, ferramenta, versão fixada) de cada arquivo reconhecido em `root`."""
    root = Path(root)
    with_uv_lock = (root / "uv.lock").is_file()
    found = []
    for name, tool, _command in PINS:
        if tool == "python" and with_uv_lock:
            continue
        first = next(_lines(_read(root / name)), None)
        word = first.split()[0] if first else ""
        version = _version(word.removeprefix("ruby-") if tool == "ruby" else word)
        if version:
            found.append((name, tool, version))
    for line in _lines(_read(root / TOOL_VERSIONS)):
        parts = line.split()
        if parts[0] not in TOOL_VERSIONS_NAMES or len(parts) < 2:
            continue
        tool = TOOL_VERSIONS_NAMES[parts[0]][0]
        version = _version(parts[1])
        if version and not (tool == "python" and with_uv_lock):
            found.append((TOOL_VERSIONS, tool, version))
    return found


def _env():
    """O ambiente do comando, sem a pasta do interpretador que roda o `verify`.

    O `uv run` põe o `python3` dele à frente do PATH; sem tirá-lo, a versão do Python
    conferida seria a do `uv`, não a da máquina. Fora de um ambiente virtual não há
    `python3` do `uv` para esconder, e tirar a pasta esconderia o `python3`, o `node` e o
    `ruby` reais.
    """
    if sys.prefix == sys.base_prefix:
        return dict(os.environ)
    own = {os.path.realpath(Path(sys.executable).parent), os.path.realpath(Path(sys.prefix) / "bin")}
    path = os.pathsep.join(
        entry for entry in os.environ.get("PATH", "").split(os.pathsep)
        if entry and os.path.realpath(entry) not in own
    )
    return {**os.environ, "PATH": path}


def in_use(command):
    """A primeira sequência de números da saída do comando, ou None se ele não existe, falha ou demora."""
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, errors="replace",
            timeout=LIMIT, stdin=subprocess.DEVNULL, env=_env(),
        )
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    if result.returncode != 0:
        return None
    found = NUMBER.search(result.stdout + result.stderr)
    return found.group(0) if found else None


def _components(version):
    found = NUMBER.match(version)
    return found.group(0).split(".") if found else []


WHAT_TO_DO = {
    False: "Não troque a versão instalada nem o arquivo: avise o dono do projeto.",
    True: "Faça a verificação automática usar a versão fixada, ou combine com o dono a troca do arquivo.",
}


def findings(root, delivery=False):
    """Uma frase por arquivo cuja versão fixada não é o começo da versão em uso.

    Cada frase termina com o que fazer: com `delivery` (CI), o que destrava a entrega; sem ele, o aviso.
    """
    commands = {tool: command for _name, tool, command in PINS}
    used = {}
    problems = []
    for name, tool, version in pinned(root):
        if tool not in used:
            used[tool] = in_use(commands[tool])
        current = used[tool]
        head = f"K-11 (runtime na versão fixada): {name} fixa {tool} {version}, e"
        if current is None:
            problems.append(f"{head} {tool} não foi encontrado nesta máquina. {WHAT_TO_DO[delivery]}")
            continue
        wanted = _components(version)
        if _components(current)[:len(wanted)] != wanted:
            problems.append(f"{head} a versão em uso é {current}. {WHAT_TO_DO[delivery]}")
    return problems
