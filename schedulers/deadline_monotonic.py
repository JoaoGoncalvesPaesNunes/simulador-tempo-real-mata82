"""Prioridade fixa pelo menor deadline relativo."""

from schedulers.base import Scheduler
from simulator.job import Job


class DeadlineMonotonic(Scheduler):
    name = "dm"

    def priority(self, job: Job) -> tuple[int, int, str, int]:
        return (job.task.deadline, job.release_time, job.task.task_id, job.number)
