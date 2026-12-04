# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Base compartilhada dos scripts de verificação do kit.

Módulo importado pelos outros scripts de `scripts/checks/`; não é executável.
Só biblioteca padrão.
"""
import hashlib
import os
import re
import subprocess
from pathlib import Path

_CHANGE_BRANCH = re.compile(r"^change/(\d{4}-[a-z0-9][a-z0-9-]*)$")
_ARCHIVE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}-(.+)$")


def _git(folder, *args):
    """Roda git em `folder`; devolve a saída sem quebra de linha, ou None se falhar."""
    result = subprocess.run(
        ["git", "-C", str(folder), *args], capture_output=True, text=True,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def copy_root(path):
    """Raiz da cópia do repositório que contém `path`, ou None fora de um repositório.

    `path` pode ainda não existir: sobe até a primeira pasta existente.
    """
    folder = Path(path).resolve()
    while not folder.is_dir():
        if folder.parent == folder:
            return None
        folder = folder.parent
    top = _git(folder, "rev-parse", "--show-toplevel")
    return Path(top).resolve() if top else None


def current_branch(root):
    """Branch atual; com HEAD destacado, GITHUB_HEAD_REF (CI) se definido; senão None."""
    branch = _git(root, "symbolic-ref", "--short", "-q", "HEAD")
    if branch:
        return branch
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
