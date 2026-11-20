"""Modelo da especificação (spec) de um projeto e respetiva validação."""

from pathlib import Path
from typing import Annotated, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Base(BaseModel):
    """Base comum: rejeita campos desconhecidos (apanha gralhas no YAML)."""

    model_config = ConfigDict(extra="forbid")


class MaxLength(_Base):
    """Restrição: comprimento máximo de um texto."""

    type: Literal["max_length"]
    value: int = Field(gt=0)


class Range(_Base):
    """Restrição: valor numérico dentro de um intervalo fechado."""

    type: Literal["range"]
    min: float
    max: float

    @model_validator(mode="after")
    def _ordem_valida(self) -> Self:
        if self.min > self.max:
            raise ValueError("min não pode ser maior que max")
        return self


class Custom(_Base):
    """Restrição livre: descreve como será verificada por um teste."""

    type: Literal["custom"]
    how: str = Field(min_length=3)


Check = Annotated[MaxLength | Range | Custom, Field(discriminator="type")]


class Objective(_Base):
    """Objetivo funcional que o software tem de cumprir."""

    id: str = Field(pattern=r"^OBJ-\d{2,}$")
    text: str = Field(min_length=5)


class Constraint(_Base):
    """Limite verificável que o software tem de respeitar."""

    id: str = Field(pattern=r"^CON-\d{2,}$")
    text: str = Field(min_length=5)
    check: Check


class Spec(_Base):
    """Especificação completa de um projeto."""

    project: str = Field(min_length=1)
    language: Literal["python", "java", "haskell"]
    objectives: list[Objective] = Field(min_length=1)
    constraints: list[Constraint] = []

    @model_validator(mode="after")
    def _ids_unicos(self) -> Self:
        ids = self.all_ids()
        repetidos = sorted({i for i in ids if ids.count(i) > 1})
        if repetidos:
            raise ValueError(f"IDs duplicados: {repetidos}")
        return self

    def all_ids(self) -> list[str]:
        """Todos os IDs de requisitos, objetivos primeiro."""
        return [o.id for o in self.objectives] + [c.id for c in self.constraints]


def load_spec(path: Path) -> Spec:
    """Lê e valida um ficheiro YAML de especificação."""
    dados = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Spec.model_validate(dados)
