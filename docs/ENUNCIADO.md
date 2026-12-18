# Enunciado e escopo

Disciplina: **MATA82 — Sistemas em Tempo Real, Universidade Federal da Bahia**. Trabalho em dupla.

## Enunciado original fornecido

> Trabalho em dupla:
>
> Desenvolver (na linguagem de escolha de vocês) um simulador de eventos discretos que recebe em entrada um conjunto de tarefas de tempo real e gera o escalonamento destas tarefas em um ou mais processadores.
>
> Devem usar pelo menos dois algoritmos da escolha de vocês. A implementação deverá incrementar o tempo de evento em evento, ou seja não 'parando' em instante sem evento.

## Requisitos obrigatórios do professor

1. Receber um conjunto de tarefas de tempo real.
2. Produzir seu escalonamento em um ou mais processadores.
3. Disponibilizar pelo menos dois algoritmos.
4. Avançar o relógio diretamente entre eventos.
5. Desenvolver o trabalho em dupla. Os campos de autoria devem ser preenchidos pelos integrantes; isso não é verificável apenas por testes de código.

## Extensões solicitadas para este projeto

Interface Streamlit em português, algoritmos RM e EDF, de uma a quatro CPUs na interface, importação e exportação JSON/CSV, Gantt interativo, logs e evidências dos saltos do relógio, métricas, comparação, exemplos, CLI, scripts Windows, testes e documentação didática para compreensão e apresentação pelos integrantes.

Essas extensões complementam o enunciado; o avanço por eventos é o requisito central. A [matriz de rastreabilidade](VALIDACAO_DOS_RESULTADOS.md) relaciona implementação e testes.

## Critério para eventos discretos

Uma implementação baseada em `tempo += 1` ou em um laço sobre todos os inteiros não satisfaz o enunciado. O motor deste projeto obtém o menor evento válido em uma fila de prioridade e calcula `delta = next_time - current_time`. Os processadores executam esse intervalo inteiro de uma só vez. A quantidade de eventos depende das liberações, deadlines, trocas e conclusões, em vez de depender de cada unidade do horizonte.
