"""Regressões de entradas ambíguas e decisões teóricas próximas do limite."""

import pytest

from simulator.engine import SimulationConfig
from simulator.io import tasks_from_csv
from simulator.task import MAX_TIME, Task
from simulator.validation import theoretical_analysis, total_utilization


@pytest.mark.parametrize("headers", ["wcet,wcet", "WCET,c", "period,Período"])
def test_duplicate_csv_headers_are_rejected_before_data_loss(headers):
    with pytest.raises(ValueError, match="duplicadas"):
        tasks_from_csv(f"task_id,{headers},deadline\nA,-100,1,4\n")


def test_time_domain_is_validated_before_numeric_overflow():
    with pytest.raises(ValueError, match="menor ou igual"):
        SimulationConfig(duration=10**309 + 1)
    with pytest.raises(ValueError, match="menor ou igual"):
        Task("A", 1, MAX_TIME + 1, 1)


def test_twenty_terms_of_five_percent_have_exact_full_utilization():
    # A soma float de vinte termos 0.05 pode resultar em 1.0000000000000002.
    tasks = [Task(f"T{number}", 1, 20, 20) for number in range(20)]
    assert total_utilization(tasks) == 1
    analysis = theoretical_analysis(tasks)
    assert analysis["utilization"] == 1
    assert analysis["edf_feasible"] is True
    assert analysis["rm_sufficient"] is False


def test_exact_rm_and_edf_boundaries_for_one_task():
    analysis = theoretical_analysis([Task("A", MAX_TIME, MAX_TIME, MAX_TIME)])
    assert analysis["rm_sufficient"] is True
    assert analysis["edf_feasible"] is True
    analysis = theoretical_analysis([Task("A", MAX_TIME, MAX_TIME - 1, MAX_TIME - 1)])
    assert analysis["rm_sufficient"] is False
    assert analysis["edf_feasible"] is False
