# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""As verificações do `verify`, sem imprimir nada.

Módulo importado pelo `verify` e pelo `scripts/status`; não é executável. Só biblioteca padrão.
`findings` devolve os problemas e os avisos que o `verify` daria numa cópia do projeto; quem
chama decide o que fazer com eles.
"""
import subprocess
import sys
from datetime import date
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _docs as docs  # noqa: E402
import _kit as kit  # noqa: E402
import _lib as lib  # noqa: E402
import _profile as prof  # noqa: E402
import _runtime as runtime  # noqa: E402
import _scan as scan  # noqa: E402

CHECK = "scripts/check"
VERIFY = "scripts/checks/verify"


def profile_problems(root, warnings):
    """O perfil (F-base-5) e a K-09; os avisos vão para `warnings`. Sem perfil válido, a K-09 não é avaliada."""
    if not (root / prof.PROFILE).exists():
        return [f"projeto: {prof.PROFILE} não existe. Restaure-o pelo git."]
    today = date.today()
    try:
        profile = prof.load(root)
    except prof.ProfileError as error:
        return [f"projeto: {error}"]
    found = prof.validate(profile, today)
    if found:
        return [f"projeto: {problem}" for problem in found]
    blocks, notices = prof.sensors(root, profile, today)
    warnings.extend(f"AVISO: {notice}" for notice in notices)
    return [f"projeto: {block}" for block in blocks]


def scan_problems(root):
    """F-base-1 (segredos) e K-04 (texto oculto) nos arquivos do projeto que existem no disco."""
    try:
        names = lib.project_files(root)
    except OSError as error:
        return [f"projeto: não consegui listar os arquivos pelo git: {error}."]
    problems = []

    def contents():
        for name in names:
            path = root / name
            if not path.is_file():
                continue
            try:
                # Um byte a mais que o limite basta para `scan` saber que o arquivo é grande.
                with path.open("rb") as handle:
                    yield name, handle.read(scan.MAX_BYTES + 1)
            except OSError as error:
                problems.append(f"projeto: não consegui ler {name}: {error}.")

    found = scan.problems(contents())
    problems.extend(f"projeto: {problem}" for problem in found)
    return problems


def findings(root, delivery=False):
    """(problemas, avisos) da cópia em `root`: uma linha por item, como o `verify` os imprime.

    Com `delivery`, vale também o que só a entrega exige (o `--entrega` do `verify`).
    """
    problems = []

    check = root / CHECK
    if not check.is_file():
        problems.append(f"projeto: {CHECK} não existe. Restaure-o pelo git.")
    else:
        try:
            calls_verify = VERIFY in check.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            problems.append(f"projeto: não consegui ler {CHECK}: {error}.")
        else:
            if not calls_verify:
                problems.append(f"projeto: {CHECK} não chama {VERIFY}. Restaure {CHECK} pelo git.")

    problems.extend(f"projeto: {problem}" for problem in kit.problems(root))
    problems.extend(scan_problems(root))
    problems.extend(f"projeto: {problem}" for problem in docs.problems(root))

    warnings = []
    problems.extend(profile_problems(root, warnings))

    # K-11: na máquina o agente não troca a versão instalada, então só avisa; no CI reprova.
    versions = runtime.findings(root, delivery)
    if delivery:
        problems.extend(f"projeto: {found}" for found in versions)
    else:
        warnings.extend(f"AVISO: {found}" for found in versions)

    records = {}  # id da mudança -> registros, ou None se ilegível
    for folder in lib.all_change_dirs(root):
        change_id = lib.change_id_of(folder)
        try:
            records[change_id] = lib.load_records(folder)
        except lib.ApprovalsError:
            records[change_id] = None
            problems.append(
                f"{change_id}: o registro de aprovações está ilegível. "
                f"Restaure {(folder / lib.APPROVALS).relative_to(root).as_posix()} pelo git."
            )
            continue
        for stage in lib.STAGES:
            record = lib.valid_record(records[change_id], stage)
            if not record:
                continue
            try:
                changed = lib.changed_files(root, folder, record)
            except OSError as error:
                problems.append(f"{change_id}: não consegui conferir os arquivos ({stage}): {error}.")
                continue
            for name in changed:
                problems.append(
                    f"{change_id}: {name} mudou depois de aprovado ({stage}). "
                    "Restaure o arquivo pelo git ou peça à pessoa que reabra a aprovação."
                )

    if delivery:
        for folder in lib.all_change_dirs(root):
            if folder.parent.name != "archive":
                problems.append(
                    f"{lib.change_id_of(folder)}: a mudança ainda não foi arquivada; "
                    "antes da entrega, rode scripts/checks/archive."
                )
        active = lib.active_change(root)
        if active:
            folder = lib.change_dir(root, active)
            if not folder:
                problems.append(f"{active}: a pasta da mudança não existe.")
            elif folder.parent.name == "archive" and records.get(active) is not None \
                    and not lib.valid_record(records[active], "gate2"):
                problems.append(f"{active}: o gate 2 não está aprovado.")

        frozen = {
            change_id: lib.valid_record(recs, "congelamento")
            for change_id, recs in records.items() if recs is not None
        }
        frozen = {change_id: rec for change_id, rec in frozen.items() if rec}
        if frozen:
            results = None
            report = root / lib.REPORT
            try:
                results = lib.junit_results(report)
            except (ET.ParseError, OSError):
                problems.append(f"projeto: o relatório dos testes de aceite ({lib.REPORT}) não existe ou não abre.")
            if results is not None:
                for change_id, record in frozen.items():
                    for criterion in record.get("criterios", []):
                        states = results.get(criterion, [])
                        if not states:
                            problems.append(f"{change_id}: {criterion} não tem nenhum teste no relatório.")
                        elif any(s != "passed" for s in states):
                            problems.append(f"{change_id}: {criterion} tem teste que não passou.")

        frozen_names = {
            name for rec in frozen.values() for name in rec["arquivos"]
            if name.startswith("tests/acceptance/")
        }
        listing = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard",
             "--", "tests/acceptance"], capture_output=True, text=True,
        )
        if listing.returncode != 0:
            problems.append("projeto: não consegui listar os arquivos de tests/acceptance pelo git.")
        else:
            for name in sorted(set(listing.stdout.split("\0")) - {""} - frozen_names):
                problems.append(
                    f"projeto: {name} não consta de nenhum congelamento. "
                    "Arquivo de teste de aceite só entra por uma mudança, antes do congelamento dela."
                )

    return problems, warnings
