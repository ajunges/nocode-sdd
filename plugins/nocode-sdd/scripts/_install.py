# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Lista do kit e instalação nos projetos: o que o gerador copia e o que o carimbo registra.

Módulo importado pelos scripts do plugin; não é executável. Só biblioteca padrão.
"""
import json
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
KIT = PLUGIN / "kit"

# O módulo do carimbo mora no kit; sem isto o Python deixaria um __pycache__ no plugin.
sys.dont_write_bytecode = True
sys.path.insert(0, str(KIT / "checks"))
import _kit  # noqa: E402
import _lib  # noqa: E402

# (origem no kit, destino no projeto, modo, classe). A classe "kit" é cópia pura: o
# carimbo guarda o hash e o `verify` cobra que nada mude. A "modelo" passa a ser do
# projeto depois de gerada. Lista explícita: um arquivo novo do kit só é copiado
# depois de entrar aqui, e um teste confere que nenhum ficou de fora.
KIT_FILES = [
    ("checks/_kit.py", "scripts/checks/_kit.py", 0o644, "kit"),
    ("checks/_lib.py", "scripts/checks/_lib.py", 0o644, "kit"),
    ("checks/_scan.py", "scripts/checks/_scan.py", 0o644, "kit"),
    ("checks/_profile.py", "scripts/checks/_profile.py", 0o644, "kit"),
    ("checks/_docs.py", "scripts/checks/_docs.py", 0o644, "kit"),
    ("checks/_runtime.py", "scripts/checks/_runtime.py", 0o644, "kit"),
    ("checks/_packages.py", "scripts/checks/_packages.py", 0o644, "kit"),
    ("checks/_verify.py", "scripts/checks/_verify.py", 0o644, "kit"),
    ("checks/protocol.md", "scripts/checks/protocol.md", 0o644, "kit"),
    ("checks/questions.toml", "scripts/checks/questions.toml", 0o644, "kit"),
    ("checks/rules.toml", "scripts/checks/rules.toml", 0o644, "kit"),
    ("checks/guard", "scripts/checks/guard", 0o755, "kit"),
    ("checks/pretool", "scripts/checks/pretool", 0o755, "kit"),
    ("checks/stop", "scripts/checks/stop", 0o755, "kit"),
    ("checks/start", "scripts/checks/start", 0o755, "kit"),
    ("checks/loaded", "scripts/checks/loaded", 0o755, "kit"),
    ("checks/approve", "scripts/checks/approve", 0o755, "kit"),
    ("checks/freeze", "scripts/checks/freeze", 0o755, "kit"),
    ("checks/archive", "scripts/checks/archive", 0o755, "kit"),
    ("checks/verify", "scripts/checks/verify", 0o755, "kit"),
    ("checks/profile", "scripts/checks/profile", 0o755, "kit"),
    ("checks/precommit", "scripts/checks/precommit", 0o755, "kit"),
    ("commands/status", "scripts/status", 0o755, "kit"),
    ("githooks/pre-commit", ".githooks/pre-commit", 0o755, "kit"),
    ("workflows/secrets.yml", ".github/workflows/secrets.yml", 0o644, "kit"),
    ("commands/check", "scripts/check", 0o755, "modelo"),
    ("commands/test", "scripts/test", 0o755, "modelo"),
    ("commands/accept", "scripts/accept", 0o755, "modelo"),
    ("commands/build", "scripts/build", 0o755, "modelo"),
    ("templates/AGENTS.md", "AGENTS.md", 0o644, "modelo"),
    ("templates/CLAUDE.md", "CLAUDE.md", 0o644, "modelo"),
    ("templates/README.md", "README.md", 0o644, "modelo"),
    ("templates/product.md", "docs/product.md", 0o644, "modelo"),
    ("templates/settings.json", ".claude/settings.json", 0o644, "modelo"),
    ("templates/gitignore", ".gitignore", 0o644, "modelo"),
    ("templates/env.example", ".env.example", 0o644, "modelo"),
    ("templates/pr.yml", ".github/workflows/pr.yml", 0o644, "modelo"),
]


def plugin_version():
    return json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def wiring():
    """O objeto `hooks` do modelo `settings.json`."""
    return json.loads((KIT / "templates" / "settings.json").read_text(encoding="utf-8"))["hooks"]


def expected_stamp():
    """O carimbo de um projeto com o kit desta versão do plugin."""
    kit_files = [(source, dest, mode) for source, dest, mode, kind in KIT_FILES if kind == "kit"]
    return _kit.render_stamp(
        plugin_version(),
        {dest: _lib.sha256_of(KIT / source) for source, dest, _ in kit_files},
        [dest for _, dest, mode in kit_files if mode & 0o111],
        wiring(),
    )


def write_file(path, content, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    path.chmod(mode)


def install_kit(target):
    """Instala o mínimo para o `verify` conferir: o kit, o `settings.json`, o `AGENTS.md` e o carimbo."""
    target = Path(target)
    for source, dest, mode, kind in KIT_FILES:
        if kind == "kit" or dest == ".claude/settings.json":
            write_file(target / dest, (KIT / source).read_bytes(), mode)
    write_file(target / "AGENTS.md", f"# Projeto\n\n{_kit.IMPORT_LINE}\n".encode("utf-8"), 0o644)
    write_file(target / _kit.STAMP, expected_stamp().encode("utf-8"), 0o644)
