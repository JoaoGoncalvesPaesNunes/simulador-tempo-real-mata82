"""Diagrama de Gantt baseado em segmentos [início, fim), sem passos unitários."""

from collections import defaultdict
from typing import TYPE_CHECKING

import plotly.graph_objects as go
from plotly.colors import qualitative

if TYPE_CHECKING:
    from simulator.engine import SimulationResult


def task_colors(task_ids: list[str]) -> dict[str, str]:
    """Mantém cores determinísticas para um mesmo conjunto de tarefas."""
    palette = qualitative.Dark24
    return {name: palette[index % len(palette)] for index, name in enumerate(sorted(task_ids))}


def build_gantt(result: "SimulationResult", title: str | None = None) -> go.Figure:
    """Representa execução, ociosidade, deadlines, preempções e retomadas."""
    figure = go.Figure()
    colors = task_colors([task.task_id for task in result.tasks])
    groups: dict[str | None, list] = defaultdict(list)
    last_processor: dict[str, int] = {}
    missed = {job.job_id for job in result.jobs if job.deadline_missed}
    for segment in result.segments:
        if segment.end <= segment.start:
            continue
        groups[segment.task_id].append(segment)
        if segment.job_id:
            last_processor[segment.job_id] = segment.processor_id

    # Cada barra representa um segmento inteiro, independentemente de sua duração.
    for task_id in [None, *sorted(colors)]:
        segments = groups.get(task_id, [])
        if not segments:
            continue
        custom = [
            [
                segment.task_id or "Ocioso",
                segment.job_id or "—",
                segment.processor_id,
                segment.start,
                segment.end,
                segment.end - segment.start,
                segment.absolute_deadline if segment.absolute_deadline is not None else "—",
            ]
            for segment in segments
        ]
        figure.add_trace(go.Bar(
            name=task_id or "Ocioso",
            orientation="h",
            x=[segment.end - segment.start for segment in segments],
            base=[segment.start for segment in segments],
            y=[f"CPU {segment.processor_id}" for segment in segments],
            text=[segment.job_id or "Ocioso" for segment in segments],
            textposition="inside",
            insidetextanchor="middle",
            customdata=custom,
            marker={
                "color": colors.get(task_id, "#e2e8f0"),
                "line": {
                    "color": ["#dc2626" if segment.job_id in missed else "#ffffff" for segment in segments],
                    "width": [3 if segment.job_id in missed else 1 for segment in segments],
                },
            },
            hovertemplate=(
                "<b>%{customdata[0]} · %{customdata[1]}</b><br>"
                "Processador: CPU %{customdata[2]}<br>"
                "Início: %{customdata[3]}<br>Fim: %{customdata[4]}<br>"
                "Duração: %{customdata[5]}<br>Deadline absoluto: %{customdata[6]}"
                "<extra></extra>"
            ),
        ))

    for is_missed, label, symbol, color in [
        (False, "Deadline", "line-ns-open", "#475569"),
        (True, "Deadline perdido", "diamond", "#dc2626"),
    ]:
        jobs = [job for job in result.jobs if job.absolute_deadline <= result.config.duration
                and job.deadline_missed == is_missed]
        if not jobs:
            continue
        figure.add_trace(go.Scatter(
            name=label,
            mode="markers",
            x=[job.absolute_deadline for job in jobs],
            y=[f"CPU {last_processor.get(job.job_id, 1)}" for job in jobs],
            customdata=[[job.job_id, job.absolute_deadline] for job in jobs],
            marker={"symbol": symbol, "size": 15, "color": color, "line": {"width": 2}},
            hovertemplate=f"<b>{label}</b><br>%{{customdata[0]}}<br>Instante: %{{customdata[1]}}<extra></extra>",
        ))

    for fragment, label, symbol, color in [
        ("preemp", "Preempção", "x", "#111827"),
        ("retom", "Retomada", "triangle-right", "#16a34a"),
        ("migra", "Migração", "star", "#9333ea"),
    ]:
        events = [event for event in result.events if fragment in str(event.event_type).casefold()
                  and event.processor_id is not None]
        if events:
            figure.add_trace(go.Scatter(
                name=label,
                mode="markers",
                x=[event.time for event in events],
                y=[f"CPU {event.processor_id}" for event in events],
                customdata=[[event.job_id or "—", event.description] for event in events],
                marker={"symbol": symbol, "size": 10, "color": color},
                hovertemplate=f"<b>{label}</b><br>%{{customdata[0]}}<br>Tempo: %{{x}}<br>%{{customdata[1]}}<extra></extra>",
            ))

    figure.update_layout(
        title=title or f"Escalonamento · {result.config.algorithm.upper()}",
        barmode="overlay",
        bargap=0.3,
        height=max(330, 175 + 75 * result.config.processors),
        template="plotly_white",
        font={"family": "Arial, sans-serif", "size": 13},
        margin={"l": 20, "r": 35, "t": 65, "b": 50},
        legend={"orientation": "h", "y": -0.25, "x": 0},
        hovermode="closest",
        xaxis={"title": "Tempo (unidades)", "range": [0, result.config.duration], "rangemode": "tozero", "showgrid": True},
        yaxis={"title": "Processador", "categoryorder": "array",
               "categoryarray": [f"CPU {index}" for index in range(result.config.processors, 0, -1)]},
    )
    return figure
