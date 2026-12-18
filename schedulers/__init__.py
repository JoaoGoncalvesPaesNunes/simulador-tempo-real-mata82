"""Registro das políticas de escalonamento disponíveis."""

from schedulers.base import Scheduler
from schedulers.earliest_deadline_first import EarliestDeadlineFirst
from schedulers.rate_monotonic import RateMonotonic


def get_scheduler(name: str) -> Scheduler:
    implementations = {
        "rm": RateMonotonic,
        "edf": EarliestDeadlineFirst,
    }
    if not isinstance(name, str) or name.lower() not in implementations:
        raise ValueError("Algoritmo inválido. Escolha rm ou edf.")
    return implementations[name.lower()]()


__all__ = [
    "Scheduler", "RateMonotonic", "EarliestDeadlineFirst", "get_scheduler",
]
