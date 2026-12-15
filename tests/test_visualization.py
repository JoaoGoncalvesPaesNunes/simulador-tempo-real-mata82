"""Confere que os gráficos representam segmentos reais, inclusive intervalos grandes."""

from simulator.engine import SimulationConfig, SimulationEngine
from simulator.task import Task
from visualization.charts import build_clock_chart, build_comparison_chart, build_utilization_chart
from visualization.gantt import build_gantt, task_colors


def test_gantt_uses_segment_durations_and_idle_time():
    result = SimulationEngine([Task("T1", 1, 100_000, 100_000)], SimulationConfig(duration=100_001)).run()
    figure = build_gantt(result)
    bars = [trace for trace in figure.data if trace.type == "bar"]
    busy = next(trace for trace in bars if trace.name == "T1")
    idle = next(trace for trace in bars if trace.name == "Ocioso")
    assert list(busy.base) == [0, 100_000]
    assert list(busy.x) == [1, 1]
    assert list(idle.base) == [1]
    assert list(idle.x) == [99_999]
    assert sum(len(trace.x) for trace in bars) == len(result.segments) == 3


def test_gantt_marks_preemption_resume_and_missed_deadlines():
    tasks = [Task("A", 1, 4, 4), Task("B", 5, 12, 6)]
    result = SimulationEngine(tasks, SimulationConfig("rm", 1, 10)).run()
    figure = build_gantt(result)
    names = [trace.name for trace in figure.data]
    assert "Preempção" in names
    assert "Retomada" in names
    assert "Deadline perdido" in names
    assert "Deadline" in names
    assert result.metrics["missed_deadlines"] == 1


def test_colors_are_consistent_independent_of_input_order():
    assert task_colors(["T1", "T2"]) == task_colors(["T2", "T1"])


def test_clock_plot_has_one_point_per_actual_visit():
    figure = build_clock_chart([0, 1, 100_000])
    assert list(figure.data[0].x) == [0, 1, 2]
    assert list(figure.data[0].y) == [0, 1, 100_000]


def test_auxiliary_charts_use_engine_metrics():
    result = SimulationEngine([Task("A", 1, 4, 4)], SimulationConfig(duration=4)).run()
    utilization = build_utilization_chart(result)
    assert list(utilization.data[0].y) == [25]
    comparison = build_comparison_chart({"edf": result})
    assert list(comparison.data[0].y) == [0]
