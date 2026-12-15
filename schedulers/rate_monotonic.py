"""Prioridade fixa pelo menor período."""

from schedulers.base import Scheduler
from simulator.job import Job


class RateMonotonic(Scheduler):
    name = "rm"

    def priority(self, job: Job) -> tuple[int, int, str, int]:
        return (job.task.period, job.release_time, job.task.task_id, job.number)
