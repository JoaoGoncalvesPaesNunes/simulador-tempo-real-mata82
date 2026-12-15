"""Escalonamento global: exclusão mútua, paralelismo e migrações reais."""

import pytest

from simulator.task import Task
from conftest import assert_schedule_invariants, running_segments


@pytest.mark.parametrize("algorithm", ["rm", "edf", "dm"])
@pytest.mark.parametrize("processors", [1, 2, 3, 4])
def test_global_scheduling_preserves_execution_invariants(simulate, algorithm, processors):
    tasks = [Task("A", 3, 6, 6), Task("B", 3, 6, 6), Task("C", 2, 8, 8), Task("D", 1, 8, 8)]
    result = simulate(tasks, algorithm=algorithm, processors=processors, duration=30)
    assert_schedule_invariants(result)


def test_two_processors_manual_schedule(simulate):
    result = simulate([Task("A", 3, 6, 6), Task("B", 3, 6, 6), Task("C", 2, 8, 8), Task("D", 1, 8, 8)], processors=2, duration=12)
    assert running_segments(result) == [
        (1, 0, 3, "A-J1"), (1, 3, 5, "C-J1"), (1, 6, 9, "A-J2"), (1, 9, 11, "C-J2"),
        (2, 0, 3, "B-J1"), (2, 3, 4, "D-J1"), (2, 6, 9, "B-J2"), (2, 9, 10, "D-J2")
    ]
    assert result.metrics["completed_jobs"] == 8
    assert result.metrics["global_utilization"] == pytest.approx(0.75)
    assert_schedule_invariants(result)


def test_running_jobs_keep_cpu_when_selected(simulate):
    result = simulate([Task("A", 4, 10, 10), Task("B", 5, 20, 20), Task("C", 1, 30, 30, 1)], processors=2, duration=7)
    assert running_segments(result)[:2] == [(1, 0, 4, "A-J1"), (1, 4, 5, "C-J1")]
    assert result.metrics["migrations"] == 0
    assert result.metrics["preemptions"] == 0


def test_migration_after_preemption_has_manual_expected_trace(simulate):
    result = simulate([Task("A", 3, 20, 20), Task("B", 5, 30, 30), Task("H", 4, 10, 10, 2)], processors=2, duration=8)
    assert running_segments(result) == [
        (1, 0, 3, "A-J1"), (1, 3, 6, "B-J1"), (2, 0, 2, "B-J1"), (2, 2, 6, "H-J1")
    ]
    assert result.metrics["preemptions"] == 1
    assert result.metrics["migrations"] == 1
    assert_schedule_invariants(result)


def test_global_scheduler_selects_most_urgent_jobs(simulate):
    # Quatro liberações simultâneas: somente os dois menores períodos devem iniciar.
    result = simulate([Task("D", 3, 40, 40), Task("C", 3, 30, 30), Task("B", 3, 20, 20), Task("A", 3, 10, 10)], processors=2, duration=1)
    assert {segment.task_id for segment in result.segments if segment.job_id} == {"A", "B"}

