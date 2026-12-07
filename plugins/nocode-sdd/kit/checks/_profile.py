# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Perfil do projeto: catálogo, validação do `docs/profile.toml`, componentes e veredito das regras.

Módulo importado pelos scripts de verificação do kit; não é executável.
Os dados do catálogo ficam em `questions.toml` e `rules.toml`, ao lado deste arquivo.
Quem escreve o perfil é o agente, com aprovação; este módulo só lê e avalia.
Só biblioteca padrão.
"""
import sys

sys.dont_write_bytecode = True

import tomllib  # noqa: E402
from datetime import date, datetime  # noqa: E402
from functools import cache  # noqa: E402
from pathlib import Path  # noqa: E402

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


def new_profile(attributes, entrega, day):
    """Perfil em rascunho, sem dado real, exceções nem limitações."""
    return {
        "versao_do_perfil": 1,
        "estagio": PROJECT_STAGES[0],
        "entrega": entrega,
        "dados_reais": False,
        "decidido_em": day,
        "atributos": dict(attributes),
    }


def load(root):
    """Lê `docs/profile.toml` do projeto em `root`."""
    path = Path(root) / PROFILE
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        raise ProfileError(f"o arquivo {PROFILE} não existe. Peça à pessoa que rode {_PROFILE_COMMAND}.") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as e:
        raise ProfileError(f"o arquivo {PROFILE} não pôde ser lido ({e}). "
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


def _active_exception(rule_id, profile, today):
    return any(isinstance(e, dict) and e.get("regra") == rule_id and _is_date(e.get("vence_em"))
               and e["vence_em"] >= today for e in profile.get("excecoes", []))


def verdict(rule, profile, today):
    """`adiada`, `bloqueia` ou `avisa`. Adiamento vencido não conta."""
    if _active_exception(rule["id"], profile, today):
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
