"""Uma tarefa periódica descreve uma sequência potencialmente infinita de jobs."""

from dataclasses import dataclass
from numbers import Integral

MAX_TIME = 1_000_000_000_000


def require_integer(name: str, value: object, minimum: int = 1) -> int:
    """Rejeita booleanos e frações; aceita inteiros de bibliotecas tabulares."""
    if isinstance(value, bool) or not isinstance(value, Integral) or value < minimum:
        raise ValueError(f"{name} deve ser um inteiro maior ou igual a {minimum}.")
    if value > MAX_TIME:
        raise ValueError(f"{name} deve ser menor ou igual a {MAX_TIME:,}.")
    return int(value)


@dataclass(frozen=True)
class Task:
    """Parâmetros imutáveis C, T, D e O, medidos em unidades abstratas."""

    task_id: str
    wcet: int
    period: int
    deadline: int
    offset: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("O identificador da tarefa deve ser um texto não vazio.")
        if len(self.task_id.strip()) > 100:
            raise ValueError("O identificador da tarefa deve ter até 100 caracteres.")
        object.__setattr__(self, "task_id", self.task_id.strip())
        for field in ("wcet", "period", "deadline", "offset"):
            minimum = 0 if field == "offset" else 1
            object.__setattr__(self, field, require_integer(field, getattr(self, field), minimum))
