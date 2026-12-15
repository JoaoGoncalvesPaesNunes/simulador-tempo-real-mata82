"""RM: prioridade fixa pelo período e desempates reproduzíveis."""

from schedulers import get_scheduler
from simulator.job import Job
from simulator.task import Task


def test_rm_uses_period_instead_of_relative_deadline():
    short_period = Job(Task("A", 1, 4, 20), 1, 0)
    short_deadline = Job(Task("B", 1, 8, 2), 1, 0)
    scheduler = get_scheduler("rm")
    assert scheduler.select([short_deadline, short_period], 1) == [short_period]


def test_rm_ties_use_release_task_id_and_job_number():
    scheduler = get_scheduler("rm")
    a = Task("A", 1, 4, 4)
    b = Task("B", 1, 4, 4)
    jobs = [Job(b, 1, 0), Job(a, 2, 4), Job(a, 1, 0)]
    assert [job.job_id for job in scheduler.select(jobs, 3)] == ["A-J1", "B-J1", "A-J2"]


def test_rm_manual_counterexample_has_first_miss_at_seven(simulate):
    result = simulate([Task("A", 2, 5, 5), Task("B", 4, 7, 7)], duration=35)
    first = next(job for job in result.jobs if job.job_id == "B-J1")
    assert first.absolute_deadline == 7
    assert first.completion_time == 8
    assert first.deadline_missed
    assert result.metrics["missed_deadlines"] == 1

