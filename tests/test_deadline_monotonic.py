"""DM: prioridade fixa pelo deadline relativo."""

from schedulers import get_scheduler
from simulator.job import Job
from simulator.task import Task


def test_dm_uses_relative_deadline_instead_of_period():
    a = Job(Task("A", 1, 4, 10), 1, 0)
    b = Job(Task("B", 1, 12, 3), 1, 8)
    assert get_scheduler("dm").select([a, b], 1) == [b]


def test_dm_and_rm_differ_with_constrained_deadlines(simulate):
    tasks = [Task("A", 2, 4, 4), Task("B", 1, 8, 1)]
    rm = simulate(tasks, duration=8)
    dm = simulate(tasks, algorithm="dm", duration=8)
    assert rm.metrics["missed_deadlines"] == 1
    assert dm.metrics["missed_deadlines"] == 0
    assert next(job for job in dm.jobs if job.job_id == "B-J1").completion_time == 1

