"""A política só ordena jobs; o motor cuida dos eventos e processadores."""

from abc import ABC, abstractmethod
from collections.abc import Iterable

from simulator.job import Job


class Scheduler(ABC):
    name: str

    @abstractmethod
    def priority(self, job: Job) -> tuple[int, int, str, int]:
        """Menor tupla significa maior prioridade."""

    def select(self, jobs: Iterable[Job], count: int) -> list[Job]:
        return sorted(jobs, key=self.priority)[:count]
