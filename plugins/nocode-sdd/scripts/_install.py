# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Lista do kit e instalação nos projetos: o que o gerador copia e o que o carimbo registra.

Módulo importado pelos scripts do plugin; não é executável. Só biblioteca padrão.
"""
import copy
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path, PurePosixPath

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


# --- Atualização de um projeto que já existe -------------------------------------------------

PROTOCOL_MARKER = "Este projeto usa o NoCode SDD"

# Hash do texto do kit (da linha do marcador ao fim, sem espaço no fim das linhas nem linhas vazias no
# fim) de cada versão do modelo `AGENTS.md` publicada antes de o protocolo ir para arquivo próprio.
# Tirados do histórico do repositório: um `AGENTS.md` com um desses textos nunca foi alterado pelo projeto
# depois da marca, e o protocolo pode sair dele sem perda.
OLD_PROTOCOLS = frozenset({
    "3d0fa8b8ae7d46e5714f6b9436a9a29ffa2567bbf943f8fc3cb5ab86e9a0bbe6",
    "ce6b476b2694887b732cc19ab107ce1a9e2f4199b183528e87c3ad1c5de54f2c",
    "155984c79d21f1b440a4fdaf9603815636fabcc7d8633080af8e2238a853a786",
    "ae204db747e0bac30696976eb9a0383f7c0db57bf8b49ac3f848d9ff8e8f18be",
})


class UpdateError(Exception):
    """Problema que a pessoa resolve (arquivo do projeto ilegível); a frase já diz o que fazer."""


def _marker_offset(text):
    """Posição em que começa a linha do marcador, ou None."""
    offset = 0
    for line in text.splitlines(keepends=True):
        if line.startswith(PROTOCOL_MARKER):
            return offset
        offset += len(line)
    return None


def _protocol_hash(text):
    offset = _marker_offset(text)
    if offset is None:
        return None
    lines = [line.rstrip() for line in text[offset:].splitlines()]
    while lines and not lines[-1]:
        lines.pop()
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def _template_tail():
    template = (KIT / "templates" / _kit.AGENTS).read_text(encoding="utf-8")
    return template[_marker_offset(template):]


def agents_state(text):
    """`em-dia` (importa o protocolo), `migrar` (texto antigo do kit, intacto) ou `ajuste` (o resto)."""
    if _kit.imports_protocol(text):
        return "em-dia"
    return "migrar" if _protocol_hash(text) in OLD_PROTOCOLS else "ajuste"


def migrated_agents(text):
    """O que vem antes do marcador, seguido do fim do modelo novo."""
    offset = _marker_offset(text)
    if offset is None:
        raise UpdateError(f"O {_kit.AGENTS} não traz a linha que começa por \"{PROTOCOL_MARKER}\".")
    return text[:offset] + _template_tail()


def agents_snippet():
    """O parágrafo e a linha de importação do modelo novo."""
    return _template_tail().split("\n## ", 1)[0].rstrip() + "\n"


def _read_settings(root):
    path = Path(root) / _kit.SETTINGS
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise UpdateError(f"Não consegui ler {_kit.SETTINGS}: {error}. Corrija o arquivo ou restaure-o "
                          "pelo git e rode de novo; nada foi gravado.")
    hooks = data.get("hooks", {}) if isinstance(data, dict) else None
    if hooks is None or not isinstance(hooks, dict) or not all(isinstance(v, list) for v in hooks.values()):
        raise UpdateError(f"O {_kit.SETTINGS} não tem o formato esperado (um objeto, com `hooks` em listas por "
                          "evento). Corrija o arquivo ou restaure-o pelo git e rode de novo; nada foi gravado.")
    return data


def _group_has_command(group, commands):
    return (isinstance(group, dict) and isinstance(group.get("hooks"), list)
            and any(isinstance(hook, dict) and hook.get("command") in commands for hook in group["hooks"]))


def _fuse(settings):
    """(settings com as ligações do kit, o que foi acrescentado ou trocado)."""
    merged = copy.deepcopy(settings)
    changes = []
    for event, groups in wiring().items():
        present = merged.setdefault("hooks", {}).setdefault(event, [])
        for group in groups:
            commands = {hook["command"] for hook in group["hooks"]}
            indexes = [i for i, other in enumerate(present) if _group_has_command(other, commands)]
            if not indexes:
                present.append(copy.deepcopy(group))
                changes.append({"evento": event, "acao": "acrescentar", "grupo": group})
                continue
            if len(indexes) == 1 and present[indexes[0]] == group:
                continue
            # Fica um só grupo com o comando: o do kit, na posição do primeiro. O que o projeto pôs nesses
            # grupos e não é do kit fica, num grupo à parte com o `matcher` antigo.
            rebuilt = []
            for i, other in enumerate(present):
                if i not in indexes:
                    rebuilt.append(other)
                    continue
                if i == indexes[0]:
                    rebuilt.append(copy.deepcopy(group))
                others = [hook for hook in other["hooks"]
                          if not (isinstance(hook, dict) and hook.get("command") in commands)]
                if others:
                    rebuilt.append({**other, "hooks": others})
            present[:] = rebuilt
            changes.append({"evento": event, "acao": "trocar", "grupo": group})
    return merged, changes


def merged_settings(root):
    """O `.claude/settings.json` do projeto com as ligações do kit, pronto para gravar."""
    return json.dumps(_fuse(_read_settings(root))[0], indent=2, ensure_ascii=False) + "\n"


def _version_key(text):
    return tuple(int(part) for part in text.split("."))


def novelties(current):
    """Os textos das versões depois de `current` (todos, se for None) até a versão do plugin."""
    data = tomllib.loads((KIT / "novidades.toml").read_text(encoding="utf-8"))
    try:
        floor = _version_key(current) if current else None
    except ValueError:
        floor = None
    ceiling = _version_key(plugin_version())
    return [item["texto"].strip() for item in data["versao"]
            if _version_key(item["numero"]) <= ceiling and (floor is None or _version_key(item["numero"]) > floor)]


def _inside(root, path):
    return Path(path).resolve().is_relative_to(Path(root).resolve())


def _check_inside(root, rel):
    """Recusa, com a frase pronta, um destino que sai da pasta do projeto por link simbólico."""
    if not _inside(root, Path(root) / rel):
        raise UpdateError(f"{rel} é, ou passa por, um link simbólico que aponta para fora do projeto. "
                          "Troque-o por um arquivo comum ou apague-o e rode de novo; nada foi gravado.")


def _removable(root, rel):
    """Caminho do carimbo que o kit pode apagar: relativo, na forma normal, sem `..`, dentro das pastas do kit,
    que não seja o próprio carimbo nem destino de classe `modelo` (esses passam a ser do projeto), sem link
    simbólico. O carimbo vem do projeto e não é confiável."""
    parts = PurePosixPath(rel).parts
    if not parts or rel.startswith(("/", "\\")) or ".." in parts or "\\" in rel or "\0" in rel:
        return False
    if PurePosixPath(rel).as_posix() != rel or rel == _kit.STAMP:
        return False
    if rel in {dest for _, dest, _, kind in KIT_FILES if kind == "modelo"}:
        return False
    if not any(rel.startswith(folder + "/") for folder in _kit.KIT_DIRS):
        return False
    path = Path(root) / rel
    return not path.is_symlink() and _inside(root, path)


def _exec(mode):
    return bool(mode & 0o111)


def _read_text(root, rel):
    """O texto do arquivo do projeto, ou None se não existe; ilegível vira `UpdateError` com o nome dele."""
    path = Path(root) / rel
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise UpdateError(f"Não consegui ler {rel}: {error}. Corrija o arquivo ou restaure-o pelo git e rode "
                          "de novo; nada foi gravado.")


def _missing_ignore_lines(root):
    text = _read_text(root, ".gitignore")
    have = {line.strip() for line in text.splitlines()} if text is not None else set()
    template = (KIT / "templates" / "gitignore").read_text(encoding="utf-8")
    return [line for line in template.splitlines()
            if line.strip() and not line.startswith("#") and line.strip() not in have]


def check_version(root):
    """Recusa o projeto cujo kit é mais novo que o do plugin instalado (versões comparadas número a número)."""
    try:
        stamp = _kit.load_stamp(root)
    except _kit.KitError:
        return
    de, para = stamp["versao"], plugin_version()
    if all(re.fullmatch(r"\d+\.\d+\.\d+", version) for version in (de, para)) and _version_key(de) > _version_key(para):
        raise UpdateError(f"Este projeto já está no kit da versão {de}, mais nova que a do NoCode SDD instalado "
                          f"({para}). Atualize o plugin antes de atualizar o projeto.")


def plan(root):
    """O que levar o kit desta versão a um projeto que já existe mudaria; não grava nada."""
    root = Path(root)
    _read_text(root, _kit.STAMP)  # um carimbo ilegível é erro, não "sem carimbo"
    check_version(root)
    try:
        stamp = _kit.load_stamp(root)
    except _kit.KitError:
        stamp = None
    old = stamp["arquivos"] if stamp else {}
    kit = {dest: (source, mode) for source, dest, mode, kind in KIT_FILES if kind == "kit"}
    for rel in [*kit, _kit.STAMP, ".gitignore", _kit.AGENTS]:
        _check_inside(root, rel)
    novos, mudam, alterados = [], [], []
    for dest in sorted(kit):
        source, mode = kit[dest]
        path = root / dest
        if not path.is_file():
            novos.append(dest)
            continue
        current = _lib.sha256_of(path)
        same_content = current == _lib.sha256_of(KIT / source)
        if same_content and _exec(path.stat().st_mode) == _exec(mode):
            continue
        mudam.append(dest)
        if not same_content and (stamp is None or current != old.get(dest)):
            alterados.append(dest)
    outgoing = [dest for dest in old if dest not in kit]
    saem = sorted(dest for dest in outgoing if _removable(root, dest) and (root / dest).is_file())
    ignorados = sorted(dest for dest in outgoing if not _removable(root, dest))
    alterados += [dest for dest in saem if _lib.sha256_of(root / dest) != old[dest]]
    estranhos = [rel for rel, _ in _kit.foreign_files(root, set(old) | set(kit))]
    ligacoes = _fuse(_read_settings(root))[1]
    gitignore = _missing_ignore_lines(root)
    state = agents_state(_read_text(root, _kit.AGENTS) or "")
    carimbo_path = root / _kit.STAMP
    try:
        carimbo = carimbo_path.read_text(encoding="utf-8") != expected_stamp()
    except (OSError, UnicodeDecodeError):
        carimbo = True
    agents = None if state == "em-dia" else state
    return {
        "de": stamp["versao"] if stamp else None,
        "para": plugin_version(),
        "novidades": novelties(stamp["versao"] if stamp else None),
        "novos": novos, "mudam": mudam, "saem": saem, "ignorados": ignorados, "alterados_a_mao": alterados,
        "estranhos": estranhos, "ligacoes": ligacoes, "gitignore": gitignore,
        "agents": agents, "carimbo": carimbo,
        # Os estranhos ficam como estão: não são mudança.
        "nada": not (novos or mudam or saem or ligacoes or gitignore or agents or carimbo),
    }


def apply(root):
    """Aplica o plano e o devolve. Não toca no `settings.json`, em `AGENTS.md` alterado nem nos estranhos."""
    root = Path(root)
    result = plan(root)  # um settings.json ilegível levanta aqui, antes de qualquer gravação
    kit = {dest: (source, mode) for source, dest, mode, kind in KIT_FILES if kind == "kit"}
    for dest in result["novos"] + result["mudam"]:
        source, mode = kit[dest]
        write_file(root / dest, (KIT / source).read_bytes(), mode)
    for dest in result["saem"]:
        (root / dest).unlink()
    if result["gitignore"]:
        path = root / ".gitignore"
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        if text and not text.endswith("\n"):
            text += "\n"
        path.write_text(text + "\n".join(result["gitignore"]) + "\n", encoding="utf-8")
    if result["agents"] == "migrar":
        path = root / _kit.AGENTS
        path.write_text(migrated_agents(path.read_text(encoding="utf-8")), encoding="utf-8")
    if result["carimbo"]:
        write_file(root / _kit.STAMP, expected_stamp().encode("utf-8"), 0o644)
    return result
