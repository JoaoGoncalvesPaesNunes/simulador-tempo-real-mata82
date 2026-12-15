"""EDF: prioridade pelo deadline absoluto da instância."""

from schedulers import get_scheduler
from simulator.job import Job
from simulator.task import Task


def test_edf_uses_absolute_deadline():
    later_release = Job(Task("A", 1, 5, 3), 1, 10)  # deadline 13
    earlier_deadline = Job(Task("B", 1, 50, 12), 1, 0)  # deadline 12
    assert get_scheduler("edf").select([later_release, earlier_deadline], 1) == [earlier_deadline]


def test_edf_releases_change_selected_job(simulate):
    result = simulate([Task("A", 1, 10, 2, 2), Task("B", 5, 20, 20)], algorithm="edf", duration=8)
    b = next(job for job in result.jobs if job.job_id == "B-J1")
    assert b.preemptions == 1
    assert b.completion_time == 6


def test_edf_manual_feasible_set(simulate):
    result = simulate([Task("A", 2, 5, 5), Task("B", 4, 7, 7)], algorithm="edf", duration=35)
    assert result.metrics["completed_jobs"] == 12
    assert result.metrics["missed_deadlines"] == 0
    assert next(job for job in result.jobs if job.job_id == "B-J1").completion_time == 6
    assert next(job for job in result.jobs if job.job_id == "A-J2").completion_time == 8

