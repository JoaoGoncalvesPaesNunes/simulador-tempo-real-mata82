"""Gráficos auxiliares da comparação e dos saltos do relógio."""

from typing import TYPE_CHECKING

import plotly.graph_objects as go

if TYPE_CHECKING:
    from simulator.engine import SimulationResult


def build_clock_chart(clock_times: list[int]) -> go.Figure:
    """Usa um ponto por instante visitado, nunca um ponto por unidade de tempo."""
    figure = go.Figure(go.Scatter(
        x=list(range(len(clock_times))), y=clock_times, mode="lines+markers",
        line={"color": "#2563eb", "width": 2}, marker={"size": 7},
        hovertemplate="Visita %{x}<br>Relógio = %{y}<extra></extra>",
    ))
    figure.update_layout(
        template="plotly_white", height=320,
        xaxis_title="Ordem da visita", yaxis_title="Relógio (unidades de tempo)",
        margin={"l": 15, "r": 20, "t": 20, "b": 40},
    )
    return figure


def build_utilization_chart(result: "SimulationResult") -> go.Figure:
    utilization = result.metrics["utilization_by_processor"]
    figure = go.Figure(go.Bar(
        x=[f"CPU {processor}" for processor in utilization],
        y=[100 * value for value in utilization.values()],
        marker_color="#2563eb", text=[f"{100 * value:.1f}%" for value in utilization.values()],
        textposition="auto", hovertemplate="%{x}: %{y:.2f}%<extra></extra>",
    ))
    figure.update_layout(
        template="plotly_white", height=280, yaxis={"title": "Utilização (%)", "range": [0, 105]},
        xaxis_title="Processador", margin={"l": 15, "r": 20, "t": 20, "b": 40},
    )
    return figure


def build_comparison_chart(results: dict[str, "SimulationResult"]) -> go.Figure:
    names = [name.upper() for name in results]
    figure = go.Figure(go.Bar(
        x=names, y=[result.metrics["missed_deadlines"] for result in results.values()],
        marker_color=["#2563eb", "#059669", "#d97706"][:len(results)],
        text=[result.metrics["missed_deadlines"] for result in results.values()], textposition="auto",
        hovertemplate="%{x}: %{y} deadlines perdidos<extra></extra>",
    ))
    figure.update_layout(
        template="plotly_white", height=280, yaxis_title="Deadlines perdidos", xaxis_title="Algoritmo",
        margin={"l": 15, "r": 20, "t": 20, "b": 40},
    )
    return figure
