# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Lista do kit e instalação nos projetos: o que o gerador copia e o que o carimbo registra.

Módulo importado pelos scripts do plugin; não é executável. Só biblioteca padrão.
"""
import copy
import hashlib
import json
import re
import subprocess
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


def expected_stamp(version=None):
    """O carimbo de um projeto com o kit desta versão do plugin; `version` troca só a linha da versão."""
    kit_files = [(source, dest, mode) for source, dest, mode, kind in KIT_FILES if kind == "kit"]
    return _kit.render_stamp(
        version if version is not None else plugin_version(),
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


# Hash do conteúdo de cada arquivo de `scripts/checks/` do kit em cada commit da `main` até a 0.2.8 (54dc18d),
# a última versão sem carimbo, tirados de `git log --first-parent` sobre `plugins/nocode-sdd/kit/checks/`
# (destino no projeto -> hashes). Serve para um projeto sem carimbo: um arquivo cujo hash está aqui é um
# arquivo do kit de alguma versão antiga, não uma alteração do projeto. É uma tabela histórica: não cresce,
# porque a partir da 0.2.9 o carimbo guarda os hashes de cada projeto.
OLD_KIT_HASHES = {
    "scripts/checks/_lib.py": frozenset({
        "08d9c4b39e11bb794166620f5480864e14c960820008b30b63d6041c88f65f6a",
        "9b0fafea5a07ac4ab1ec6b14769ad26a1ba97c96a8012769a32dd75a60429ee8",
    }),
    "scripts/checks/_profile.py": frozenset({
        "5ad4942bd72da0af2ef64c75e90646a326e7b7c9db5e53c5f16b4ed4ea906ed6",
        "d8a0605b4918936301b1a4ac629bbff0ea0978fad686dfad94086691bd073531",
    }),
    "scripts/checks/approve": frozenset({
        "919764ab398030bfba26ca69e047386575da638e3434921e225bcf9287c6c8ae",
        "97792cf8c849f0ee641c07f5400ae507ccadf672c536ab389cdab40e6d213b15",
        "9a8e0b1700f0ffa29c1241be2432198322054ce251d769e1846076d8fcb9a90c",
    }),
    "scripts/checks/archive": frozenset({
        "9f25f690589599a5ba160ede9a9c1a29fc744abadfadf94b3ebae4e01af15b7d",
        "a89163cf505900127fda6fe918a1c2fa2724d3472cee07da5c0aa297f6d7f645",
    }),
    "scripts/checks/freeze": frozenset({
        "a51109cc27a6559eb5bf46c45d5d26031f224ebbd935ec23dcbc61e46625b87d",
        "df074c19e8fd5d336f68c7cb8777861ff6cf3b109a1771a0a55f202fd782ebb2",
    }),
    "scripts/checks/guard": frozenset({
        "061a74a7a654cba4424061709f49355b717644e80c24209413324518b9095a99",
        "c4974b49991b5c90e1810b4884009dc9280cc988760500d02828eaa756e83bd9",
        "da8da64151f31584674c82b3f0a55449d36c06a114ac12a3fc63ec0e2c2abc8a",
        "db6795cde724920887ee65b546b8f20786bff6d5ca106042c6fd28b51f7d4c42",
    }),
    "scripts/checks/pretool": frozenset({
        "0a43757949b304fc562084db21e8174596e722ed42cc5dd15b16b047baac7392",
        "77d2a66072006ff60ef03a293f79627d4f0ead71520d0c52eef984e41c22e55a",
        "ca40f9d9f63832b91529efa4ae99b4e3b0b2b8ee1c410714a78e68b1a2580312",
        "dd49dd128085a448646ff983f27def84d695ec2a40098c84e461513554a2b1ac",
        "dd720fbb0365a6a5d5d2f6b2ef2fef0839834738668477b482a7f9fc1f38a5cb",
    }),
    "scripts/checks/profile": frozenset({
        "290317aa6d91a282c05d5020a8e975f67b003a92d6248510399f62d674e0ed69",
        "d5f542182ef66641d77dbca9030c3fc54d7e8f65e328181bd78e5eb099f0743f",
    }),
    "scripts/checks/questions.toml": frozenset({
        "217ac84702755913f0e0718c32b7542a9c1a11eb2591366b9c709dff66405769",
        "8fae6347d9f42f2d83b48447d40562a17f03e40e4bac72c4eb49941e0c2abbc8",
    }),
    "scripts/checks/rules.toml": frozenset({
        "33260ecd78c83246a8a9d0ec7e00e0b5734b0d8f62ce22ff98256ad77044d1e6",
    }),
    "scripts/checks/start": frozenset({
        "59801a8dab44a969c968316046658b38bc12d8acc8a31776c2b672a3d7758e8d",
    }),
    "scripts/checks/stop": frozenset({
        "3397f4e36819345d407b6d176f50fcbaea41e4ce5d17e4746b1267a790da0e0c",
        "b10343eb5b4f0abd2fed6a45e1da9b468ed3b7fe2c6cdd740a0a64a738542f3d",
    }),
    "scripts/checks/verify": frozenset({
        "244cbf794d3b5b29fcdd92efd9e68309749c72b5780a2c849c869cd243276e31",
        "387ca760fb3a9c46a8b8c5eac7bba8e0b9bd5143066dfddf8d05f484a2c7ac28",
        "49a768e4c8cf6c049ffe1db93567a9766aa7eca58ad0a6b789ffaf3e676b908c",
        "99f20257273a96e261514f4dd16bf84d6d404f8407993ba505ea30556de39058",
    }),
}
OLD_KIT_HASHES = {dest: frozenset(hashes) for dest, hashes in OLD_KIT_HASHES.items()}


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
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as error:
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


def _is_version(text):
    return re.fullmatch(r"\d+\.\d+\.\d+", text) is not None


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


def _check_not_link(root, rel):
    """Recusa, com a frase pronta, o arquivo que é link simbólico ou está sob uma pasta que é: aponte para
    fora ou para dentro do projeto, o `kit-update` não lê nem grava através dele. A pasta do projeto em si
    não entra na conta. Só olha o caminho (`lstat`); não abre nada."""
    path = Path(root)
    for part in PurePosixPath(rel).parts:
        path = path / part
        if path.is_symlink():
            raise UpdateError(f"{rel} é, ou passa por, um link simbólico, e o kit-update não lê nem grava "
                              "através de link. Troque-o por um arquivo ou pasta comum e rode de novo; "
                              "nada foi gravado.")


def check_links(root):
    """Todo arquivo que o `kit-update` lê ou grava: os destinos do kit, o carimbo, o `.gitignore`, o
    `AGENTS.md` e o `.claude/settings.json`. Vale para os quatro subcomandos, antes de qualquer leitura."""
    kit = [dest for _, dest, _, kind in KIT_FILES if kind == "kit"]
    for rel in [*kit, _kit.STAMP, ".gitignore", _kit.AGENTS, _kit.SETTINGS]:
        _check_not_link(root, rel)


def _removable(root, rel):
    """Caminho do carimbo que o kit pode apagar: relativo, na forma normal, sem `..`, dentro das pastas do kit,
    que não seja o próprio carimbo nem destino de classe `modelo` (esses passam a ser do projeto), sem link
    simbólico em nenhum componente do caminho. O carimbo vem do projeto e não é confiável."""
    parts = PurePosixPath(rel).parts
    if not parts or rel.startswith(("/", "\\")) or ".." in parts or "\\" in rel or "\0" in rel:
        return False
    if PurePosixPath(rel).as_posix() != rel or rel == _kit.STAMP:
        return False
    if rel in {dest for _, dest, _, kind in KIT_FILES if kind == "modelo"}:
        return False
    # Disco que não diferencia maiúsculas (o padrão do macOS): `scripts/checks/GUARD` é o `guard` do kit.
    if rel.casefold() in {dest.casefold() for _, dest, _, _ in KIT_FILES} | {_kit.STAMP.casefold()}:
        return False
    if not any(rel.startswith(folder + "/") for folder in _kit.KIT_DIRS):
        return False
    path = Path(root)
    for part in parts:  # nenhum componente, nem pasta no meio do caminho, pode ser link simbólico
        path = path / part
        if path.is_symlink():
            return False
    return _inside(root, path)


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
    if all(_is_version(version) for version in (de, para)) and _version_key(de) > _version_key(para):
        raise UpdateError(f"Este projeto já está no kit da versão {de}, mais nova que a do NoCode SDD instalado "
                          f"({para}). Atualize o plugin antes de atualizar o projeto.")


def _hash(root, rel):
    """O hash do arquivo do projeto; ilegível vira `UpdateError` com o nome dele."""
    try:
        return _lib.sha256_of(Path(root) / rel)
    except OSError as error:
        raise UpdateError(f"Não consegui ler {rel}: {error}. Corrija o arquivo ou restaure-o pelo git e rode "
                          "de novo; nada foi gravado.")


def plan(root):
    """O que levar o kit desta versão a um projeto que já existe mudaria; não grava nada."""
    root = Path(root)
    check_links(root)
    _read_text(root, _kit.STAMP)  # um carimbo ilegível é erro, não "sem carimbo"
    check_version(root)
    try:
        stamp = _kit.load_stamp(root)
    except _kit.KitError:
        stamp = None
    old = stamp["arquivos"] if stamp else {}
    kit = {dest: (source, mode) for source, dest, mode, kind in KIT_FILES if kind == "kit"}
    novos, mudam, alterados = [], [], []
    for dest in sorted(kit):
        source, mode = kit[dest]
        path = root / dest
        if not path.is_file():
            novos.append(dest)
            continue
        current = _hash(root, dest)
        same_content = current == _lib.sha256_of(KIT / source)
        if same_content and _exec(path.stat().st_mode) == _exec(mode):
            continue
        mudam.append(dest)
        # Com carimbo, vale o hash que ele guarda; sem (0.2.0 a 0.2.8), os hashes das versões publicadas.
        known = {old.get(dest)} if stamp else OLD_KIT_HASHES.get(dest, frozenset())
        if not same_content and current not in known:
            alterados.append(dest)
    outgoing = [dest for dest in old if dest not in kit]
    saem = sorted(dest for dest in outgoing if _removable(root, dest) and (root / dest).is_file())
    ignorados = sorted(dest for dest in outgoing if not _removable(root, dest))
    alterados += [dest for dest in saem if _hash(root, dest) != old[dest]]
    estranhos = [rel for rel, _ in _kit.foreign_files(root, set(old) | set(kit))]
    ligacoes = _fuse(_read_settings(root))[1]
    gitignore = _missing_ignore_lines(root)
    state = agents_state(_read_text(root, _kit.AGENTS) or "")
    carimbo_path = root / _kit.STAMP
    # A versão do carimbo é a do plugin que gravou por último: só o conteúdo decide se há o que regravar.
    # Uma versão sem forma de versão não vale: conta como diferença e o carimbo é regravado.
    esperado = expected_stamp(stamp["versao"] if stamp and _is_version(stamp["versao"]) else None)
    try:
        carimbo = carimbo_path.read_text(encoding="utf-8") != esperado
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


def _branch(root):
    """O nome da branch atual da pasta, ou None (sem git, sem repositório ou HEAD solto)."""
    try:
        done = subprocess.run(["git", "-C", str(root), "symbolic-ref", "--short", "HEAD"],
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else None


def check_branch(root):
    """O `apply` só grava na cópia da atualização: uma branch que começa por `kit/`."""
    branch = _branch(root)
    if branch is None or not branch.startswith("kit/"):
        raise UpdateError("A atualização só é aplicada na cópia da atualização, numa branch que começa por "
                          "kit/. Nada foi gravado.")


def apply(root):
    """Aplica o plano e o devolve. Não toca no `settings.json`, em `AGENTS.md` alterado nem nos estranhos."""
    root = Path(root)
    check_branch(root)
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
