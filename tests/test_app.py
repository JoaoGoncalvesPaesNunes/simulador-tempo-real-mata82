"""Testes da interface Streamlit com sessões reais em AppTest, sem navegador."""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app import tasks_from_editor
from visualization import results_page


APP = Path(__file__).resolve().parents[1] / "app.py"


def test_editor_rejects_fractional_times():
    frame = pd.DataFrame([{"Tarefa": "T1", "WCET": 1.5, "Período": 4, "Deadline": 4, "Offset": 0}])
    with pytest.raises(ValueError, match="inteiro"):
        tasks_from_editor(frame)


def test_app_executes_simulation_and_renders_results():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    app.button(key="run_simulation").click().run()
    assert not app.exception
    result = app.session_state["result"]
    assert (result.config.algorithm, result.config.processors, result.config.duration) == ("rm", 1, 12)
    assert result.metrics["activated_jobs"] == 6
    assert {metric.label: metric.value for metric in app.metric}["Tempo atual"] == "0"


def test_app_compares_algorithms_using_identical_configuration():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.selectbox(key="scenario_setting").set_value("tarefas_rm_vs_edf").run()
    assert not app.exception
    app.button(key="run_comparison").click().run()
    assert not app.exception
    results = app.session_state["comparison"]
    assert set(results) == {"rm", "edf"}
    assert {
        (result.config.processors, result.config.duration, result.config.deadline_policy)
        for result in results.values()
    } == {(1, 35, "continue")}
    assert all(result.tasks == results["rm"].tasks for result in results.values())
    assert {name: result.metrics["missed_deadlines"] for name, result in results.items()} == {
        "rm": 1, "edf": 0,
    }


def test_discrete_example_player_visits_events_in_both_directions():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.selectbox(key="scenario_setting").set_value("tarefas_eventos_discretos").run()
    assert not app.exception
    assert app.number_input(key="duration_setting").value == 300_000
    app.button(key="run_simulation").click().run()
    assert not app.exception
    result = app.session_state["result"]
    assert result.config.algorithm == "edf"
    assert result.config.duration == 300_000
    assert result.clock_times == [0, 1, 100_000, 100_001, 200_000, 200_001, 300_000]
    assert result.metrics["visited_instants"] == 7
    assert result.metrics["unit_step_instants"] == 300_001
    assert result.metrics["processed_events"] == 10
    assert app.session_state["clock_index"] == 0
    assert {metric.label: metric.value for metric in app.metric}["Tempo atual"] == "0"
    assert any(
        "7 instantes visitados" in caption.value and "300.001 com passo de 1" in caption.value
        for caption in app.caption
    )

    for control, index, visible_time in [
        ("next_event", 1, "1"),
        ("next_event", 2, "100.000"),
        ("previous_event", 1, "1"),
        ("last_event", 6, "300.000"),
        ("first_event", 0, "0"),
    ]:
        app.button(key=control).click().run()
        assert not app.exception
        assert app.session_state["clock_index"] == index
        metrics = {metric.label: metric.value for metric in app.metric}
        assert metrics["Tempo atual"] == visible_time
        if index == 2:
            assert metrics["Salto anterior"] == "+99.999"
            events = next(
                table.value for table in app.dataframe
                if list(table.value.columns) == ["Evento", "Instância", "CPU"]
            )
            assert list(zip(events["Evento"], events["Instância"])) == [
                ("Verificação de deadline", "P-J1"),
                ("Ativação", "P-J2"),
                ("Início da execução", "P-J2"),
            ]


def test_automatic_playback_waits_pauses_and_stops(monkeypatch):
    now = 100.0
    monkeypatch.setattr(results_page, "monotonic", lambda: now)
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.selectbox(key="scenario_setting").set_value("tarefas_eventos_discretos").run()
    app.button(key="run_simulation").click().run()
    assert not app.exception
    assert app.session_state["clock_index"] == 0
    assert app.session_state["playback_next_tick"] is None

    app.button(key="toggle_playback").click().run()
    assert not app.exception
    assert app.session_state["playback_next_tick"] == 102.5
    assert "Pausar" in app.button(key="toggle_playback").label

    for now, index, visible_time in [
        (102.49, 0, "0"),
        (102.5, 1, "1"),
        (104.99, 1, "1"),
        (105.0, 2, "100.000"),
    ]:
        app.run()
        assert not app.exception
        assert app.session_state["clock_index"] == index
        assert {metric.label: metric.value for metric in app.metric}["Tempo atual"] == visible_time

    app.button(key="toggle_playback").click().run()
    assert not app.exception
    assert app.session_state["playback_next_tick"] is None
    now = 130.0
    app.run()
    assert not app.exception
    assert app.session_state["clock_index"] == 2

    app.button(key="toggle_playback").click().run()
    assert not app.exception
    assert app.session_state["playback_next_tick"] == 132.5
    app.button(key="last_event").click().run()
    assert not app.exception
    assert app.session_state["clock_index"] == 6
    assert app.session_state["playback_next_tick"] is None

    app.button(key="previous_event").click().run()
    assert not app.exception
    assert app.session_state["clock_index"] == 5
    app.button(key="toggle_playback").click().run()
    assert not app.exception
    now = 132.5
    app.run()
    assert not app.exception
    assert app.session_state["clock_index"] == 6
    assert app.session_state["playback_next_tick"] is None
    assert {metric.label: metric.value for metric in app.metric}["Tempo atual"] == "300.000"


def test_app_upload_accepts_only_csv():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    assert len(app.file_uploader) == 1
    assert [extension.lstrip(".") for extension in app.file_uploader[0].allowed_type] == ["csv"]


def test_return_to_setup_preserves_selected_scenario_and_configuration():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.selectbox(key="scenario_setting").set_value("tarefas_multiprocessador").run()
    assert not app.exception
    app.selectbox(key="policy_setting").set_value("drop").run()
    assert not app.exception
    app.button(key="run_simulation").click().run()
    assert not app.exception
    result = app.session_state["result"]
    assert (result.config.algorithm, result.config.processors, result.config.duration) == ("rm", 2, 12)
    assert result.config.deadline_policy == "drop"
    assert result.metrics["global_utilization"] == 0.75

    app.button(key="back_to_setup").click().run()
    assert not app.exception
    assert app.selectbox(key="scenario_setting").value == "tarefas_multiprocessador"
    assert app.number_input(key="duration_setting").value == 12
    assert app.selectbox(key="policy_setting").value == "drop"
    assert not app.button(key="run_simulation").disabled

    app.button(key="run_simulation").click().run()
    assert not app.exception
    rerun = app.session_state["result"]
    assert rerun.tasks == result.tasks
    assert rerun.config == result.config


def test_app_disables_simulation_when_horizon_is_empty():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.number_input(key="duration_setting").set_value(None).run()
    assert not app.exception
    assert app.button(key="run_simulation").disabled
    assert any("Informe um horizonte" in error.value for error in app.error)
