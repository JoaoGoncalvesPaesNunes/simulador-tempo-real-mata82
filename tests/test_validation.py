"""Validação estrita de entradas e cálculo do hiperperíodo."""

import pytest

from schedulers import get_scheduler
from simulator.engine import SimulationConfig, SimulationEngine
from simulator.task import Task
from simulator.validation import hyperperiod, theoretical_analysis, validate_task_set


@pytest.mark.parametrize("field,value", [
    ("task_id", ""), ("task_id", "  "), ("wcet", 0), ("wcet", -1), ("wcet", 1.5),
    ("period", 0), ("period", -2), ("deadline", 0), ("offset", -1),
    ("wcet", True), ("period", "4"), ("deadline", float("nan")),
])
def test_invalid_task_fields_are_rejected(field, value):
    values = dict(task_id="T", wcet=1, period=4, deadline=4, offset=0)
    values[field] = value
    with pytest.raises((ValueError, TypeError)):
        Task(**values)


@pytest.mark.parametrize("field,value", [
    ("duration", 0), ("duration", -1), ("duration", 1.5), ("duration", True),
    ("processors", 0), ("processors", 65), ("processors", 1.5),
    ("algorithm", "unknown"), ("deadline_policy", "ignore"),
])
def test_invalid_config_is_rejected(field, value):
    with pytest.raises((ValueError, TypeError)):
        SimulationConfig(**{field: value})


def test_duplicate_names_rejected():
    with pytest.raises(ValueError):
        validate_task_set([Task("T", 1, 4, 4), Task("T", 2, 8, 8)])


def test_empty_task_set_rejected():
    with pytest.raises(ValueError):
        validate_task_set([])


def test_hyperperiod_uses_lcm():
    assert hyperperiod([Task("A", 1, 4, 4), Task("B", 1, 6, 6), Task("C", 1, 10, 10)]) == 60


def test_unknown_scheduler_rejected():
    with pytest.raises(ValueError):
        get_scheduler("round-robin")


def test_job_limit_prevents_accidental_memory_exhaustion():
    with pytest.raises(ValueError):
        SimulationEngine([Task("T", 1, 1, 1)], SimulationConfig(duration=100_000)).run()


def test_classic_theory_applies_to_implicit_deadlines_on_one_cpu():
    analysis = theoretical_analysis([Task("A", 1, 4, 4), Task("B", 1, 6, 6)])
    assert analysis["applicable"]
    assert analysis["utilization"] == pytest.approx(1 / 4 + 1 / 6)
    assert analysis["rm_bound"] == pytest.approx(2 * (2 ** 0.5 - 1))
    assert analysis["rm_sufficient"]
    assert analysis["edf_feasible"]


def test_rm_bound_failure_does_not_reject_edf_feasibility():
    analysis = theoretical_analysis([Task("A", 2, 5, 5), Task("B", 4, 7, 7)])
    assert analysis["applicable"]
    assert not analysis["rm_sufficient"]
    assert analysis["edf_feasible"]


@pytest.mark.parametrize("tasks,processors", [
    ([Task("T", 1, 4, 3)], 1),
    ([Task("T", 1, 4, 4)], 2),
    ([Task("T", 1, 4, 4, 1)], 1),
])
def test_classic_tests_are_guarded_when_hypotheses_differ(tasks, processors):
    analysis = theoretical_analysis(tasks, processors)
    assert not analysis["applicable"]
    assert analysis["rm_sufficient"] is None
    assert analysis["edf_feasible"] is None

