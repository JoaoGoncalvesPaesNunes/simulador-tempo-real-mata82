"""Testes da interface Streamlit com sessões reais em AppTest, sem navegador."""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app import tasks_from_editor


APP = Path(__file__).resolve().parents[1] / "app.py"


def test_editor_rejects_fractional_times():
    frame = pd.DataFrame([{"Tarefa": "T1", "WCET": 1.5, "Período": 4, "Deadline": 4, "Offset": 0}])
    with pytest.raises(ValueError, match="inteiro"):
        tasks_from_editor(frame)


def test_app_executes_simulation_and_renders_results():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not app.exception
    next(button for button in app.button if button.label == "Executar simulação").click().run()
    assert not app.exception
    result = app.session_state["result"]
    assert result.config.duration == 40
    assert result.metrics["activated_jobs"] > 0
    assert any(metric.label == "Instâncias ativadas" for metric in app.metric)


def test_app_compares_algorithms_using_identical_configuration():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    next(button for button in app.button if button.label == "Comparar algoritmos").click().run()
    assert not app.exception
    results = app.session_state["comparison"]
    assert set(results) == {"rm", "edf", "dm"}
    assert len({(result.config.processors, result.config.duration, result.config.deadline_policy)
                for result in results.values()}) == 1
    assert all(result.tasks == results["rm"].tasks for result in results.values())


def test_loading_discrete_example_applies_recommended_horizon():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    scenario = next(select for select in app.selectbox if select.label == "Cenário predefinido")
    scenario.set_value(APP.parent / "examples" / "tarefas_eventos_discretos.json").run()
    next(button for button in app.button if button.label == "Carregar exemplo").click().run()
    assert not app.exception
    next(button for button in app.button if button.label == "Executar simulação").click().run()
    assert not app.exception
    result = app.session_state["result"]
    assert result.config.duration == 300_000
    assert result.clock_times == [0, 1, 100_000, 100_001, 200_000, 200_001, 300_000]


def test_app_warns_when_configuration_changes_after_running():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    next(button for button in app.button if button.label == "Executar simulação").click().run()
    app.number_input(key="duration_setting").set_value(50).run()
    assert not app.exception
    assert any("entradas atuais diferem" in warning.value for warning in app.warning)
    assert app.session_state["result"].config.duration == 40


def test_app_disables_simulation_when_horizon_is_empty():
    app = AppTest.from_file(str(APP), default_timeout=30).run()
    app.number_input(key="duration_setting").set_value(None).run()
    assert not app.exception
    assert next(button for button in app.button if button.label == "Executar simulação").disabled
    assert any("Informe um horizonte" in error.value for error in app.error)
