# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Perfil do projeto: catálogo, validação do `docs/profile.toml`, componentes e veredito das regras.

Módulo importado pelos scripts de verificação do kit; não é executável.
Os dados do catálogo ficam em `questions.toml` e `rules.toml`, ao lado deste arquivo.
Quem escreve o perfil é o agente, com aprovação; este módulo só lê, avalia e calcula o texto
e a diferença de uma mudança (`apply`, `render`, `diff`).
Só biblioteca padrão.
"""
import sys

sys.dont_write_bytecode = True

import copy  # noqa: E402
import tomllib  # noqa: E402
from datetime import date, datetime  # noqa: E402
from functools import cache  # noqa: E402
from pathlib import Path  # noqa: E402

import _lib as lib  # noqa: E402

_HERE = Path(__file__).resolve().parent

# O valor de `bloqueia_em` das regras que bloqueiam no primeiro dado pessoal real.
REAL_DATA = "dado_real"


def _load(name):
    with open(_HERE / name, "rb") as f:
        return tomllib.load(f)


@cache
def catalog():
    """O catálogo lido dos dois arquivos de dados, uma vez por processo."""
    questions = _load("questions.toml")
    rules = _load("rules.toml")
    return {
        "perguntas": questions["pergunta"],
        "estagios": rules["estagio"],
        "componentes": rules["componente"],
        "gatilhos": rules["gatilho"],
        "regras": rules["regra"],
    }


# Não se chama STAGES porque `_lib.STAGES` já existe e fala dos gates.
PROJECT_STAGES = tuple(s["id"] for s in catalog()["estagios"])


def stage_name(stage_id):
    """O nome do estágio como aparece para a pessoa."""
    return next(s["nome"] for s in catalog()["estagios"] if s["id"] == stage_id)


def attribute_values():
    """Atributo -> valores aceitos, na ordem das opções."""
    return {q["atributo"]: tuple(o["valor"] for o in q["opcao"]) for q in catalog()["perguntas"]}


PROFILE = "docs/profile.toml"

_PROFILE_COMMAND = "/nocode-sdd:profile"
_REQUIRED_KEYS = ("versao_do_perfil", "estagio", "entrega", "dados_reais", "decidido_em", "atributos")
_OPTIONAL_KEYS = ("excecoes", "limitacoes")
_DELIVERIES = ("github", "local")
# Componentes cujas regras só se adiam enquanto não existe dado real (seção 01 do design).
_LEGAL_COMPONENTS = ("F-priv", "F-reg")


class ProfileError(Exception):
    """O perfil não pôde ser lido; a mensagem é a frase pronta para a pessoa."""


class ChangeError(Exception):
    """A mudança pedida não é aceita; a mensagem é a frase pronta para a pessoa."""


def _blank(attributes, entrega, day):
    return {
        "versao_do_perfil": 1,
        "estagio": PROJECT_STAGES[0],
        "entrega": entrega,
        "dados_reais": False,
        "decidido_em": day,
        "atributos": attributes,
    }


def new_profile(attributes, entrega, day):
    """Perfil em rascunho, sem dado real, exceções nem limitações."""
    attributes = dict(attributes)
    _reset_conditionals(attributes)
    return _blank(attributes, entrega, day)


def load(root):
    """Lê `docs/profile.toml` do projeto em `root`."""
    path = Path(root) / PROFILE
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        raise ProfileError(f"o arquivo {PROFILE} não existe. Peça à pessoa que rode {_PROFILE_COMMAND}.") from None
    except (tomllib.TOMLDecodeError, RecursionError) as e:
        line = getattr(e, "lineno", None)
        where = f" na linha {line}" if line else ""
        raise ProfileError(f"o arquivo {PROFILE} tem um erro de formato{where}. "
                           f"Peça à pessoa que rode {_PROFILE_COMMAND}.") from None
    except UnicodeDecodeError:
        raise ProfileError(f"o arquivo {PROFILE} não está em UTF-8. "
                           f"Peça à pessoa que rode {_PROFILE_COMMAND}.") from None
    except OSError:
        raise ProfileError(f"o arquivo {PROFILE} não pôde ser aberto. "
                           f"Peça à pessoa que rode {_PROFILE_COMMAND}.") from None


def _is_date(value):
    return isinstance(value, date) and not isinstance(value, datetime)


def _is_text(value):
    return isinstance(value, str) and bool(value.strip())


def _accepted(value, accepted):
    # Compara o tipo também, para que True não valha por 1 nem "sim" por True.
    return any(type(value) is type(a) and value == a for a in accepted)


def _quoted(values):
    return ", ".join(f'"{v}"' if isinstance(v, str) else str(v).lower() for v in values)


def _top_level_problems(profile):
    problems = [f"a chave {key} não é conhecida no perfil" for key in profile
                if key not in _REQUIRED_KEYS + _OPTIONAL_KEYS]
    versao = profile.get("versao_do_perfil")
    if "versao_do_perfil" in profile and not (type(versao) is int and versao == 1):
        problems.append("versao_do_perfil deve ser o número 1")
    estagio = profile.get("estagio")
    if "estagio" in profile and not _accepted(estagio, PROJECT_STAGES):
        problems.append(f"estagio deve ser um destes: {_quoted(PROJECT_STAGES)}")
    entrega = profile.get("entrega")
    if "entrega" in profile and not _accepted(entrega, _DELIVERIES):
        problems.append(f"entrega deve ser um destes: {_quoted(_DELIVERIES)}")
    if "dados_reais" in profile and not isinstance(profile["dados_reais"], bool):
        problems.append("dados_reais deve ser true ou false")
    if "decidido_em" in profile and not _is_date(profile["decidido_em"]):
        problems.append("decidido_em deve ser uma data no formato AAAA-MM-DD, sem aspas")
    return problems


def _missing_keys(profile):
    # Sem as respostas, a falta de dados_reais não é apontada: o perfil inteiro é refeito pelo comando.
    skipped = () if isinstance(profile.get("atributos"), dict) else ("dados_reais", "atributos")
    return [f"falta a chave {key} no perfil" for key in _REQUIRED_KEYS
            if key not in profile and key not in skipped]


def _attribute_problems(attributes):
    problems = [f"o atributo {key} não é conhecido" for key in attributes if key not in attribute_values()]
    for question in catalog()["perguntas"]:
        name = question["atributo"]
        if name not in attributes:
            problems.append(f"falta a resposta da pergunta {question['numero']} ({name})")
        elif not _accepted(attributes[name], attribute_values()[name]):
            problems.append(f"a resposta de {name} deve ser uma destas: {_quoted(attribute_values()[name])}")
    return problems


def _is_deferrable(rule_id):
    """Só regra `F-<componente>-n` de componente fora da baseline pode ser adiada."""
    known = {r["id"] for r in catalog()["regras"]}
    return rule_id in known and rule_id.startswith("F-") and not rule_id.startswith("F-base-")


def _exception_problems(exceptions, real_data, today):
    if not isinstance(exceptions, list):
        return ["excecoes deve ser uma lista de tabelas ([[excecoes]])"]
    problems, seen = [], set()
    for n, item in enumerate(exceptions, 1):
        if not isinstance(item, dict):
            problems.append(f"a exceção {n} deve ser uma tabela com regra, motivo e vence_em")
            continue
        rule_id = item.get("regra")
        label = f"a exceção {rule_id}" if isinstance(rule_id, str) else f"a exceção {n}"
        if not isinstance(rule_id, str):
            problems.append(f"{label} não diz a regra (texto, como F-auth-1)")
        elif rule_id in seen:
            problems.append(f"a regra {rule_id} aparece em mais de uma exceção")
        else:
            seen.add(rule_id)
            problems.extend(_rule_problems(rule_id, real_data))
        if not _is_text(item.get("motivo")):
            problems.append(f"{label} precisa de motivo, um texto não vazio")
        problems.extend(_expiry_problems(item, label, rule_id, today))
    return problems


def _rule_problems(rule_id, real_data):
    if rule_id not in {r["id"] for r in catalog()["regras"]}:
        return [f"a regra {rule_id} não existe no catálogo, então não pode ser adiada"]
    if not _is_deferrable(rule_id):
        return [f"a regra {rule_id} não pode ser adiada: só as regras F-<componente>-n de componentes "
                "fora da baseline podem"]
    if rule_id.rsplit("-", 1)[0] in _LEGAL_COMPONENTS and real_data:
        return [f"a regra {rule_id} não pode mais ser adiada: já existe dado real (dados_reais = true)"]
    return []


def _expiry_problems(item, label, rule_id, today):
    expiry = item.get("vence_em")
    if not _is_date(expiry):
        return [f"{label} precisa de vence_em, uma data no formato AAAA-MM-DD, sem aspas"]
    if expiry < today:
        return [f"o adiamento da regra {rule_id} venceu em {expiry.isoformat()}. "
                f"Cumpra a regra ou peça à pessoa que renove pelo {_PROFILE_COMMAND}."]
    return []


def _limitation_problems(limitations):
    if not isinstance(limitations, list):
        return ["limitacoes deve ser uma lista de tabelas ([[limitacoes]])"]
    problems = []
    for n, item in enumerate(limitations, 1):
        if not isinstance(item, dict):
            problems.append(f"a limitação {n} deve ser uma tabela com descricao e desde")
            continue
        if not _is_text(item.get("descricao")):
            problems.append(f"a limitação {n} precisa de descricao, um texto não vazio")
        if not _is_date(item.get("desde")):
            problems.append(f"a limitação {n} precisa de desde, uma data no formato AAAA-MM-DD, sem aspas")
    return problems


def validate(profile, today):
    """Uma frase por problema do perfil; lista vazia quando vale. Nunca levanta por tipo errado."""
    if not isinstance(profile, dict):
        return [f"o perfil deve ser uma tabela TOML. Peça à pessoa que rode {_PROFILE_COMMAND}."]
    problems = _top_level_problems(profile)
    attributes = profile.get("atributos")
    if attributes is None:
        problems.append("o perfil não tem as respostas das perguntas de negócio. "
                        f"Peça à pessoa que rode {_PROFILE_COMMAND}.")
    elif not isinstance(attributes, dict):
        problems.append("atributos deve ser uma tabela com as respostas das perguntas de negócio ([atributos])")
    else:
        problems.extend(_attribute_problems(attributes))
    problems.extend(_missing_keys(profile))
    if "excecoes" in profile:
        problems.extend(_exception_problems(profile["excecoes"], profile.get("dados_reais") is True, today))
    if "limitacoes" in profile:
        problems.extend(_limitation_problems(profile["limitacoes"]))
    return problems


def _matches(trigger, attributes):
    for name, wanted in trigger.items():
        value = attributes.get(name)
        if not (value in wanted if isinstance(wanted, list) else value == wanted):
            return False
    return True


def components(attributes):
    """Código do componente ligado -> números das perguntas que o ligaram, na ordem do catálogo."""
    numbers = {q["atributo"]: q["numero"] for q in catalog()["perguntas"]}
    order = list(numbers.values())
    linked = {}
    for trigger in catalog()["gatilhos"]:
        if _matches(trigger["quando"], attributes):
            for code in trigger["liga"]:
                linked.setdefault(code, set()).update(numbers[a] for a in trigger["quando"])
    result = {}
    for component in catalog()["componentes"]:
        code = component["codigo"]
        if component.get("sempre"):
            result[code] = []
        elif code in linked:
            result[code] = sorted(linked[code], key=order.index)
    return result


def active_exception(rule_id, profile, today):
    """A exceção que adia a regra hoje, ou None. Adiamento vencido não conta."""
    exceptions = profile.get("excecoes")
    if not isinstance(exceptions, list):
        return None
    real_data = profile.get("dados_reais") is True
    # Só conta a exceção que `validate` aceitaria: com motivo, com data e adiável.
    return next((e for e in exceptions if isinstance(e, dict) and e.get("regra") == rule_id
                 and _is_text(e.get("motivo")) and _is_date(e.get("vence_em")) and e["vence_em"] >= today
                 and not _rule_problems(rule_id, real_data)), None)


def verdict(rule, profile, today):
    """`adiada`, `bloqueia` ou `avisa`. Adiamento vencido não conta."""
    if active_exception(rule["id"], profile, today):
        return "adiada"
    if rule["bloqueia_em"] == REAL_DATA:
        return "bloqueia" if profile["dados_reais"] else "avisa"
    stages = PROJECT_STAGES
    return "bloqueia" if stages.index(profile["estagio"]) >= stages.index(rule["bloqueia_em"]) else "avisa"


def linked_rules(profile, today):
    """As regras dos componentes ligados (e K-09), com o veredito, na ordem do catálogo."""
    attributes = profile["atributos"]
    linked = components(attributes)
    result = []
    for rule in catalog()["regras"]:
        code = rule["id"].rsplit("-", 1)[0]
        if (code in linked or code == "K") and _matches(rule.get("quando", {}), attributes):
            result.append((rule, verdict(rule, profile, today)))
    return result


def can_evaluate(profile):
    """Se o perfil traz o que `components` e `verdict` precisam: respostas, estágio e dados_reais válidos."""
    attributes = profile.get("atributos") if isinstance(profile, dict) else None
    return (isinstance(attributes, dict) and not _attribute_problems(attributes)
            and _accepted(profile.get("estagio"), PROJECT_STAGES) and isinstance(profile.get("dados_reais"), bool))


def _set(profile, key, value):
    if key in ("estagio", "dados_reais"):
        accepted, target = (PROJECT_STAGES if key == "estagio" else (True, False)), profile
    elif key in attribute_values():
        accepted, target = attribute_values()[key], profile["atributos"]
    else:
        known = ("estagio", "dados_reais", *attribute_values())
        raise ChangeError(f"a chave {key} não existe no perfil. As chaves aceitas são: {', '.join(known)}")
    if not _accepted(value, accepted):
        raise ChangeError(f"{key} deve ser um destes: {_quoted(accepted)}")
    target[key] = value


def _reset_conditionals(attributes):
    """Pergunta que só se faz sob uma condição volta ao `senao` quando a condição deixa de valer."""
    for question in catalog()["perguntas"]:
        if "so_se" in question and not _matches(question["so_se"], attributes):
            attributes[question["atributo"]] = question["senao"]


def _change_exceptions(profile, defer, withdraw):
    exceptions = profile["excecoes"] if isinstance(profile.get("excecoes"), list) else []
    for rule_id in withdraw:
        kept = [e for e in exceptions if not (isinstance(e, dict) and e.get("regra") == rule_id)]
        if len(kept) == len(exceptions):
            raise ChangeError(f"a regra {rule_id} não está adiada, então não há o que retirar")
        exceptions = kept
    if defer:
        rule_id = defer["regra"]
        if problems := _rule_problems(rule_id, False):
            raise ChangeError(problems[0])
        if not _is_text(defer["motivo"]):
            raise ChangeError(f"o adiamento da regra {rule_id} precisa de motivo, um texto não vazio")
        entry = {"regra": rule_id, "motivo": defer["motivo"], "vence_em": defer["vence_em"]}
        index = next((n for n, e in enumerate(exceptions) if isinstance(e, dict) and e.get("regra") == rule_id), None)
        if index is None:
            exceptions.append(entry)
        else:
            exceptions[index] = entry
    if exceptions:
        profile["excecoes"] = exceptions
    else:
        profile.pop("excecoes", None)


def apply(profile, changes, day):
    """Cópia do perfil com as mudanças e `decidido_em = day`; levanta `ChangeError` se a mudança não é aceita.

    `changes`: {"set": {chave: valor}, "adiar": {"regra", "motivo", "vence_em"} | None, "retirar": [id]}.
    Não valida o resultado: quem chama usa `validate`.
    """
    result = copy.deepcopy(profile) if profile is not None else _blank({}, "github", day)
    if not isinstance(result.get("atributos"), dict):
        result["atributos"] = {}
        result.setdefault("dados_reais", False)
    for key, value in changes.get("set", {}).items():
        _set(result, key, value)
    _reset_conditionals(result["atributos"])
    if changes.get("adiar") or changes.get("retirar"):
        _change_exceptions(result, changes.get("adiar"), changes.get("retirar", []))
    result["decidido_em"] = day
    return result


# A linha que os comandos de esqueleto trazem enquanto a mudança de fundação não os preenche.
MARKER = "nocode-sdd: nao-configurado"
COMMANDS = ("scripts/check", "scripts/test", "scripts/accept", "scripts/build")


def unconfigured(root):
    """Os comandos que existem e ainda trazem a marca de esqueleto."""
    found = []
    for command in COMMANDS:
        try:
            text = (Path(root) / command).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if any(MARKER in line for line in text.splitlines()):
            found.append(command)
    return found


def sensors(root, profile, today):
    """(bloqueios, avisos) dos sensores computacionais que dependem do perfil; hoje, só a K-09.

    O perfil tem de valer (`validate` sem problemas). Quem decide entre avisar e bloquear é `verdict`.
    """
    blocks, warnings = [], []
    pending = unconfigured(root)
    rule = next(r for r in catalog()["regras"] if r["id"] == "K-09")
    if not pending:
        return blocks, warnings
    commands = ", ".join(pending)
    head = f"{rule['id']} ({rule['nome']}): {commands}"
    if verdict(rule, profile, today) == "bloqueia":
        blocks.append(f"{head} ainda não foram configurados, e o projeto está no estágio "
                      f"{stage_name(profile['estagio'])}. Faça a mudança de fundação, ou peça à pessoa que "
                      f"volte o estágio pelo {_PROFILE_COMMAND}.")
    else:
        warnings.append(f"{head} ainda não conferem o projeto. Isso é preenchido na mudança de fundação; "
                        f"avisa no estágio {stage_name(PROJECT_STAGES[0])} e bloqueia a partir de "
                        f"{stage_name(rule['bloqueia_em'])}.")
    return blocks, warnings


def _toml_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return lib._toml_str(value)
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _options_text(values):
    words = [str(v).lower() if isinstance(v, bool) else str(v) for v in values]
    return f"{', '.join(words[:-1])} ou {words[-1]}"


def render(profile):
    """O arquivo `docs/profile.toml` inteiro, sempre igual para o mesmo perfil."""
    top = (("versao_do_perfil", "sempre 1"), ("estagio", _options_text(PROJECT_STAGES)),
           ("entrega", _options_text(_DELIVERIES)), ("dados_reais", "true ou false"), ("decidido_em", "AAAA-MM-DD"))
    lines = [f"# Perfil do projeto. Este arquivo muda pelo {_PROFILE_COMMAND}; não edite à mão."]
    lines += [f"{key} = {_toml_value(profile[key])}  # {note}" for key, note in top]
    lines += ["", "[atributos]"]
    for question in catalog()["perguntas"]:
        name = question["atributo"]
        if name in profile["atributos"]:
            options = _options_text(attribute_values()[name])
            lines.append(f"{name} = {_toml_value(profile['atributos'][name])}  # pergunta {question['numero']}: {options}")
    for table, keys in (("excecoes", ("regra", "motivo", "vence_em")), ("limitacoes", ("descricao", "desde"))):
        for item in profile.get(table, []):
            lines += ["", f"[[{table}]]"] + [f"{key} = {_toml_value(item[key])}" for key in keys]
    return "\n".join(lines) + "\n"


def _view(profile):
    """O perfil como `diff` o lê: avaliável mesmo que o arquivo esteja quebrado; None é um projeto novo."""
    profile = profile if isinstance(profile, dict) else {}
    attributes = profile.get("atributos")
    exceptions = profile.get("excecoes")
    return {
        "estagio": profile["estagio"] if _accepted(profile.get("estagio"), PROJECT_STAGES) else PROJECT_STAGES[0],
        "dados_reais": profile.get("dados_reais") is True,
        "atributos": attributes if isinstance(attributes, dict) else {},
        "excecoes": exceptions if isinstance(exceptions, list) else [],
    }


def _verdicts(view, today):
    return {rule["id"]: verdict_ for rule, verdict_ in linked_rules(view, today)}


def _deferrals(view):
    """Regra -> (vence_em, motivo) dos adiamentos do perfil, vencidos ou não."""
    return {e["regra"]: (e.get("vence_em"), e.get("motivo"))
            for e in view["excecoes"] if isinstance(e, dict) and isinstance(e.get("regra"), str)}


def diff(before, after, today):
    """O que muda de `before` (perfil atual, ou None) para `after`. Sem respostas, `before` conta como só F-base.

    `before` None é um projeto novo: nada estava ligado, então F-base e as regras do kit (código "K") entram em `ligam`.

    `adiamentos`: (regra, (vence_em, motivo) antes ou None, (vence_em, motivo) depois ou None) de cada adiamento
    que entra, sai ou muda de data ou de motivo.
    """
    old, new = _view(before), _view(after)
    answers = []
    for question in catalog()["perguntas"]:
        name = question["atributo"]
        was, now = old["atributos"].get(name), new["atributos"].get(name)
        if not (type(was) is type(now) and was == now):
            answers.append((question["numero"], name, was, now))
    # Projeto que ainda não existe não tem nada ligado; perfil da fase 2 (sem respostas) conta como só F-base.
    old_components = {} if before is None else components(old["atributos"])
    new_components = components(new["atributos"])
    old_deferrals, new_deferrals = _deferrals(old), _deferrals(new)
    old_verdicts = {} if before is None else _verdicts(old, today)
    new_verdicts = _verdicts(new, today)
    return {
        "estagio": None if old["estagio"] == new["estagio"] else (old["estagio"], new["estagio"]),
        "dados_reais": None if old["dados_reais"] == new["dados_reais"] else (old["dados_reais"], new["dados_reais"]),
        "respostas": answers,
        "ligam": [c for c in new_components if c not in old_components] + (["K"] if before is None else []),
        "desligam": [c for c in old_components if c not in new_components],
        "adiamentos": [(rule_id, old_deferrals.get(rule_id), new_deferrals.get(rule_id))
                       for rule_id in {**new_deferrals, **old_deferrals}
                       if old_deferrals.get(rule_id) != new_deferrals.get(rule_id)],
        "passam_a_bloquear": [r for r, v in new_verdicts.items()
                              if v == "bloqueia" and old_verdicts.get(r) != "bloqueia"],
        "deixam_de_bloquear": [r for r, v in new_verdicts.items()
                               if v != "bloqueia" and old_verdicts.get(r) == "bloqueia"],
    }
