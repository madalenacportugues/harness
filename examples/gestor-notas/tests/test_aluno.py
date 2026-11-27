"""Testes rastreáveis do gestor de notas."""

import pytest

from gestor_notas.aluno import Aluno


@pytest.mark.req("OBJ-01")
def test_media_ponderada() -> None:
    aluno = Aluno("Ana")
    aluno.adicionar_nota(10, 1)
    aluno.adicionar_nota(20, 3)
    assert aluno.media_ponderada() == 17.5


@pytest.mark.req("CON-01")
def test_nota_fora_do_intervalo() -> None:
    aluno = Aluno("Ana")
    with pytest.raises(ValueError):
        aluno.adicionar_nota(21, 1)
    with pytest.raises(ValueError):
        aluno.adicionar_nota(-1, 1)


@pytest.mark.req("CON-02")
def test_limite_do_nome() -> None:
    Aluno("x" * 50)
    with pytest.raises(ValueError):
        Aluno("x" * 51)
