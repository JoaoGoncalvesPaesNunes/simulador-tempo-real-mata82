"""Prioridade dinâmica pelo deadline absoluto mais próximo."""

from schedulers.base import Scheduler
from simulator.job import Job


class EarliestDeadlineFirst(Scheduler):
    name = "edf"

    def priority(self, job: Job) -> tuple[int, int, str, int]:
        return (job.absolute_deadline, job.release_time, job.task.task_id, job.number)
