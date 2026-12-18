# Simulador de eventos discretos

Trabalho em dupla de **MATA82 — Sistemas em Tempo Real (UFBA)**. O simulador recebe tarefas periódicas, escalona suas instâncias com RM ou EDF em até quatro CPUs e avança de evento em evento.

## Como rodar no Windows

Com Python **3.11 ou superior** instalado, dê dois cliques em `executar.bat`. No PowerShell, abra a pasta do projeto e execute `.\executar.bat`. O script prepara o ambiente `.venv`, instala Streamlit e Plotly quando necessário e abre o simulador. Se o navegador não abrir, use o endereço mostrado no terminal. Encerre com `Ctrl+C`.

## Como usar

1. Edite a tabela de tarefas. Preencha o **WCET (C)**, o **período (T)**, o **prazo relativo (D)** e o **offset (O)**. Esses campos representam, respectivamente, a execução exigida, o intervalo entre liberações, o prazo contado desde a liberação e o instante da primeira liberação.
2. Escolha de uma a quatro CPUs e informe o horizonte. **RM** dá prioridade ao menor período. **EDF** dá prioridade ao menor prazo absoluto, calculado como `liberação + D`.
3. Execute a simulação. O Gantt mostra quem executa em cada CPU. Use os botões manuais para percorrer os eventos, **Reproduzir 2,5 s** para avançar um instante por vez, **Pausar** para examinar a visita e **Ir para o fim** para mostrar o encerramento.

Ao vencer um prazo com a instância pendente, o simulador conta uma perda. A instância continua concorrendo pelo processador.

## Demonstração dos saltos

Deixe apenas a tarefa abaixo na tabela. Use **EDF**, uma CPU e horizonte **300.000**.

| Tarefa | C | T | D | O |
|---|---:|---:|---:|---:|
| P | 1 | 100000 | 100000 | 0 |

Após executar, avance duas vezes a partir de zero. O relógio passa por `0 → 1 → 100000`. No segundo avanço, ele salta 99.999 unidades. A sequência completa é `0 → 1 → 100000 → 100001 → 200000 → 200001 → 300000`.

## Onde está a simulação

Procure `EVENTOS DISCRETOS` em [simulador.py](simulador.py). A fila de prioridade organiza liberações e prazos. O motor também considera as conclusões previstas nas CPUs e o fim da simulação. Ele salta ao menor instante, debita o intervalo da execução em andamento e trata juntos os eventos simultâneos antes de escalonar novamente. A reprodução usa os instantes já registrados pelo motor.

| Arquivo | Função |
|---|---|
| [app.py](app.py) | Interface Streamlit, relógio e Gantt |
| [simulador.py](simulador.py) | Motor, regras de prioridade e registro de eventos |
| [requirements.txt](requirements.txt) | Dependências Streamlit e Plotly |
| [executar.bat](executar.bat) | Preparo do ambiente e início no Windows |
