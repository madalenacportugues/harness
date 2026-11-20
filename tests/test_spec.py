"""Testes unitários para o modelo de especificação."""

from typing import Any

import pytest
from pydantic import ValidationError

from harness.spec import Spec


def base() -> dict[str, Any]:
    """Devolve um dicionário mínimo de especificação válida."""
    return {
        "project": "demo",
        "language": "python",
        "objectives": [{"id": "OBJ-01", "text": "Calcular a média ponderada"}],
        "constraints": [],
    }


def test_spec_valida() -> None:
    Spec.model_validate(base())


def test_ids_duplicados_sao_rejeitados() -> None:
    dados = base()
    dados["objectives"].append({"id": "OBJ-01", "text": "Outro objetivo repetido"})
    with pytest.raises(ValidationError):
        Spec.model_validate(dados)


def test_id_mal_formado_e_rejeitado() -> None:
    dados = base()
    dados["objectives"][0]["id"] = "OBJETIVO1"
    with pytest.raises(ValidationError):
        Spec.model_validate(dados)


def test_intervalo_invertido_e_rejeitado() -> None:
    dados = base()
    dados["constraints"] = [
        {"id": "CON-01", "text": "Nota válida", "check": {"type": "range", "min": 20, "max": 0}}
    ]
    with pytest.raises(ValidationError):
        Spec.model_validate(dados)


def test_campo_desconhecido_e_rejeitado() -> None:
    dados = base()
    dados["objetivos"] = []
    with pytest.raises(ValidationError):
        Spec.model_validate(dados)


def test_restricao_custom() -> None:
    dados = base()
    dados["constraints"] = [
        {
            "id": "CON-01",
            "text": "Formato do email",
            "check": {"type": "custom", "how": "teste"},
        }
    ]
    Spec.model_validate(dados)
