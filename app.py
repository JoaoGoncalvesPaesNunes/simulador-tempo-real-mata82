"""Interface acadêmica em português; toda simulação é delegada ao motor."""

from dataclasses import asdict
from pathlib import Path
import json

import pandas as pd
import streamlit as st

from simulator.engine import SimulationConfig, SimulationEngine, SimulationResult
from simulator.io import (
    load_tasks, records_to_csv, result_to_dict, tasks_from_csv, tasks_from_json,
    tasks_to_csv, tasks_to_json,
)
from simulator.task import Task
from simulator.validation import hyperperiod, theoretical_analysis, validate_task_set
from visualization.charts import build_clock_chart, build_comparison_chart, build_utilization_chart
from visualization.gantt import build_gantt


ROOT = Path(__file__).resolve().parent
ALGORITHMS = {"edf": "EDF · menor deadline absoluto", "rm": "RM · menor período", "dm": "DM · menor deadline relativo"}
TASK_COLUMNS = {"task_id": "Tarefa", "wcet": "WCET", "period": "Período", "deadline": "Deadline", "offset": "Offset"}
METRIC_LABELS = {
    "activated_jobs": "Instâncias ativadas", "completed_jobs": "Instâncias concluídas",
    "on_time_jobs": "Concluídas dentro do prazo", "missed_deadlines": "Deadlines perdidos",
    "evaluated_deadlines": "Deadlines avaliados até o horizonte",
    "deadline_compliance_percent": "Cumprimento dos deadlines avaliados (%)",
    "future_deadline_jobs": "Instâncias com deadline após o horizonte",
    "incomplete_jobs": "Instâncias incompletas no encerramento", "dropped_jobs": "Instâncias descartadas",
    "average_response_time": "Tempo médio de resposta (concluídas)",
    "max_response_time": "Maior tempo de resposta (concluídas)",
    "average_waiting_time": "Tempo médio de espera (todas as instâncias)",
    "preemptions": "Preempções", "migrations": "Migrações", "global_utilization": "Utilização global (%)",
    "processed_events": "Eventos válidos processados da fila",
    "visited_instants": "Instantes distintos visitados", "clock_advances": "Avanços do relógio",
    "average_clock_jump": "Salto médio do relógio", "max_clock_jump": "Maior salto do relógio",
    "unit_step_instants": "Instantes em uma abordagem unitária (0 até H)",
    "instant_reduction_percent": "Redução dos instantes visitados (%)",
    "theoretical_utilization": "Utilização teórica das tarefas (C/T)",
}
STATE_LABELS = {
    "ready": "Aguardando", "running": "Executando", "preempted": "Preemptada",
    "completed": "Concluída", "dropped": "Descartada",
}


def format_number(value: float | int | None, percent: bool = False) -> str:
    if value is None:
        return "Sem observações"
    text = f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".") + ("%" if percent else "")


def tasks_frame(tasks: list[Task]) -> pd.DataFrame:
    return pd.DataFrame([asdict(task) for task in tasks]).rename(columns=TASK_COLUMNS)


def tasks_from_editor(frame: pd.DataFrame) -> list[Task]:
    """Não arredonda valores fracionários e ignora somente linhas totalmente vazias."""
    tasks = []
    for index, row in frame.dropna(how="all").iterrows():
        if pd.isna(row["Tarefa"]) or not str(row["Tarefa"]).strip():
            raise ValueError(f"Linha {index + 1}: informe o nome da tarefa.")
        values = []
        for field in ["WCET", "Período", "Deadline", "Offset"]:
            value = row[field]
            if pd.isna(value) or isinstance(value, bool) or int(value) != value:
                raise ValueError(f"Linha {index + 1}: {field} deve ser um número inteiro.")
            values.append(int(value))
        tasks.append(Task(str(row["Tarefa"]).strip(), *values))
    validate_task_set(tasks)
    return tasks


def replace_tasks(tasks: list[Task], recommended: dict | None = None) -> None:
    st.session_state["task_source"] = tasks_frame(tasks)
    st.session_state["editor_version"] += 1
    if recommended:
        for field, key in [("algorithm", "algorithm_setting"), ("processors", "processors_setting"),
                           ("duration", "duration_setting"), ("deadline_policy", "policy_setting")]:
            if field in recommended:
                st.session_state[key] = recommended[field]
        st.session_state["automatic_setting"] = False
    st.rerun()


def initialize_state() -> None:
    if "duration_setting" not in st.session_state:
        st.session_state["duration_setting"] = 40
    if "task_source" not in st.session_state:
        default_file = ROOT / "examples" / "tarefas_basicas.json"
        tasks = load_tasks(default_file) if default_file.exists() else [
            Task("T1", 1, 4, 4), Task("T2", 2, 5, 5), Task("T3", 2, 10, 10),
        ]
        st.session_state["task_source"] = tasks_frame(tasks)
        st.session_state["editor_version"] = 0


def setup_page() -> None:
    st.set_page_config(page_title="Tempo Real · Simulador MATA82", page_icon="⏱️", layout="wide")
    st.markdown("""<style>
        .block-container {padding-top: 2rem; max-width: 1450px;}
        [data-testid="stMetric"] {background: #f8fafc; padding: 1rem; border: 1px solid #e2e8f0; border-radius: 10px;}
        [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {color: #0f172a;}
        h1, h2, h3 {letter-spacing: -.025em;}
        div.stButton > button[kind="primary"] {font-weight: 600;}
    </style>""", unsafe_allow_html=True)
    st.caption("UFBA · MATA82 · SISTEMAS EM TEMPO REAL")
    st.title("Simulador de escalonamento")
    st.markdown("Explore **RM, EDF e DM** em processadores idênticos. O relógio avança diretamente entre eventos da simulação.")


def input_panel() -> tuple[list[Task] | None, str | None]:
    st.subheader("Conjunto de tarefas")
    with st.expander("Carregar um cenário ou importar tarefas"):
        examples = sorted((ROOT / "examples").glob("*.json"))
        left, right = st.columns(2)
        with left:
            if examples:
                selected = st.selectbox("Cenário predefinido", examples,
                                        format_func=lambda path: path.stem.replace("tarefas_", "").replace("_", " ").capitalize())
                if st.button("Carregar exemplo", width="stretch"):
                    try:
                        content = json.loads(selected.read_text(encoding="utf-8-sig"))
                        recommended = content.get("recommended", {}) if isinstance(content, dict) else {}
                        replace_tasks(load_tasks(selected), recommended)
                    except (ValueError, OSError) as error:
                        st.error(str(error))
                try:
                    content = json.loads(selected.read_text(encoding="utf-8-sig"))
                    if isinstance(content, dict):
                        description = content.get("description", content.get("descricao", ""))
                        if description:
                            st.caption(description)
                except (ValueError, OSError):
                    pass
        with right:
            uploaded = st.file_uploader("Arquivo JSON ou CSV", type=["json", "csv"])
            if st.button("Importar arquivo", disabled=uploaded is None, width="stretch"):
                try:
                    text = uploaded.getvalue().decode("utf-8-sig")
                    tasks = tasks_from_csv(text) if uploaded.name.lower().endswith(".csv") else tasks_from_json(text)
                    replace_tasks(tasks)
                except (ValueError, UnicodeError) as error:
                    st.error(f"Não foi possível importar: {error}")
        st.caption("Carregar exemplo também aplica o algoritmo, os processadores e o horizonte recomendados. Colunas dos arquivos: task_id, wcet, period, deadline, offset. O JSON aceita uma lista ou um objeto com a chave tasks.")

    edited = st.data_editor(
        st.session_state["task_source"], key=f"tasks_editor_{st.session_state['editor_version']}",
        num_rows="dynamic", hide_index=True, width="stretch",
        column_config={
            "Tarefa": st.column_config.TextColumn("Tarefa", required=True, help="Identificador único de cada tarefa."),
            "WCET": st.column_config.NumberColumn("WCET", min_value=1, step=1, required=True, help="Execução necessária por instância."),
            "Período": st.column_config.NumberColumn("Período", min_value=1, step=1, required=True),
            "Deadline": st.column_config.NumberColumn("Deadline relativo", min_value=1, step=1, required=True),
            "Offset": st.column_config.NumberColumn("Offset", min_value=0, step=1, required=True, default=0),
        },
    )
    st.caption("Edite as células, adicione uma linha no fim ou selecione uma linha para removê-la. Todos os tempos são inteiros na mesma unidade.")
    try:
        return tasks_from_editor(edited), None
    except (ValueError, TypeError, OverflowError) as error:
        return None, str(error)


def configuration(tasks: list[Task] | None) -> tuple[SimulationConfig | None, str | None]:
    with st.sidebar:
        st.header("Configuração")
        algorithm = st.selectbox("Algoritmo", list(ALGORITHMS), format_func=ALGORITHMS.get, key="algorithm_setting")
        processors = st.selectbox("Quantidade de processadores", [1, 2, 3, 4], key="processors_setting")
        automatic = st.checkbox("Usar hiperperíodo automaticamente", value=False, key="automatic_setting")
        selected_duration = st.number_input("Horizonte de simulação", min_value=1,
                                            value=None, step=1, key="duration_setting",
                                            disabled=automatic, help="O intervalo de ativações é [0, H). Deadlines e conclusões em H são avaliados.")
        duration = int(selected_duration) if selected_duration is not None else 1
        horizon_error = "Informe um horizonte de simulação inteiro." if selected_duration is None and not automatic else None
        if automatic and tasks:
            duration = hyperperiod(tasks)
            st.info(f"Hiperperíodo: {format_number(duration)} unidades")
            if duration > 1_000_000_000:
                horizon_error = "O hiperperíodo supera o limite automático de 1 bilhão. Escolha um horizonte manual adequado."
        policy = st.selectbox("Após perder um deadline", ["continue", "drop"],
                              format_func=lambda value: {"continue": "Continuar a execução", "drop": "Descartar a instância atrasada"}[value], key="policy_setting")
        st.divider()
        st.caption("Escalonamento global preemptivo. Custos de preempção e migração iguais a zero.")
        st.caption("Um hiperperíodo observado não constitui garantia geral, especialmente com offsets, deadlines arbitrários ou trabalho pendente.")
    if horizon_error:
        return None, horizon_error
    try:
        return SimulationConfig(algorithm, processors, duration, policy), None
    except ValueError as error:
        return None, str(error)


def execute(tasks: list[Task], config: SimulationConfig, compare: bool) -> None:
    try:
        with st.spinner("Processando os eventos e calculando as métricas…"):
            if compare:
                results = {
                    algorithm: SimulationEngine(tasks, SimulationConfig(algorithm, config.processors, config.duration, config.deadline_policy)).run()
                    for algorithm in ["rm", "edf", "dm"]
                }
                st.session_state["comparison"] = results
                st.session_state["result"] = results[config.algorithm]
            else:
                st.session_state["result"] = SimulationEngine(tasks, config).run()
        st.success("Comparação concluída. Veja a aba Comparação." if compare else "Simulação concluída.")
    except (ValueError, RuntimeError) as error:
        st.error(f"Não foi possível executar a simulação: {error}")


def jobs_frame(result: SimulationResult) -> pd.DataFrame:
    rows = []
    for job in result.jobs:
        state = getattr(job.state, "value", str(job.state))
        observed_end = job.end_time if job.end_time is not None else result.config.duration
        rows.append({
            "Tarefa": job.task.task_id, "Instância": job.job_id, "Ativação": job.release_time,
            "Deadline absoluto": job.absolute_deadline, "Início": job.start_time,
            "Conclusão": job.completion_time, "Execução realizada": job.executed_time,
            "Execução restante": job.remaining_time, "Estado": STATE_LABELS.get(state, state),
            "Processador atual": job.processor_id, "Preempções": job.preemptions, "Migrações": job.migrations,
            "Deadline perdido": "Sim" if job.deadline_missed else "Não",
            "Deadline após horizonte": "Sim" if job.absolute_deadline > result.config.duration else "Não",
            "Espera observada": observed_end - job.release_time - job.executed_time,
            "Tempo de resposta": job.completion_time - job.release_time if job.completion_time is not None else None,
        })
    return pd.DataFrame(rows)


def event_frame(result: SimulationResult) -> pd.DataFrame:
    return pd.DataFrame([{
        "Nº": event.sequence, "Tempo": event.time, "Evento": event.event_type,
        "Tarefa": event.task_id or "—", "Instância": event.job_id or "—",
        "Processador": f"CPU {event.processor_id}" if event.processor_id is not None else "Sem processador",
        "Categoria": "Evento da fila" if event.category == "future" else "Ocorrência derivada",
        "Descrição": event.description,
    } for event in result.events])


def render_metrics(result: SimulationResult) -> None:
    metrics = result.metrics
    columns = st.columns(4)
    columns[0].metric("Instâncias ativadas", metrics["activated_jobs"])
    columns[1].metric("Concluídas", metrics["completed_jobs"])
    columns[2].metric("Deadlines perdidos", metrics["missed_deadlines"])
    columns[3].metric("Cumprimento dos deadlines", format_number(metrics["deadline_compliance_percent"], True))


def metric_records(result: SimulationResult) -> list[dict]:
    """Rótulos legíveis também no CSV; valores numéricos continuam exportáveis."""
    rows = []
    for key, label in METRIC_LABELS.items():
        value = result.metrics.get(key)
        if key == "global_utilization" and value is not None:
            value *= 100
        rows.append({"Métrica": label, "Valor": value})
    for processor, idle in result.metrics["idle_time_by_processor"].items():
        rows.append({"Métrica": f"Tempo ocioso · CPU {processor}", "Valor": idle})
        rows.append({"Métrica": f"Utilização · CPU {processor} (%)",
                     "Valor": result.metrics["utilization_by_processor"][processor] * 100})
    return rows


def render_result(result: SimulationResult) -> None:
    st.caption(f"Resultado armazenado · {result.config.algorithm.upper()} · {result.config.processors} CPU(s) · H = {result.config.duration} · "
               f"política: {'continuar' if result.config.deadline_policy == 'continue' else 'descartar'}. Execute novamente para aplicar alterações nas entradas.")
    render_metrics(result)
    gantt_tab, metrics_tab, events_tab, clock_tab, export_tab = st.tabs([
        "Escalonamento", "Instâncias e métricas", "Registro de eventos", "Relógio discreto", "Exportação",
    ])
    with gantt_tab:
        st.plotly_chart(build_gantt(result), width="stretch", key="main_gantt")
        st.caption("Barras representam intervalos [início, fim). Cinza = ociosidade; borda vermelha = instância que perdeu o deadline. "
                   "Os marcadores de deadline ficam na última CPU usada pela instância, ou na CPU 1 caso ela ainda não tenha executado.")
        if not result.jobs:
            st.info("Nenhuma tarefa foi ativada antes do horizonte. Os processadores permaneceram ociosos.")
    with metrics_tab:
        st.subheader("Instâncias individuais")
        st.dataframe(jobs_frame(result), hide_index=True, width="stretch")
        st.caption("Uma instância incompleta com deadline futuro ainda não representa uma perda. O estado e a perda de deadline são registrados separadamente.")
        left, right = st.columns([3, 2])
        with left:
            rows = []
            for key, label in METRIC_LABELS.items():
                value = result.metrics.get(key)
                if key == "global_utilization" and value is not None:
                    value *= 100
                rows.append({"Métrica": label, "Valor": format_number(value)})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        with right:
            st.plotly_chart(build_utilization_chart(result), width="stretch", key="utilization")
            st.dataframe(pd.DataFrame([
                {"Processador": f"CPU {processor}", "Tempo ocioso": idle,
                 "Utilização (%)": 100 * result.metrics["utilization_by_processor"][processor]}
                for processor, idle in result.metrics["idle_time_by_processor"].items()
            ]), hide_index=True, width="stretch")
        st.info("Cumprimento = conclusões no prazo entre as instâncias com deadline ≤ H / instâncias ativadas com deadline ≤ H. "
                "Resposta considera somente instâncias concluídas; espera considera todas as instâncias até conclusão, descarte ou horizonte.")
    with events_tab:
        st.subheader("Registro de eventos")
        st.caption("Eventos da fila são liberações, conclusões, verificações de deadline e encerramento. Início, preempção, retomada, migração e ociosidade são ocorrências derivadas.")
        frame = event_frame(result)
        if not frame.empty:
            filters = st.columns(3)
            types = filters[0].multiselect("Tipo de evento", sorted(frame["Evento"].unique()), key="event_types")
            tasks = filters[1].multiselect("Tarefa", sorted(frame["Tarefa"].unique()), key="event_tasks")
            processors = filters[2].multiselect("Processador", sorted(frame["Processador"].unique()), key="event_processors")
            for field, selected in [("Evento", types), ("Tarefa", tasks), ("Processador", processors)]:
                if selected:
                    frame = frame[frame[field].isin(selected)]
        st.dataframe(frame, hide_index=True, width="stretch")
        st.caption(f"{len(frame)} registros exibidos. Eventos inválidos de conclusão são descartados e não provocam visitas do relógio.")
    with clock_tab:
        st.subheader("O relógio salta de evento em evento")
        times = result.clock_times
        # Limita somente a apresentação de texto; o download conserva todas as visitas.
        preview = times if len(times) <= 80 else times[:40] + [None] + times[-10:]
        st.code(" → ".join("…" if time is None else str(time) for time in preview), language=None)
        columns = st.columns(3)
        columns[0].metric("Eventos válidos processados", result.metrics["processed_events"])
        columns[1].metric("Instantes distintos visitados", result.metrics["visited_instants"])
        columns[2].metric("Instantes com passo unitário", format_number(result.metrics["unit_step_instants"]))
        columns = st.columns(3)
        columns[0].metric("Avanços do relógio", result.metrics["clock_advances"])
        columns[1].metric("Salto médio", format_number(result.metrics["average_clock_jump"]))
        columns[2].metric("Maior salto", format_number(result.metrics["max_clock_jump"]))
        st.plotly_chart(build_clock_chart(times), width="stretch", key="clock")
        st.info(f"Redução dos instantes visitados: {format_number(result.metrics['instant_reduction_percent'], True)} em relação a visitar todos os inteiros de 0 até H. "
                "Vários eventos podem ocorrer na mesma visita. Os saltos são determinados pela fila, sem incrementar o tempo em unidades fixas.")
        st.caption("O instante 0 é a origem e H é o encerramento; ambos podem aparecer mesmo sem execução. Essa comparação conta instantes, não mede tempo de desempenho do programa.")
    with export_tab:
        st.subheader("Exportar os resultados desta execução")
        st.caption("Os downloads usam o conjunto de tarefas e as configurações do resultado armazenado.")
        serialized = result_to_dict(result)
        row = st.columns(3)
        row[0].download_button("Resultado completo · JSON", json.dumps(serialized, ensure_ascii=False, indent=2),
                               f"resultado_{result.config.algorithm}.json", "application/json", width="stretch")
        row[1].download_button("Tarefas · JSON", tasks_to_json(result.tasks), "tarefas.json", "application/json", width="stretch")
        row[2].download_button("Tarefas · CSV", tasks_to_csv(result.tasks), "tarefas.csv", "text/csv", width="stretch")
        row = st.columns(3)
        row[0].download_button("Registro de eventos · CSV", records_to_csv([asdict(event) for event in result.events]),
                               "eventos.csv", "text/csv", width="stretch")
        row[1].download_button("Segmentos · CSV", records_to_csv([asdict(segment) for segment in result.segments]),
                               "segmentos.csv", "text/csv", width="stretch")
        row[2].download_button("Instâncias · CSV", jobs_frame(result).to_csv(index=False), "instancias.csv", "text/csv", width="stretch")
        row = st.columns(3)
        row[0].download_button("Métricas · JSON", json.dumps(result.metrics, ensure_ascii=False, indent=2),
                               "metricas.json", "application/json", width="stretch")
        row[1].download_button("Métricas · CSV", records_to_csv(metric_records(result)),
                               "metricas.csv", "text/csv", width="stretch")
        row[2].download_button("Saltos do relógio · CSV", records_to_csv([{"visit": index, "time": time} for index, time in enumerate(times)]),
                               "relogio.csv", "text/csv", width="stretch")


def render_comparison(results: dict[str, SimulationResult] | None) -> None:
    if not results:
        st.info("Use Comparar algoritmos para executar RM, EDF e DM com as mesmas tarefas e configurações.")
        return
    first = next(iter(results.values()))
    st.caption(f"Comparação armazenada · {len(first.tasks)} tarefas · {first.config.processors} CPU(s) · H = {first.config.duration} · "
               f"política: {'continuar' if first.config.deadline_policy == 'continue' else 'descartar'}.")
    rows = []
    for name, result in results.items():
        metric = result.metrics
        rows.append({
            "Algoritmo": name.upper(), "Deadlines perdidos": metric["missed_deadlines"],
            "Cumprimento (%)": metric["deadline_compliance_percent"], "Resposta média": metric["average_response_time"],
            "Ociosidade total": sum(metric["idle_time_by_processor"].values()),
            "Preempções": metric["preemptions"], "Migrações": metric["migrations"],
            "Utilização global (%)": metric["global_utilization"] * 100,
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.plotly_chart(build_comparison_chart(results), width="stretch", key="comparison_chart")
    misses = {name.upper(): result.metrics["missed_deadlines"] for name, result in results.items()}
    if len(set(misses.values())) == 1:
        st.info(f"Os três algoritmos registraram {next(iter(misses.values()))} perda(s) neste horizonte. "
                "Observe também a ordem dos segmentos, o tempo de resposta e as preempções; uma igualdade nesta métrica não implica escalonamentos idênticos.")
    else:
        st.info("Perdas observadas: " + "; ".join(f"{name}: {count}" for name, count in misses.items()) + ". "
                "RM ordena por período, DM por deadline relativo e EDF por deadline absoluto de cada instância. "
                "As diferenças decorrem das prioridades e das tarefas deste cenário; estes resultados não estabelecem superioridade geral.")
    for name, result in results.items():
        st.plotly_chart(build_gantt(result, f"{name.upper()} · mesmo cenário"), width="stretch", key=f"compare_gantt_{name}")
    st.download_button("Exportar comparação completa · JSON", json.dumps(
        {name: result_to_dict(result) for name, result in results.items()}, ensure_ascii=False, indent=2,
    ), "comparacao.json", "application/json")


def render_theory(tasks: list[Task] | None, config: SimulationConfig | None) -> None:
    st.subheader("Como interpretar os resultados")
    st.markdown("""
    **Tarefa** é a especificação periódica; **instância (job)** é cada ativação concreta.
    O **WCET (C)** é a execução necessária, o **período (T)** separa liberações,
    o **deadline relativo (D)** é contado desde a ativação e o **offset (O)** define a primeira ativação.
    O deadline absoluto de uma instância é sua ativação mais D.

    **RM** atribui maior prioridade a períodos menores. **DM** usa deadlines relativos menores.
    **EDF** prioriza o deadline absoluto mais próximo. Todos são preemptivos neste projeto.
    Em várias CPUs, a seleção é global; jobs já selecionados mantêm sua CPU sempre que possível.
    """)
    if tasks and config:
        analysis = theoretical_analysis(tasks, config.processors)
        columns = st.columns(3)
        columns[0].metric("Utilização teórica Σ C/T", format_number(analysis["utilization"]))
        columns[1].metric("Hiperperíodo MMC(T)", format_number(hyperperiod(tasks)))
        columns[2].metric("Limite clássico RM", format_number(analysis["rm_bound"]))
        if analysis["applicable"]:
            st.success("Hipóteses do teste adotado atendidas: uma CPU, tarefas periódicas independentes e preemptivas, deadlines implícitos e offsets zero.")
            st.write("RM: " + ("a condição suficiente de utilização foi satisfeita." if analysis["rm_sufficient"]
                                else "o limite suficiente não foi satisfeito; isso, por si só, não prova inviabilidade."))
            st.write("EDF: " + ("U ≤ 1, condição necessária e suficiente sob estas hipóteses." if analysis["edf_feasible"]
                                 else "U > 1: a demanda excede a capacidade de uma CPU sob estas hipóteses."))
        else:
            st.warning("Testes clássicos não aplicáveis: " + analysis["reason"])
    st.markdown("""
    O limite RM é **n × (2^(1/n) − 1)** e constitui condição suficiente, não necessária.
    O teste EDF **U ≤ 1** exige as hipóteses indicadas acima; não deve ser transferido
    automaticamente para múltiplos processadores ou deadlines diferentes dos períodos.

    Sistemas **hard** exigem cumprimento de todos os deadlines; sistemas **firm** descartam o valor
    de resultados atrasados; sistemas **soft** toleram atrasos com degradação da qualidade.
    A opção de descarte deste simulador modela a decisão de abandonar uma instância atrasada.

    A simulação observa um horizonte finito. Uma execução sem perdas demonstra o comportamento
    naquele intervalo. Garantias gerais dependem das hipóteses e de análise matemática apropriada.
    """)


def main() -> None:
    setup_page()
    initialize_state()
    tasks, input_error = input_panel()
    config, config_error = configuration(tasks)
    error = input_error or config_error
    if error:
        st.error(error)
    left, right, _ = st.columns([2, 2, 3])
    if left.button("Executar simulação", type="primary", width="stretch", disabled=bool(error)):
        execute(tasks, config, compare=False)
    if right.button("Comparar algoritmos", width="stretch", disabled=bool(error)):
        execute(tasks, config, compare=True)
    st.divider()
    simulation_tab, comparison_tab, theory_tab = st.tabs(["Simulação", "Comparação", "Fundamentação"])
    with simulation_tab:
        result = st.session_state.get("result")
        if result:
            if tasks != result.tasks or config != result.config:
                st.warning("As entradas atuais diferem das usadas neste resultado. Clique em Executar simulação para atualizar os resultados.")
            render_result(result)
        else:
            st.info("Cadastre as tarefas, configure o cenário e clique em Executar simulação.")
    with comparison_tab:
        comparison = st.session_state.get("comparison")
        if comparison:
            compared = next(iter(comparison.values()))
            if tasks != compared.tasks or config is None or (
                config.processors, config.duration, config.deadline_policy
            ) != (compared.config.processors, compared.config.duration, compared.config.deadline_policy):
                st.warning("As entradas atuais diferem das usadas nesta comparação. Clique em Comparar algoritmos para atualizá-la.")
        render_comparison(comparison)
    with theory_tab:
        render_theory(tasks, config)
    st.caption("MATA82 · Projeto acadêmico em dupla · Motor de eventos discretos implementado em Python")


if __name__ == "__main__":
    main()
