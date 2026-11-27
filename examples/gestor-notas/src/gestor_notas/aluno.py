"""Modelo de aluno com cálculo de média ponderada."""

from dataclasses import dataclass, field

MAX_NOME = 50
NOTA_MIN = 0.0
NOTA_MAX = 20.0


@dataclass
class Aluno:
    """Representa um aluno com nome e lista de pares (nota, peso)."""

    nome: str
    notas: list[tuple[float, float]] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Valida o limite máximo de caracteres do nome (CON-02)."""
        if len(self.nome) > MAX_NOME:
            raise ValueError(f"Nome com mais de {MAX_NOME} caracteres")

    def adicionar_nota(self, nota: float, peso: float) -> None:
        """Regista uma avaliação com nota entre 0 e 20 (CON-01)."""
        if not NOTA_MIN <= nota <= NOTA_MAX:
            raise ValueError(f"Nota fora do intervalo [{NOTA_MIN}, {NOTA_MAX}]")
        if peso <= 0:
            raise ValueError("O peso da avaliação deve ser positivo")
        self.notas.append((nota, peso))

    def media_ponderada(self) -> float:
        """Calcula a média ponderada das notas registadas (OBJ-01)."""
        total_pesos = sum(peso for _, peso in self.notas)
        if total_pesos == 0:
            raise ValueError("Sem notas registadas para calcular a média")
        return sum(nota * peso for nota, peso in self.notas) / total_pesos
