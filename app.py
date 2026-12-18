"""Configuração do caso e execução do simulador em duas telas."""

from dataclasses import asdict, replace
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from simulator.engine import SimulationConfig, SimulationEngine
from simulator.io import tasks_from_csv, tasks_from_json
from simulator.task import MAX_TIME, Task
from simulator.validation import hyperperiod, validate_task_set
from visualization.results_page import render_results


EXAMPLES = Path(__file__).resolve().parent / "examples"
CASE_KEYS = (
    "tarefas_basicas",
    "tarefas_eventos_discretos",
    "tarefas_rm_vs_edf",
    "tarefas_preempcao",
    "tarefas_deadline_miss",
    "tarefas_multiprocessador",
    "tarefas_migracao",
)
ALGORITHMS = {"rm": "RM · menor período", "edf": "EDF · menor prazo absoluto"}
SETTINGS = ("scenario_setting", "algorithm_setting", "processors_setting", "duration_setting", "automatic_setting", "policy_setting")
TASK_COLUMNS = {"task_id": "Tarefa", "wcet": "WCET", "period": "Período", "deadline": "Deadline", "offset": "Offset"}


def tasks_frame(tasks: list[Task]) -> pd.DataFrame:
    return pd.DataFrame([asdict(task) for task in tasks]).rename(columns=TASK_COLUMNS)


def tasks_from_editor(frame: pd.DataFrame) -> list[Task]:
    """Valida as células sem arredondar valores fracionários."""
    tasks = []
    for index, row in frame.dropna(how="all").iterrows():
        if pd.isna(row["Tarefa"]) or not str(row["Tarefa"]).strip():
            raise ValueError(f"Linha {index + 1}: informe o nome da tarefa.")
        values = []
        for field in ("WCET", "Período", "Deadline", "Offset"):
            value = row[field]
            if pd.isna(value) or isinstance(value, bool) or int(value) != value:
                raise ValueError(f"Linha {index + 1}: {field} deve ser um número inteiro.")
            values.append(int(value))
        tasks.append(Task(str(row["Tarefa"]).strip(), *values))
    validate_task_set(tasks)
    return tasks


def replace_editor(tasks: list[Task]) -> None:
    state = st.session_state
    state["task_source"] = tasks_frame(tasks)
    # Uma nova chave descarta edições do caso que acabou de ser substituído.
    state["editor_version"] = state.get("editor_version", 0) + 1


def apply_case() -> None:
    state = st.session_state
    source = (EXAMPLES / f"{state['scenario_setting']}.json").read_text(encoding="utf-8-sig")
    recommended = SimulationConfig(**json.loads(source)["recommended"])
    replace_editor(tasks_from_json(source))
    state.update({
        "algorithm_setting": recommended.algorithm,
        "processors_setting": recommended.processors,
        "duration_setting": recommended.duration,
        "automatic_setting": False,
        "policy_setting": recommended.deadline_policy,
    })


def return_to_setup() -> None:
    state = st.session_state
    # Widgets da configuração são removidos enquanto a tela de resultado está aberta.
    state.update(state["saved_settings"])
    replace_editor(state["result"].tasks)
    state["playback_next_tick"] = None
    state["screen"] = "setup"


def execute(tasks: list[Task], config: SimulationConfig, compare: bool) -> None:
    state = st.session_state
    try:
        with st.spinner("Simulando os eventos…"):
            if compare:
                comparison = {
                    algorithm: SimulationEngine(tasks, replace(config, algorithm=algorithm)).run()
                    for algorithm in ALGORITHMS
                }
                result = comparison[config.algorithm]
            else:
                comparison = None
                result = SimulationEngine(tasks, config).run()
    except (ValueError, RuntimeError) as error:
        st.error(str(error))
        return
    state.update({
        "saved_settings": {key: state[key] for key in SETTINGS},
        "result": result,
        "comparison": comparison,
        "comparison_algorithm": config.algorithm,
        "clock_index": 0,
        "playback_next_tick": None,
        "screen": "results",
    })
    st.rerun()


def edit_tasks() -> pd.DataFrame:
    state = st.session_state
    return st.data_editor(
        state["task_source"], key=f"tasks_editor_{state['editor_version']}",
        num_rows="dynamic", hide_index=True, width="stretch",
        column_config={
            "Tarefa": st.column_config.TextColumn("Tarefa", required=True),
            "WCET": st.column_config.NumberColumn("Execução (C)", min_value=1, step=1, required=True,
                                                  help="Quantas unidades de CPU cada instância precisa.", max_value=MAX_TIME),
            "Período": st.column_config.NumberColumn("Período (T)", min_value=1, step=1, required=True,
                                                     help="Intervalo entre liberações.", max_value=MAX_TIME),
            "Deadline": st.column_config.NumberColumn("Prazo (D)", min_value=1, step=1, required=True,
                                                      help="Prazo contado a partir da liberação.", max_value=MAX_TIME),
            "Offset": st.column_config.NumberColumn("Offset (O)", min_value=0, step=1, default=0, required=True,
                                                    help="Instante da primeira liberação.", max_value=MAX_TIME),
        },
    )


def advanced_options() -> None:
    with st.expander("Mais opções"):
        left, right = st.columns(2)
        left.checkbox("Usar hiperperíodo automaticamente", key="automatic_setting",
                      help="Usa o mínimo múltiplo comum dos períodos como horizonte.")
        right.selectbox("Após perder um prazo", ["continue", "drop"], key="policy_setting",
                        format_func={"continue": "Continuar a execução", "drop": "Descartar a instância"}.get)
        uploaded = st.file_uploader("Importar tarefas em CSV", type=["csv"], key="csv_upload")
        left, right = st.columns(2)
        if left.button("Importar tarefas", disabled=uploaded is None):
            try:
                text = uploaded.getvalue().decode("utf-8-sig")
                replace_editor(tasks_from_csv(text))
                st.rerun()
            except (ValueError, UnicodeError) as error:
                st.error(f"Não foi possível importar: {error}")
        right.button("Restaurar o caso selecionado", on_click=apply_case)


def configuration_page() -> None:
    state = st.session_state
    if state["algorithm_setting"] not in ALGORITHMS:
        state["algorithm_setting"] = "rm"
    cases = {key: json.loads((EXAMPLES / f"{key}.json").read_text(encoding="utf-8-sig")) for key in CASE_KEYS}
    st.caption("UFBA · MATA82")
    st.title("Simulador de escalonamento")
    with st.container(border=True, key="setup_panel"):
        case = st.selectbox("Caso de teste", CASE_KEYS, format_func=lambda key: cases[key]["name"],
                            key="scenario_setting", on_change=apply_case)
        st.caption(cases[case]["description"])

        left, middle, right = st.columns([2, 1, 1])
        algorithm = left.selectbox("Algoritmo", list(ALGORITHMS), format_func=ALGORITHMS.get, key="algorithm_setting")
        processors = middle.selectbox("Processadores", [1, 2, 3, 4], key="processors_setting")
        duration = right.number_input("Horizonte", min_value=1, max_value=MAX_TIME, value=None, step=1,
                                      key="duration_setting", disabled=state["automatic_setting"],
                                      help="Instante em que a simulação termina.")
        st.subheader("Tarefas", help="Use a linha vazia para adicionar ou selecione uma linha para remover.")
        edited = edit_tasks()

        problem = None
        try:
            tasks = tasks_from_editor(edited)
            if state["automatic_setting"]:
                duration = hyperperiod(tasks)
                st.caption(f"Horizonte pelo hiperperíodo · {duration:,}".replace(",", "."))
            if duration is None:
                raise ValueError("Informe um horizonte de simulação inteiro.")
            config = SimulationConfig(algorithm, processors, duration, state["policy_setting"])
        except (ValueError, TypeError, OverflowError) as error:
            problem = str(error)
            st.error(problem)

        first, second = st.columns([2, 1])
        run = first.button("Executar simulação", key="run_simulation", type="primary", width="stretch", disabled=bool(problem))
        compare = second.button("Comparar algoritmos", key="run_comparison", width="stretch", disabled=bool(problem))
        advanced_options()
        if run or compare:
            execute(tasks, config, compare)


def main() -> None:
    st.set_page_config(page_title="Simulador de escalonamento · MATA82", page_icon="⏱️", layout="wide")
    st.html("""<style>
        .block-container {max-width: 1100px; padding-top: 1.4rem; padding-bottom: 3rem;}
        h1, h2, h3 {letter-spacing: -.025em;}
        [data-testid="stHeading"] h1 {font-size: 2.35rem; padding: .12rem 0 .5rem;}
        .st-key-setup_panel, .st-key-clock_panel {gap: .65rem;}
        [data-testid="stMetricValue"] {font-variant-numeric: tabular-nums;}
    </style>""")
    state = st.session_state
    if "screen" not in state:
        state.update({"screen": "setup", "scenario_setting": CASE_KEYS[0]})
        apply_case()
    if state["screen"] == "results" and state["result"].config.algorithm not in ALGORITHMS:
        return_to_setup()
    if state["screen"] == "setup":
        configuration_page()
    else:
        result = state["result"]
        comparison = state["comparison"]
        if comparison:
            comparison = {name: run for name, run in comparison.items() if name in ALGORITHMS}
            if state["comparison_algorithm"] not in comparison:
                state["comparison_algorithm"] = result.config.algorithm
                state["clock_index"] = 0
                state["playback_next_tick"] = None
        render_results(result, comparison, return_to_setup)


if __name__ == "__main__":
    main()
