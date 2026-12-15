"""Registro das três políticas disponíveis."""

from schedulers.base import Scheduler
from schedulers.deadline_monotonic import DeadlineMonotonic
from schedulers.earliest_deadline_first import EarliestDeadlineFirst
from schedulers.rate_monotonic import RateMonotonic


def get_scheduler(name: str) -> Scheduler:
    implementations = {
        "rm": RateMonotonic,
        "edf": EarliestDeadlineFirst,
        "dm": DeadlineMonotonic,
    }
    if not isinstance(name, str) or name.lower() not in implementations:
        raise ValueError("Algoritmo inválido. Escolha rm, edf ou dm.")
    return implementations[name.lower()]()


__all__ = [
    "Scheduler", "RateMonotonic", "EarliestDeadlineFirst", "DeadlineMonotonic", "get_scheduler",
]
