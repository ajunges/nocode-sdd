# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Instruções e documentação em pé: K-02, K-03, K-08 e F-base-4.

Módulo importado pelo `verify`; não é executável. Só biblioteca padrão.
Confere a estrutura, não o conteúdo: que o CLAUDE.md só importe o AGENTS.md (K-02), que
as instruções caibam no orçamento (K-03), que o README e o docs/product.md tenham as
seções exigidas (F-base-4 e K-08) e que os links e os comandos `scripts/` citados nos
documentos existam (K-08). Os documentos de `changes/` ficam de fora.
"""
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _kit as kit  # noqa: E402
import _lib as lib  # noqa: E402

INSTRUCTIONS_MAX_LINES = 200
INSTRUCTIONS_MAX_BYTES = 16000
REQUIRED = {
    "README.md": ("Como rodar", "Onde está publicado", "Como desligar"),
    "docs/product.md": ("Propósito", "Para quem", "O que o produto nunca faz"),
}
CLAUDE = "CLAUDE.md"
AGENTS = kit.AGENTS
SINGLE_SOURCE = "K-02 (fonte única): "
BUDGET = "K-03 (instruções dentro do orçamento): "
STANDING = "K-08 (documentação em pé): "
README = "F-base-4 (como rodar e como desligar): "
_PREFIX = {"README.md": README, "docs/product.md": STANDING}

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r"^ {0,3}(#+)[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
_CODE_SPAN = re.compile(r"`+([^`\n]+)`+")
_LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^()\s<>]+)\)")
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


def _read(root, rel):
    """O texto do arquivo, ou uma frase que explica por que não foi possível ler."""
    try:
        return (Path(root) / rel).read_text(encoding="utf-8-sig"), None
    except UnicodeDecodeError:
        return None, f"{rel} não está em UTF-8."
    except OSError as error:
        return None, f"não consegui ler {rel}: {error}."


def _lines(text):
    """`(número da linha, texto, dentro de bloco cercado)` de cada linha; as cercas contam como bloco."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        match = _FENCE.match(line)
        if fence is None:
            if match:
                fence = match.group(1)
                yield number, line, True
                continue
            yield number, line, False
        else:
            yield number, line, True
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) \
                    and not line.strip().strip(fence[0]):
                fence = None


def _key(title):
    """O título para comparar: normalizado (NFC), sem diferenciar maiúsculas, sem o que vem antes da
    primeira letra ou dígito (um emoji, por exemplo) e sem a pontuação e os espaços do fim."""
    text = unicodedata.normalize("NFC", unicodedata.normalize("NFC", title).casefold())
    letters = [i for i, char in enumerate(text) if char.isalnum()]
    return text[letters[0]:letters[-1] + 1] if letters else ""


def _has_section(text, title):
    """Há um título com esse texto (qualquer nível; ver `_key`) e uma linha de texto sob ele.

    Subtítulos mais fundos e o texto deles contam como conteúdo; a seção acaba no próximo título de
    mesmo nível ou de nível acima.
    """
    wanted = _key(title)
    level = None
    for _, line, fenced in _lines(text):
        heading = None if fenced else _HEADING.match(line)
        if heading:
            depth = len(heading.group(1))
            if level is not None and depth <= level:
                level = None
            if level is None and _key(heading.group(2)) == wanted:
                level = depth
        elif level is not None and line.strip():
            return True
    return False


def _section_problems(root, rel):
    prefix = _PREFIX[rel]
    if not (Path(root) / rel).is_file():
        return [f"{prefix}{rel} não existe. Crie-o com as seções: {', '.join(REQUIRED[rel])}."]
    text, failure = _read(root, rel)
    if failure:
        return [f"{prefix}{failure} Restaure-o pelo git."]
    return [
        f"{prefix}{rel} não tem a seção \"{title}\" ou ela está vazia. Escreva o título e ao menos uma linha sob ele."
        for title in REQUIRED[rel] if not _has_section(text, title)
    ]


def _is_inside(root, path):
    try:
        Path(path).relative_to(root)
    except ValueError:
        return False
    return True


def document_problems(root, rel):
    """Links internos e comandos `scripts/` citados em `rel` que não existem, um por frase."""
    text, failure = _read(root, rel)
    if failure:
        return [f"{STANDING}{failure} Restaure-o pelo git."]
    root = Path(root).resolve()
    folder = (root / rel).parent
    found = []
    for number, line, fenced in _lines(text):
        if fenced:
            continue
        for span in _CODE_SPAN.finditer(line):
            words = span.group(1).split()
            command = words[0] if words else ""
            if command.startswith("scripts/") and not any(c in command for c in "*?[{<$"):
                if not (root / command).exists():
                    found.append(
                        f"{STANDING}{rel}:{number} cita `{command}`, que não existe. "
                        "Corrija o nome ou tire a citação."
                    )
        for link in _LINK.finditer(_CODE_SPAN.sub(" ", line)):
            target = link.group(1)
            if _SCHEME.match(target) or target.startswith(("#", "/")):
                continue
            name = unquote(target.split("#", 1)[0])
            if not name:
                continue
            try:
                path = Path(folder, name).resolve()
                exists = _is_inside(root, path) and path.exists()
            except (ValueError, OSError):
                exists = False
            if not exists:
                found.append(
                    f"{STANDING}{rel}:{number} aponta para {target}, que não existe nesta cópia. "
                    "Corrija o link ou tire a citação."
                )
    return found


def _is_standing_doc(name):
    parts = name.split("/")
    return name.endswith(".md") and (len(parts) == 1 or parts[0] == "docs")


def _single_source_problems(root):
    if not (Path(root) / AGENTS).is_file():
        return [f"{SINGLE_SOURCE}{AGENTS} não existe. Restaure-o pelo git."]
    if not (Path(root) / CLAUDE).is_file():
        return [f"{SINGLE_SOURCE}{CLAUDE} não existe. Crie-o só com a linha @{AGENTS}."]
    text, failure = _read(root, CLAUDE)
    if failure:
        return [f"{SINGLE_SOURCE}{failure} Restaure-o pelo git."]
    if [line.strip() for line in text.splitlines() if line.strip()] != [f"@{AGENTS}"]:
        return [f"{SINGLE_SOURCE}{CLAUDE} deve ter só a linha @{AGENTS}; as regras do projeto ficam no {AGENTS}. "
                f"Mova o texto próprio para o {AGENTS}."]
    return []


def _budget_problems(root):
    sizes = {}
    for rel in (AGENTS, kit.PROTOCOL):
        path = Path(root) / rel
        if not path.is_file():
            sizes[rel] = (0, 0)
            continue
        try:
            data = path.read_bytes()
        except OSError as error:
            return [f"{BUDGET}não consegui ler {rel}: {error}. Restaure-o pelo git."]
        sizes[rel] = (len(data.splitlines()), len(data))
    lines = sum(n for n, _ in sizes.values())
    size = sum(b for _, b in sizes.values())
    if lines <= INSTRUCTIONS_MAX_LINES and size <= INSTRUCTIONS_MAX_BYTES:
        return []
    protocol_lines, protocol_bytes = sizes[kit.PROTOCOL]
    room_lines = max(0, INSTRUCTIONS_MAX_LINES - protocol_lines)
    room_bytes = max(0, INSTRUCTIONS_MAX_BYTES - protocol_bytes)
    return [
        f"{BUDGET}{AGENTS} e {kit.PROTOCOL} somam {lines} linhas e {size} bytes; "
        f"o limite é {INSTRUCTIONS_MAX_LINES} linhas e {INSTRUCTIONS_MAX_BYTES} bytes. "
        f"O protocolo ocupa {protocol_lines} linhas e {protocol_bytes} bytes, então cabem ao projeto "
        f"{room_lines} linhas e {room_bytes} bytes. Encurte o {AGENTS}."
    ]


def problems(root):
    """Todos os problemas das quatro conferências, sem o prefixo `projeto:`."""
    found = _single_source_problems(root) + _budget_problems(root)
    for rel in REQUIRED:
        found.extend(_section_problems(root, rel))
    try:
        names = lib.project_files(root)
    except OSError as error:
        return found + [f"{STANDING}não consegui listar os arquivos pelo git: {error}."]
    for name in names:
        if _is_standing_doc(name) and (Path(root) / name).is_file():
            found.extend(document_problems(root, name))
    return found
