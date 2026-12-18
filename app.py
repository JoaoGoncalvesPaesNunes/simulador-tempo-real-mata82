"""Interface mínima para o simulador de eventos discretos."""

from time import monotonic

import plotly.graph_objects as go
import streamlit as st

from simulador import Resultado, Tarefa, simular


INTERVALO = 2.5
TAREFAS_INICIAIS = [
    {"nome": "T1", "c": 1, "t": 4, "d": 4, "o": 0},
    {"nome": "T2", "c": 2, "t": 6, "d": 6, "o": 0},
]


def inteiro(valor: int) -> str:
    """Formata um instante em português para exibir no relógio."""
    return f"{valor:,}".replace(",", ".")


def tela_configuracao() -> None:
    st.title("Simulador de escalonamento")
    entrada = st.session_state.get("entrada", {})
    col_algoritmo, col_cpus, col_horizonte = st.columns(3)
    algoritmos = ["RM", "EDF"]
    algoritmo = col_algoritmo.selectbox(
        "Algoritmo", algoritmos, index=algoritmos.index(entrada.get("algoritmo", "RM")), key="algoritmo",
    )
    cpus = col_cpus.selectbox("Processadores", [1, 2, 3, 4], index=entrada.get("cpus", 1) - 1, key="processadores")
    horizonte = col_horizonte.number_input(
        "Horizonte", min_value=1, value=entrada.get("horizonte", 12), step=1, key="horizonte",
    )

    st.subheader("Tarefas")
    st.caption("Edite as células ou use a última linha para adicionar uma tarefa.")
    quadro = st.data_editor(
        entrada.get("tarefas", TAREFAS_INICIAIS), key="tarefas", num_rows="dynamic", hide_index=True, width="stretch",
        column_config={
            "nome": st.column_config.TextColumn("Nome", required=True),
            "c": st.column_config.NumberColumn("Execução (C)", min_value=1, step=1, required=True),
            "t": st.column_config.NumberColumn("Período (T)", min_value=1, step=1, required=True),
            "d": st.column_config.NumberColumn("Prazo (D)", min_value=1, step=1, required=True),
            "o": st.column_config.NumberColumn("Primeira liberação (O)", min_value=0, step=1, default=0, required=True),
        },
    )

    if st.button("Executar simulação", key="executar", type="primary"):
        try:
            tarefas = [Tarefa(**linha) for linha in quadro]
            resultado = simular(tarefas, algoritmo.lower(), cpus, horizonte)
        except (ValueError, TypeError) as erro:
            st.error(str(erro))
            return

        st.session_state.update(
            entrada={"tarefas": quadro, "algoritmo": algoritmo, "cpus": cpus, "horizonte": horizonte},
            resultado=resultado,
            indice=0,
            proxima_visita=None,
        )
        st.rerun()


def mover_relogio(indice: int) -> None:
    st.session_state.update(indice=indice, proxima_visita=None)


def alternar_reproducao() -> None:
    estado = st.session_state
    estado.proxima_visita = monotonic() + INTERVALO if estado.proxima_visita is None else None


def avancar_reproducao(ultimo: int) -> None:
    """Avança uma posição na lista de eventos quando chega a hora da tela."""
    estado = st.session_state
    agendado = estado.proxima_visita
    agora = monotonic()
    if agendado is None or agora < agendado:
        return
    if estado.indice + 1 >= ultimo:
        mover_relogio(ultimo)
    else:
        estado.indice += 1
        seguinte = agendado + INTERVALO
        estado.proxima_visita = seguinte if seguinte > agora else agora + INTERVALO


def gantt(resultado: Resultado, tempo: int, cpus: int, horizonte: int) -> go.Figure:
    """Desenha uma barra por segmento de execução ou ociosidade."""
    figura = go.Figure()
    grupos = {}
    for segmento in resultado.segmentos:
        grupos.setdefault(segmento.tarefa, []).append(segmento)
    for tarefa, segmentos in grupos.items():
        figura.add_bar(
            name=tarefa or "Ocioso",
            orientation="h",
            y=[f"CPU {s.cpu}" for s in segmentos],
            base=[s.inicio for s in segmentos],
            x=[s.fim - s.inicio for s in segmentos],
            text=[s.instancia or "" for s in segmentos],
            textposition="inside",
            marker_color="#d5dce5" if tarefa is None else None,
            customdata=[(s.inicio, s.fim) for s in segmentos],
            hovertemplate="%{y}<br>[%{customdata[0]}, %{customdata[1]})<extra>%{fullData.name}</extra>",
        )
    figura.add_vline(x=tempo, line_dash="dash", line_color="#172b4d")
    figura.update_layout(
        barmode="overlay", height=230 + 28 * cpus,
        margin={"l": 8, "r": 8, "t": 8, "b": 24},
        xaxis={"title": "Tempo", "range": [0, horizonte]},
        yaxis={"categoryorder": "array", "categoryarray": [f"CPU {cpu}" for cpu in range(cpus, 0, -1)]},
        legend={"orientation": "h"},
    )
    return figura


def tela_resultado(resultado: Resultado) -> None:
    estado = st.session_state
    entrada = estado.entrada
    st.title(f"Resultado · {entrada['algoritmo']}")
    if st.button("Voltar à configuração", key="voltar"):
        del estado["resultado"]
        estado.proxima_visita = None
        st.rerun()

    st.caption(f"{resultado.concluidas} concluídas · {resultado.perdidos} prazos perdidos")
    instantes = resultado.instantes
    ultimo = len(instantes) - 1
    reproduzindo = estado.proxima_visita is not None

    @st.fragment(run_every=INTERVALO if reproduzindo else None)
    def relogio() -> None:
        avancar_reproducao(ultimo)
        # Atualiza o timer quando a reprodução começa ou termina.
        if reproduzindo != (estado.proxima_visita is not None):
            st.rerun()

        indice = estado.indice
        tempo = instantes[indice]
        st.subheader(f"Tempo {inteiro(tempo)}")
        visita = f"Visita {inteiro(indice + 1)} de {inteiro(len(instantes))}"
        if indice:
            visita += f" · salto anterior +{inteiro(tempo - instantes[indice - 1])}"
        st.caption(visita)

        proximo, reproduzir, fim = st.columns(3)
        proximo.button("Próximo evento", key="proximo_evento", type="primary", disabled=indice == ultimo,
                       on_click=mover_relogio, args=(min(indice + 1, ultimo),))
        reproduzir.button("Pausar" if reproduzindo else "Reproduzir 2,5 s", key="reproduzir", disabled=indice == ultimo,
                          on_click=alternar_reproducao)
        fim.button("Ir para o fim", key="ir_para_o_fim", disabled=indice == ultimo,
                   on_click=mover_relogio, args=(ultimo,))

        grafico, eventos = st.columns([3, 2])
        with grafico:
            st.plotly_chart(gantt(resultado, tempo, entrada["cpus"], entrada["horizonte"]), key="gantt", width="stretch")
        with eventos:
            st.subheader("Eventos do instante")
            st.text("\n".join(resultado.eventos.get(tempo, [])) or "Nenhum evento.")

    relogio()


def main() -> None:
    st.set_page_config(page_title="Simulador de escalonamento", layout="wide")
    resultado = st.session_state.get("resultado")
    if resultado is None:
        tela_configuracao()
    else:
        tela_resultado(resultado)


if __name__ == "__main__":
    main()
