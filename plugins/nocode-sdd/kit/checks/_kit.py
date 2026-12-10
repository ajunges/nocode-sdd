# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Carimbo do kit e regra K-05 (kit íntegro).

Módulo importado pelo `verify` e pelo gerador; não é executável. Só biblioteca padrão.
O carimbo (scripts/checks/KIT.toml) guarda a versão do kit, o hash de cada arquivo
copiado sem alteração, os que são executáveis e as ligações dos hooks.
"""
import json
import sys
import tomllib
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _lib as lib  # noqa: E402

STAMP = "scripts/checks/KIT.toml"
PROTOCOL = "scripts/checks/protocol.md"
IMPORT_LINE = "@scripts/checks/protocol.md"
KIT_DIRS = ("scripts/checks", ".githooks")
SETTINGS = ".claude/settings.json"
AGENTS = "AGENTS.md"
PREFIX = "K-05 (kit íntegro): "
UPDATE = "Rode `/nocode-sdd:update`."
RESTORE = "Restaure-o pelo git ou rode `/nocode-sdd:update`."
_IGNORED = {".DS_Store"}


class KitError(Exception):
    pass


def _quote(text):
    return json.dumps(text, ensure_ascii=False)


def render_stamp(version, files, executables, wiring):
    """Texto do carimbo, sempre na mesma forma: chaves e caminhos em ordem."""
    wiring_json = json.dumps(wiring, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    if "'" in wiring_json:
        raise KitError("As ligações dos hooks não podem conter aspas simples.")
    lines = [
        "# SPDX-License-Identifier: MIT",
        "# Copyright (c) 2026 André Junges",
        "# Carimbo do kit. Gravado pelo /nocode-sdd:setup e pelo /nocode-sdd:update; não edite à mão.",
        f"versao = {_quote(version)}",
        f"executaveis = [{', '.join(_quote(p) for p in sorted(executables))}]",
        f"ligacoes = '{wiring_json}'",
        "",
        "[arquivos]",
    ]
    # Caminho ao lado de hash parece chave ao gitleaks quando o nome traz "secret", "token" ou "key"
    # (o `secrets.yml` do kit já basta): a marca, comentário para o TOML, evita o falso alarme no
    # commit e no CI de toda atualização.
    lines.extend(f"{_quote(path)} = {_quote(files[path])}  # gitleaks:allow" for path in sorted(files))
    return "\n".join(lines) + "\n"


def _valid_wiring(wiring):
    """`ligacoes` é um dicionário de listas de grupos; cada grupo traz uma lista de hooks com `command` em texto."""
    return isinstance(wiring, dict) and all(
        isinstance(groups, list) and all(
            isinstance(group, dict) and isinstance(group.get("hooks"), list) and all(
                isinstance(hook, dict) and isinstance(hook.get("command"), str) for hook in group["hooks"])
            for group in groups)
        for groups in wiring.values())


def load_stamp(root):
    """O carimbo do projeto como dicionário (`versao`, `arquivos`, `executaveis`, `ligacoes`)."""
    path = Path(root) / STAMP
    if not path.is_file():
        raise KitError(f"O carimbo do kit ({STAMP}) não existe. {UPDATE}")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        wiring = json.loads(data["ligacoes"])
        files, executables, version = data["arquivos"], data["executaveis"], data["versao"]
        valid = (
            isinstance(version, str) and _valid_wiring(wiring)
            and isinstance(files, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in files.items())
            and isinstance(executables, list) and all(isinstance(p, str) for p in executables)
        )
    except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError) as error:
        raise KitError(f"Não consegui ler o carimbo do kit ({STAMP}): {error}. {UPDATE}")
    if not valid:
        raise KitError(f"O carimbo do kit ({STAMP}) não tem o formato esperado. {UPDATE}")
    return {"versao": version, "arquivos": files, "executaveis": executables, "ligacoes": wiring}


def imports_protocol(text):
    """Alguma linha, fora de bloco de código cercado, é exatamente a linha que importa o protocolo."""
    fence = None
    for line in text.splitlines():
        stripped = line.strip()
        marker = stripped[:3] if stripped[:3] in ("```", "~~~") else None
        if fence:
            if marker == fence:
                fence = None
        elif marker:
            fence = marker
        elif stripped == IMPORT_LINE:
            return True
    return False


def _has_hook(groups, matcher, hook):
    """Algum grupo de `groups` com o mesmo `matcher` traz um hook de mesmo `type` e `command`."""
    for group in groups:
        if not isinstance(group, dict) or group.get("matcher") != matcher or not isinstance(group.get("hooks"), list):
            continue
        for item in group["hooks"]:
            if (isinstance(item, dict) and item.get("type") == hook.get("type")
                    and item.get("command") == hook.get("command")):
                return True
    return False


def missing_wiring(settings, wiring):
    """(evento, comando) de cada hook do carimbo que não está no evento de `settings`.

    Confere presença, não igualdade: o mesmo `matcher` e um hook de mesmo `type` e `command`.
    Campos a mais, hooks a mais no grupo e grupos a mais não contam.
    """
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    hooks = hooks if isinstance(hooks, dict) else {}
    missing = []
    for event in sorted(wiring):
        present = hooks.get(event)
        present = present if isinstance(present, list) else []
        for group in wiring[event]:
            for hook in group["hooks"]:
                if not _has_hook(present, group.get("matcher"), hook):
                    missing.append((event, hook["command"]))
    return missing


def foreign_files(root, known):
    """(caminho, pasta) de cada arquivo das pastas do kit que não está em `known` nem é o carimbo."""
    found = []
    for folder in KIT_DIRS:
        base = Path(root) / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            rel = path.relative_to(root).as_posix()
            if (not path.is_file() or path.name in _IGNORED or path.name.startswith("._")
                    or "__pycache__" in path.parts or rel in known or rel == STAMP):
                continue
            found.append((rel, folder))
    return found


def _file_problems(root, stamp):
    found = []
    for name, expected in sorted(stamp["arquivos"].items()):
        path = root / name
        if not path.is_file():
            found.append(f"{name} não existe. {RESTORE}")
            continue
        try:
            changed = lib.sha256_of(path) != expected
        except OSError as error:
            found.append(f"não consegui ler {name}: {error}. {UPDATE}")
            continue
        if changed:
            found.append(f"{name} foi alterado em relação ao kit {stamp['versao']}. {RESTORE}")
    for name in sorted(stamp["executaveis"]):
        path = root / name
        if path.is_file() and not path.stat().st_mode & 0o111:
            found.append(f"{name} perdeu a permissão de execução. Rode `chmod +x {name}`.")
    for rel, folder in foreign_files(root, set(stamp["arquivos"])):
        found.append(f"{rel} não faz parte do kit {stamp['versao']}. "
                     f"Se é do kit, {UPDATE[0].lower() + UPDATE[1:]} Se é seu, mova-o para fora de {folder}/.")
    return found


def settings_problems(root, wiring):
    path = root / SETTINGS
    if not path.is_file():
        return [f"{SETTINGS} não existe. Restaure-o pelo git."]
    try:
        settings = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        return [f"não consegui ler {SETTINGS}: {error}. Restaure-o pelo git."]
    if not isinstance(settings, dict):
        return [f"{SETTINGS} não é um objeto JSON. Restaure-o pelo git."]
    return [f"{SETTINGS} perdeu a ligação do evento {event} ({command}). "
            f"Acrescente de volta, ao evento {event}, o hook `{command}`."
            for event, command in missing_wiring(settings, wiring)]


def _agents_problems(root):
    path = root / AGENTS
    if not path.is_file():
        return [f"{AGENTS} não existe. Restaure-o pelo git."]
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return [f"não consegui ler {AGENTS}: {error}."]
    if imports_protocol(text):
        return []
    return [f"{AGENTS} não importa o protocolo do projeto. Acrescente a linha `{IMPORT_LINE}`, "
            "sozinha numa linha, fora de bloco de código."]


def problems(root):
    """Problemas de integridade do kit; cada frase começa por `K-05 (kit íntegro):`."""
    root = Path(root)
    try:
        stamp = load_stamp(root)
    except KitError as error:
        return [PREFIX + str(error)]
    found = _file_problems(root, stamp) + settings_problems(root, stamp["ligacoes"]) + _agents_problems(root)
    return [PREFIX + problem for problem in found]
