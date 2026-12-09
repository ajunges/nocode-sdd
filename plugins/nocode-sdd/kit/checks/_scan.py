# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Varredura de segredos (F-base-1) e de texto oculto (K-04).

Módulo importado pelo `verify` e pelo `pretool`; não é executável. Só biblioteca padrão.
Não lê o git nem o disco: recebe `(caminho, conteúdo em bytes)`. Quem chama decide de
onde vem o conteúdo (o disco, no `verify`; o índice do git, no hook de commit).
"""
import fnmatch
import re
import unicodedata
from collections.abc import Iterable

SECRET_NAMES = (".env", ".env.*", "*.pem", "*.key")
SECRET_EXCEPTIONS = (".env.example", ".env.sample", ".env.template")

# O nome e a expressão de cada formato de segredo. Sem lookbehind, um identificador que
# termina como o prefixo (`task_ghp_...`) também casaria; com ele, só o valor solto casa.
SECRET_FORMATS = (
    ("chave privada", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----")),
    ("AWS", re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Za-z0-9])")),
    ("GitHub", re.compile(
        r"(?<![A-Za-z0-9_])(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})")),
    ("Anthropic", re.compile(r"(?<![A-Za-z0-9_-])sk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI", re.compile(
        r"(?<![A-Za-z0-9_-])(?:sk-(?:proj|svcacct|admin)-[A-Za-z0-9_-]{20,}"
        r"|sk-[A-Za-z0-9]{20}T3BlbkFJ[A-Za-z0-9]{20})")),
    ("Stripe", re.compile(r"(?<![A-Za-z0-9_])[sr]k_live_[A-Za-z0-9]{16,}")),
    ("Slack", re.compile(r"(?<![A-Za-z0-9])xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("Google", re.compile(r"(?<![A-Za-z0-9_-])AIza[0-9A-Za-z_-]{35}(?![0-9A-Za-z_-])")),
)
ALLOW_MARK = "gitleaks:allow"

MAX_BYTES = 1_000_000
BINARY_PROBE = 8_000

# Arquivos de instrução (D5): os de regras do `pretool`, os de outras ferramentas e os
# `.md` da raiz, de docs/ e das mudanças abertas. Padrão com `/**` casa tudo abaixo.
_INSTRUCTION_PATTERNS = (
    "AGENTS.md", "CLAUDE.md", ".claude/**", ".githooks/**", "scripts/**", ".github/**",
    "docs/product.md", "docs/profile.toml", "components.toml",
    ".cursor/**", ".codex/**", ".gemini/**", ".mcp.json",
)
_INSTRUCTION_NAMES = ("agents.md", "claude.md", "skill.md")
_MARKDOWN_AREAS = ("docs", "changes")


def is_secret(name: str) -> bool:
    """Diz se o nome de arquivo é de segredos (vale o último componente do caminho)."""
    name = name.strip().strip("'\"").replace("\\", "/").rsplit("/", 1)[-1].lower()
    if name in SECRET_EXCEPTIONS:
        return False
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in SECRET_NAMES)


def secrets(text: str) -> list[tuple[int, str]]:
    """Linha (a partir de 1) e nome do formato de cada segredo; linha com o marcador não conta."""
    found = []
    for number, line in enumerate(text.split("\n"), start=1):
        if ALLOW_MARK in line:
            continue
        for name, pattern in SECRET_FORMATS:
            if pattern.search(line):
                found.append((number, name))
    return found


def _is_hidden(char: str, before: str, first: bool) -> bool:
    code = ord(char)
    if char == "\ufeff" and first:
        return False
    if char in "\t\n\r":
        return False
    if char in "\ufe0f\u200d" and (before == "\ufe0f" or unicodedata.category(before).startswith("S")):
        return False
    if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF or 0x180B <= code <= 0x180D:
        return True
    return unicodedata.category(char) in ("Cf", "Co", "Cn", "Cc")


def hidden(text: str) -> list[tuple[int, int, str]]:
    """Linha, coluna (a partir de 1) e nome de cada caractere invisível."""
    found = []
    line = column = 1
    before = ""
    for index, char in enumerate(text):
        if char == "\n":
            line, column, before = line + 1, 1, ""
            continue
        if _is_hidden(char, before, index == 0):
            name = unicodedata.name(char, "") or "sem nome"
            found.append((line, column, f"U+{ord(char):04X} {name}"))
        before = char
        column += 1
    return found


def _matches(pattern: str, parts: tuple[str, ...]) -> bool:
    names = tuple(pattern.casefold().removesuffix("/**").split("/"))
    if pattern.endswith("/**"):
        return len(parts) > len(names) and parts[:len(names)] == names
    return parts == names


def is_instruction(rel: str) -> bool:
    """Diz se o arquivo é de instrução para o agente (D5). Nada em `changes/archive/`."""
    parts = tuple(part.casefold() for part in rel.replace("\\", "/").split("/"))
    if parts[:2] == ("changes", "archive"):
        return False
    if parts[-1] in _INSTRUCTION_NAMES:
        return True
    if any(_matches(pattern, parts) for pattern in _INSTRUCTION_PATTERNS):
        return True
    if parts[-1].endswith(".md"):
        return len(parts) == 1 or parts[0] in _MARKDOWN_AREAS
    return False


def problems(files: Iterable[tuple[str, bytes]]) -> list[str]:
    """Um problema por achado, na forma `<ID> (<nome>): <o que houve>. <o que fazer>.`"""
    found = []
    for rel, content in files:
        if is_secret(rel):
            found.append(
                f"F-base-1 (segredos fora do código): {rel} é um arquivo de segredos e está no git. "
                "Tire-o do git e deixe-o no .gitignore.")
            continue
        if len(content) > MAX_BYTES or b"\0" in content[:BINARY_PROBE]:
            continue
        instruction = is_instruction(rel)
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            if instruction:
                found.append(f"K-04 (sem texto oculto): {rel} não é texto UTF-8.")
                continue
            text = content.decode("utf-8", errors="replace")
        for line, name in secrets(text):
            found.append(
                f"F-base-1 (segredos fora do código): {rel}:{line} parece trazer um segredo ({name}). "
                "Tire o valor do arquivo e use uma variável de ambiente; se o valor é real, "
                "ele precisa ser trocado.")
        if instruction:
            for line, column, name in hidden(text):
                found.append(
                    f"K-04 (sem texto oculto): {rel}:{line}:{column} traz um caractere invisível "
                    f"({name}). Remova-o.")
    return found
