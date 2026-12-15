"""Métricas conferidas por contas manuais, incluindo jobs incompletos."""

import pytest

from simulator.task import Task


def test_basic_response_waiting_and_utilization(simulate):
    result = simulate([Task("T1", 1, 4, 4), Task("T2", 1, 6, 6), Task("T3", 1, 12, 12)], duration=12)
    metrics = result.metrics
    assert metrics["activated_jobs"] == 6
    assert metrics["completed_jobs"] == 6
    assert metrics["on_time_jobs"] == 6
    assert metrics["evaluated_deadlines"] == 6
    assert metrics["deadline_compliance_percent"] == 100
    assert metrics["average_response_time"] == pytest.approx(1.5)
    assert metrics["max_response_time"] == 3
    assert metrics["average_waiting_time"] == pytest.approx(0.5)
    assert metrics["global_utilization"] == pytest.approx(0.5)
    assert metrics["idle_time_by_processor"][1] == 6
    assert metrics["utilization_by_processor"][1] == pytest.approx(0.5)
    assert metrics["theoretical_utilization"] == pytest.approx(0.5)


def test_deadline_denominator_excludes_future_deadlines(simulate):
    result = simulate([Task("A", 1, 10, 2), Task("B", 1, 20, 20)], duration=5)
    assert result.metrics["completed_jobs"] == 2
    assert result.metrics["evaluated_deadlines"] == 1
    assert result.metrics["future_deadline_jobs"] == 1
    assert result.metrics["deadline_compliance_percent"] == 100


def test_overload_has_known_misses_and_rate(simulate):
    result = simulate([Task("A", 3, 4, 4), Task("B", 3, 5, 5)], duration=20)
    assert result.metrics["activated_jobs"] == 9
    assert result.metrics["completed_jobs"] == 6
    assert result.metrics["missed_deadlines"] == 4
    assert result.metrics["on_time_jobs"] == 5
    assert result.metrics["deadline_compliance_percent"] == pytest.approx(100 * 5 / 9)
    assert result.metrics["global_utilization"] == 1


def test_waiting_includes_pending_jobs_without_inventing_response(simulate):
    result = simulate([Task("A", 5, 20, 20), Task("B", 5, 30, 30)], duration=4)
    # A executa 4; B espera 4; média sobre os dois jobs = 2.
    assert result.metrics["average_waiting_time"] == 2
    assert result.metrics["average_response_time"] is None
    assert result.metrics["max_response_time"] is None
    assert result.metrics["incomplete_jobs"] == 2
    assert result.metrics["missed_deadlines"] == 0


def test_clock_metrics_count_actual_jumps(simulate):
    result = simulate([Task("T", 1, 100_000, 100_000)], duration=300_000)
    assert result.metrics["average_clock_jump"] == pytest.approx(50_000)
    assert result.metrics["instant_reduction_percent"] == pytest.approx(100 * (1 - 7 / 300_001))

