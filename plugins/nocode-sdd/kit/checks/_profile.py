# SPDX-License-Identifier: MIT
# Copyright (c) 2026 André Junges
"""Catálogo do perfil: perguntas, estágios, componentes, gatilhos e regras.

Módulo importado pelos scripts de verificação do kit; não é executável.
Os dados ficam em `questions.toml` e `rules.toml`, ao lado deste arquivo.
Só biblioteca padrão.
"""
import sys

sys.dont_write_bytecode = True

import tomllib  # noqa: E402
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
