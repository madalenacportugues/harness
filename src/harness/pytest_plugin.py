"""Plugin pytest: liga testes a requisitos com @pytest.mark.req("ID")."""

import pytest


def pytest_configure(config: pytest.Config) -> None:
    """Regista a marca personalizada `req` no pytest."""
    config.addinivalue_line("markers", "req(id): liga o teste a um requisito da spec")


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Copia o ID do requisito para as propriedades do relatório JUnit XML."""
    for marca in item.iter_markers(name="req"):
        item.user_properties.append(("req", str(marca.args[0])))
