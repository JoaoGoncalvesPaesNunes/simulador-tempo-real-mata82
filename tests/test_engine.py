"""Motor validado com sequências calculadas manualmente."""

import pytest

from simulator.task import Task
from conftest import assert_schedule_invariants, running_segments


@pytest.mark.parametrize("algorithm", ["rm", "edf", "dm"])
def test_basic_hand_calculated_schedule(simulate, algorithm):
    result = simulate([Task("T1", 1, 4, 4), Task("T2", 1, 6, 6), Task("T3", 1, 12, 12)],
                      algorithm=algorithm, duration=12)
    assert running_segments(result) == [
        (1, 0, 1, "T1-J1"), (1, 1, 2, "T2-J1"), (1, 2, 3, "T3-J1"),
        (1, 4, 5, "T1-J2"), (1, 6, 7, "T2-J2"), (1, 8, 9, "T1-J3")
    ]
    assert_schedule_invariants(result)


def test_periodic_activations_obey_offset_and_exclude_horizon(simulate):
    result = simulate([Task("T", 1, 4, 4, 2)], duration=10)
    assert [job.release_time for job in result.jobs] == [2, 6]
    assert [job.job_id for job in result.jobs] == ["T-J1", "T-J2"]


def test_preemption_resume_and_stale_completion_skip(simulate):
    result = simulate([Task("A", 1, 4, 4, 2), Task("B", 5, 20, 20)], duration=8)
    assert running_segments(result) == [
        (1, 0, 2, "B-J1"), (1, 2, 3, "A-J1"), (1, 3, 6, "B-J1"), (1, 6, 7, "A-J2")
    ]
    assert result.clock_times == [0, 2, 3, 6, 7, 8]
    assert result.metrics["preemptions"] == 1
    assert any("retomada" in event.event_type.lower() for event in result.events)
    assert_schedule_invariants(result)


def test_completion_exactly_at_deadline_precedes_deadline_check(simulate):
    result = simulate([Task("T", 4, 4, 4)], duration=4)
    assert result.jobs[0].completion_time == 4
    assert result.metrics["missed_deadlines"] == 0
    assert result.metrics["deadline_compliance_percent"] == 100
    simultaneous = [event.event_type.lower() for event in result.events if event.time == 4 and event.category == "future"]
    assert "conclus" in simultaneous[0]
    assert_schedule_invariants(result)


def test_simultaneous_releases_are_batched_before_scheduling(simulate):
    # A aparece antes na entrada, mas B tem maior prioridade. Não deve haver preempção artificial em 0.
    result = simulate([Task("A", 1, 10, 10), Task("B", 1, 4, 4)], duration=3)
    assert running_segments(result) == [(1, 0, 1, "B-J1"), (1, 1, 2, "A-J1")]
    assert result.metrics["preemptions"] == 0


def test_missed_deadline_does_not_stop_job_in_continue_policy(simulate):
    result = simulate([Task("T", 5, 20, 2)], duration=7)
    job = result.jobs[0]
    assert job.deadline_missed
    assert job.completion_time == 5
    assert job.state.value == "completed"
    assert result.metrics["missed_deadlines"] == 1


def test_drop_policy_stops_at_deadline_and_invalidates_completion(simulate):
    result = simulate([Task("T", 5, 20, 2)], duration=7, deadline_policy="drop")
    job = result.jobs[0]
    assert job.state.value == "dropped"
    assert job.executed_time == 2
    assert job.remaining_time == 3
    assert job.completion_time is None
    assert 5 not in result.clock_times
    assert result.metrics["dropped_jobs"] == 1
    assert_schedule_invariants(result)


def test_overlapping_instances_are_distinct(simulate):
    result = simulate([Task("T", 5, 3, 8)], duration=10)
    assert [job.release_time for job in result.jobs] == [0, 3, 6, 9]
    assert result.jobs[0].completion_time == 5
    assert result.jobs[1].completion_time == 10
    assert len({job.job_id for job in result.jobs}) == 4
    assert_schedule_invariants(result)


def test_horizon_stops_without_artificial_completion_or_miss(simulate):
    result = simulate([Task("T", 10, 30, 20)], duration=4)
    assert result.clock_times[-1] == 4
    assert result.jobs[0].remaining_time == 6
    assert result.jobs[0].completion_time is None
    assert not result.jobs[0].deadline_missed
    assert result.metrics["future_deadline_jobs"] == 1
    assert result.metrics["missed_deadlines"] == 0
    assert_schedule_invariants(result)


def test_offset_after_horizon_has_only_idle_interval(simulate):
    result = simulate([Task("T", 1, 5, 5, 100)], duration=10)
    assert not result.jobs
    assert result.clock_times == [0, 10]
    assert [(segment.start, segment.end, segment.job_id) for segment in result.segments] == [(0, 10, None)]
    assert result.metrics["deadline_compliance_percent"] is None


def test_large_intervals_visit_only_relevant_instants(simulate):
    result = simulate([Task("T", 1, 100_000, 100_000)], duration=300_000)
    assert result.clock_times == [0, 1, 100_000, 100_001, 200_000, 200_001, 300_000]
    assert result.metrics["visited_instants"] == 7
    assert result.metrics["clock_advances"] == 6
    assert result.metrics["max_clock_jump"] == 99_999
    assert result.metrics["processed_events"] == 10
    assert result.metrics["unit_step_instants"] == 300_001


def test_input_order_does_not_change_deterministic_schedule(simulate):
    tasks = [Task("B", 1, 8, 8), Task("A", 1, 8, 8)]
    assert running_segments(simulate(tasks, duration=9)) == running_segments(simulate(list(reversed(tasks)), duration=9))

