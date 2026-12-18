"""Resultados e navegação pelos instantes reais registrados pelo motor."""

from collections.abc import Callable, Iterable
import json
from time import monotonic

import pandas as pd
import streamlit as st

from simulator.engine import SimulationResult
from simulator.event import EventRecord
from simulator.io import records_to_csv, result_to_dict, tasks_to_csv, tasks_to_json
from simulator.validation import theoretical_analysis
from visualization.gantt import build_gantt


PLAYBACK_SECONDS = 2.5


def number(value: int | float | None) -> str:
    if value is None:
        return "—"
    formatted = f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def percentage(value: float | None) -> str:
    return "—" if value is None else f"{number(value)}%"


def move_clock(index: int) -> None:
    st.session_state.update({"clock_index": index, "playback_next_tick": None})


def toggle_playback() -> None:
    state = st.session_state
    state["playback_next_tick"] = (
        None if state.get("playback_next_tick") is not None else monotonic() + PLAYBACK_SECONDS
    )


def advance_playback(last: int) -> None:
    """Reproduz uma visita da lista do motor quando chega o horário da tela."""
    state = st.session_state
    scheduled = state.get("playback_next_tick")
    if scheduled is None:
        return
    now = monotonic()
    if now < scheduled:
        return
    state["clock_index"] = min(state["clock_index"] + 1, last)
    if state["clock_index"] == last:
        state["playback_next_tick"] = None
    else:
        next_tick = scheduled + PLAYBACK_SECONDS
        # Se o navegador atrasar, retome a cadência sem pular visitas.
        state["playback_next_tick"] = next_tick if next_tick > now else now + PLAYBACK_SECONDS


def render_clock(result: SimulationResult) -> int:
    """Avançar um índice significa visitar o próximo instante, não somar 1 ao tempo."""
    times = result.clock_times
    index = st.session_state["clock_index"]
    current = times[index]
    last = len(times) - 1
    playing = st.session_state.get("playback_next_tick") is not None

    with st.container(border=True, key="clock_panel"):
        st.subheader("Relógio de eventos")
        clock, jump, visit = st.columns(3)
        clock.metric("Tempo atual", number(current))
        jump.metric("Salto anterior", f"+{number(current - times[index - 1])}" if index else "—")
        visit.metric("Visita", f"{number(index + 1)} / {number(len(times))}")

        first, previous, following, auto, end = st.columns([1, 1, 1.6, 1.6, 1.4])
        controls = (
            ("Início", "first_event", 0, index == 0),
            ("Anterior", "previous_event", index - 1, index == 0),
            ("Próximo evento", "next_event", index + 1, index == last),
        )
        for col, (label, key, target, disabled) in zip((first, previous, following), controls):
            col.button(label, key=key, on_click=move_clock, args=(target,), disabled=disabled, width="stretch")
        auto.button("Pausar" if playing else f"Reproduzir {PLAYBACK_SECONDS:g} s".replace(".", ","),
                    key="toggle_playback", type="primary", on_click=toggle_playback, disabled=index == last,
                    width="stretch", help="Avança um instante por vez. Os eventos simultâneos aparecem juntos.")
        end.button("Ir para o fim", key="last_event", on_click=move_clock, args=(last,),
                   disabled=index == last, width="stretch")

        if index < last:
            next_time = times[index + 1]
            st.markdown(f"**Próximo salto**  {number(current)} → {number(next_time)}  (+{number(next_time - current)})")
        else:
            st.markdown("**Fim da simulação.**")

        start, stop = (0, len(times)) if len(times) <= 14 else (max(0, index - 4), min(len(times), index + 6))
        sequence = [f"**{number(time)}**" if pos == index else number(time)
                    for pos, time in enumerate(times[start:stop], start)]
        st.caption(" → ".join((["…"] if start else []) + sequence + (["…"] if stop < len(times) else [])))
        st.caption(
            f"{number(len(times))} instantes visitados · "
            f"{number(result.metrics['unit_step_instants'])} com passo de 1 · "
            f"{number(result.metrics['processed_events'])} eventos da fila"
        )
    return current


def event_frame(events: Iterable[EventRecord]) -> pd.DataFrame:
    columns = ["Tempo", "Evento", "Tarefa", "Instância", "CPU", "Origem", "Descrição"]
    return pd.DataFrame([
        (event.time, event.event_type, event.task_id, event.job_id, event.processor_id,
         "Fila" if event.category == "future" else "Ocorrência", event.description)
        for event in events
    ], columns=columns)


def render_timeline(result: SimulationResult, current: int) -> None:
    chart, events = st.columns([5, 3], gap="large")
    with chart:
        st.subheader("Escalonamento")
        figure = build_gantt(result)
        figure.update_layout(
            title=None, height=max(260, 180 + 42 * result.config.processors),
            margin={"l": 12, "r": 16, "t": 25, "b": 45},
            legend={"orientation": "h", "x": 0, "y": -0.32},
        )
        figure.update_traces(textangle=0, selector={"type": "bar"})
        figure.add_vline(x=current, line_width=2, line_dash="dash", line_color="#0f172a")
        st.plotly_chart(figure, width="stretch", key="timeline")
    with events:
        st.subheader(f"Eventos em {number(current)}")
        here = event_frame(event for event in result.events if event.time == current)
        if here.empty:
            st.caption("Instante inicial da simulação.")
        else:
            st.dataframe(here[["Evento", "Instância", "CPU"]], hide_index=True, width="stretch", height=194)


def render_playback(result: SimulationResult) -> None:
    """Atualiza apenas o relógio, o Gantt e os eventos durante a reprodução."""
    playing = st.session_state.get("playback_next_tick") is not None

    @st.fragment(run_every=PLAYBACK_SECONDS if playing else None)
    def playback_fragment() -> None:
        advance_playback(len(result.clock_times) - 1)
        # Reconfigura o timer ao iniciar, pausar, navegar manualmente ou chegar ao fim.
        if playing != (st.session_state.get("playback_next_tick") is not None):
            st.rerun()
        render_timeline(result, render_clock(result))

    playback_fragment()


def comparison_table(results: dict[str, SimulationResult]) -> str:
    st.dataframe(pd.DataFrame([{
        "Algoritmo": name.upper(),
        "Prazos perdidos": result.metrics["missed_deadlines"],
        "Cumprimento": percentage(result.metrics["deadline_compliance_percent"]),
        "Preempções": result.metrics["preemptions"],
        "Migrações": result.metrics["migrations"],
    } for name, result in results.items()]), hide_index=True, width="stretch")
    return st.radio("Algoritmo em exibição", list(results), format_func=str.upper,
                    horizontal=True, key="comparison_algorithm", on_change=move_clock, args=(0,))


def render_details(result: SimulationResult, comparison: dict[str, SimulationResult] | None) -> None:
    with st.expander("Registro completo de eventos"):
        frame = event_frame(result.events)
        left, middle, right = st.columns(3)
        filters = (
            ("Evento", left.multiselect("Tipo de evento", sorted(frame["Evento"].unique()))),
            ("Tarefa", middle.multiselect("Tarefa", sorted(frame["Tarefa"].dropna().unique()))),
            ("CPU", right.multiselect("Processador", sorted(frame["CPU"].dropna().unique()), format_func=lambda cpu: f"CPU {int(cpu)}")),
        )
        for column, values in filters:
            if values:
                frame = frame[frame[column].isin(values)]
        st.dataframe(frame, hide_index=True, width="stretch")
    with st.expander("Instâncias, métricas e exportação"):
        jobs_tab, metrics_tab, export_tab = st.tabs(["Instâncias", "Métricas", "Exportação"])
        with jobs_tab:
            st.dataframe(pd.DataFrame([{
                "Instância": job.job_id, "Ativação": job.release_time,
                "Prazo": job.absolute_deadline, "Conclusão": job.completion_time,
                "Perdeu o prazo": "Sim" if job.deadline_missed else "Não",
                "Prazo após o horizonte": "Sim" if job.absolute_deadline > result.config.duration else "Não",
            } for job in result.jobs]), hide_index=True, width="stretch")
        with metrics_tab:
            metrics = result.metrics
            for label, value in [
                ("Instâncias ativadas", metrics["activated_jobs"]),
                ("Prazos avaliados", metrics["evaluated_deadlines"]),
                ("Resposta média das concluídas", metrics["average_response_time"]),
                ("Espera média", metrics["average_waiting_time"]),
                ("Preempções", metrics["preemptions"]),
                ("Migrações", metrics["migrations"]),
                ("Maior salto do relógio", metrics["max_clock_jump"]),
            ]:
                st.text(f"{label} · {number(value)}")
            st.dataframe(pd.DataFrame([
                {"CPU": cpu, "Ociosidade": idle, "Utilização": percentage(100 * metrics["utilization_by_processor"][cpu])}
                for cpu, idle in metrics["idle_time_by_processor"].items()
            ]), hide_index=True, width="stretch")
            theory = theoretical_analysis(result.tasks, result.config.processors)
            st.caption(f"Utilização teórica Σ C/T = {number(theory['utilization'])}. {theory['reason']}")
            if theory["applicable"]:
                rm = "condição suficiente atendida" if theory["rm_sufficient"] else "limite suficiente ultrapassado"
                edf = "U ≤ 1" if theory["edf_feasible"] else "U > 1"
                st.caption(f"RM · limite {number(theory['rm_bound'])}, {rm}. EDF · {edf}.")
        with export_tab:
            render_export(result, comparison)


def render_export(result: SimulationResult, comparison: dict[str, SimulationResult] | None) -> None:
    formats = {
        "Resultado completo (JSON)": "resultado.json", "Tarefas (JSON)": "tarefas.json",
        "Tarefas (CSV)": "tarefas.csv", "Eventos (CSV)": "eventos.csv", "Segmentos (CSV)": "segmentos.csv",
        "Instâncias (CSV)": "instancias.csv", "Métricas (JSON)": "metricas.json",
        "Métricas (CSV)": "metricas.csv", "Relógio (CSV)": "relogio.csv",
    }
    if comparison:
        formats["Comparação completa (JSON)"] = "comparacao.json"
    filename = formats[st.selectbox("Dados para baixar", list(formats))]
    if filename == "tarefas.json":
        data = tasks_to_json(result.tasks)
    elif filename == "tarefas.csv":
        data = tasks_to_csv(result.tasks)
    elif filename == "comparacao.json":
        data = json.dumps({name: result_to_dict(run) for name, run in comparison.items()}, ensure_ascii=False, indent=2)
    elif filename == "metricas.json":
        data = json.dumps(result.metrics, ensure_ascii=False, indent=2)
    elif filename == "resultado.json":
        data = json.dumps(result_to_dict(result), ensure_ascii=False, indent=2)
    else:
        records = {
            "eventos.csv": lambda: result.events,
            "segmentos.csv": lambda: result.segments,
            "instancias.csv": lambda: result_to_dict(result)["jobs"],
            "metricas.csv": lambda: ({"metrica": key, "valor": value} for key, value in result.metrics.items()),
            "relogio.csv": lambda: ({"visita": index, "tempo": time} for index, time in enumerate(result.clock_times, 1)),
        }[filename]()
        data = records_to_csv(records)
    st.download_button("Baixar arquivo", data, filename, "text/csv" if filename.endswith(".csv") else "application/json")


def render_results(result: SimulationResult, comparison: dict[str, SimulationResult] | None,
                   on_back: Callable[[], None]) -> None:
    heading, back = st.columns([4, 1.4], vertical_alignment="center")
    heading.title("Comparação de algoritmos" if comparison else "Resultado da simulação")
    back.button("Voltar à configuração", key="back_to_setup", on_click=on_back, width="stretch")
    if comparison:
        result = comparison[comparison_table(comparison)]
    config = result.config
    metrics = result.metrics
    cpus = "CPU" if config.processors == 1 else "CPUs"
    st.caption(f"{config.algorithm.upper()} · {config.processors} {cpus} · Horizonte {number(config.duration)}")
    st.markdown(f"**{number(metrics['completed_jobs'])} concluídas** · **{number(metrics['missed_deadlines'])} prazos perdidos** · "
                f"Cumprimento {percentage(metrics['deadline_compliance_percent'])}")
    render_playback(result)
    if st.toggle("Ver detalhes e exportação", key="show_result_details"):
        render_details(result, comparison)
