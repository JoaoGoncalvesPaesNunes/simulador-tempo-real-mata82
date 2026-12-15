# Arquitetura e prova do avanço por eventos

## Separação de responsabilidades

```mermaid
flowchart TD
    INPUT[JSON / CSV / tabela editável] --> VALID[Validação de tarefas]
    VALID --> TASK[Task: especificação periódica]
    TASK --> ENGINE[SimulationEngine]
    POLICY[RM / EDF / DM] --> ENGINE
    ENGINE <--> QUEUE[EventQueue: heapq]
    ENGINE --> JOB[Jobs e processadores]
    ENGINE --> RESULT[SimulationResult]
    JOB --> RESULT
    RESULT --> METRICS[Métricas]
    RESULT --> GUI[Streamlit e Plotly]
    RESULT --> CLI[CLI e exportação JSON/CSV]
```

O motor não importa Streamlit nem Plotly. Ele conhece tarefas, jobs, CPUs e uma interface de política de prioridades. A GUI e a CLI apenas constroem as entradas, chamam o mesmo motor e apresentam os resultados. RM, EDF e DM não implementam relógios próprios.

## Entidades

| Entidade | Papel |
|---|---|
| `Task` | Especificação imutável: nome, C, T, D e O |
| `Job` | Estado mutável de uma liberação: restante, execução, prazos e contadores |
| `Event` | Acontecimento futuro com instante, tipo, identificadores e versão |
| `EventQueue` | Heap dos eventos futuros, com desempate determinístico |
| `Processor` | CPU que contém no máximo um job em execução |
| `Segment` | Intervalo imutável de execução ou ociosidade de uma CPU |
| `EventRecord` | Registro de evento processado ou ocorrência derivada |
| `SimulationConfig` | Algoritmo, CPUs, horizonte e tratamento de atrasos |
| `SimulationResult` | Tarefas, configuração, jobs finais, segmentos, registro, relógio e métricas |

Uma tarefa pode produzir vários jobs. O identificador `T1-J2` distingue a segunda liberação de T1, inclusive se `T1-J1` ainda existir.

## Eventos futuros e ocorrências derivadas

A fila contém somente os quatro tipos que possuem instante previsto: **liberação**, **conclusão**, **deadline** e **encerramento**. Preempções e retomadas não são adivinhadas antecipadamente: surgem de uma decisão de prioridade depois de processar eventos e entram no registro como ocorrências. Migração, ociosidade e perda de deadline também são registradas conforme acontecem.

Cada evento inclui os identificadores necessários; os campos sem aplicação ficam ausentes. Uma conclusão identifica job, CPU e versão de execução. O encerramento não precisa identificar tarefa.

## Um ciclo do motor

1. Remover eventos de conclusão obsoletos antes de escolher o próximo instante.
2. Obter o menor instante válido na fila.
3. Atualizar os jobs que executaram desde o relógio anterior: `remaining -= delta` e `executed += delta`.
4. Atribuir ao relógio o instante do evento, sem passos intermediários.
5. Retirar os eventos simultâneos e processá-los na ordem definida.
6. Se não for encerramento, selecionar os jobs de maior prioridade e atribuí-los às CPUs.
7. Programar novas conclusões para execuções que começaram ou retomaram.

```mermaid
sequenceDiagram
    participant M as Motor
    participant Q as Fila heapq
    participant C as CPUs
    participant P as Política
    M->>Q: remover conclusões inválidas do topo
    M->>Q: menor instante válido
    Q-->>M: próximo t
    M->>C: executar delta = t - relógio
    M->>M: relógio = t
    M->>Q: retirar lote no instante t
    M->>M: conclusões → deadlines → liberações → fim
    M->>P: selecionar até m jobs
    P-->>M: jobs em ordem de prioridade
    M->>C: manter, preemptar, iniciar ou retomar
    M->>Q: programar novas conclusões
```

Não há `range(horizonte)` nem `relógio += 1` no motor. A duração numérica do salto não determina uma quantidade de iterações. Uma CPU ociosa por 99999 unidades gera um intervalo, não 99999 registros.

## Simultaneidade e fronteiras

O relógio começa em zero. Liberações são admitidas em `[0,H)`, portanto não se cria um job novo no instante final. Conclusões e deadlines em H são processados antes do encerramento.

No mesmo instante, a ordem é:

1. **Conclusões:** finalizar jobs que acabaram e liberar as CPUs.
2. **Deadlines:** registrar o prazo e marcar perda apenas se o job ainda não concluiu; a política de descarte pode removê-lo.
3. **Liberações:** criar jobs e agendar seu deadline e a próxima liberação da tarefa.
4. **Encerramento:** fechar os segmentos e devolver o resultado.

Uma única nova decisão ocorre depois do lote, evitando decisões artificiais entre eventos simultâneos. Por exemplo, concluir e liberar em `t=4` não produz uma interrupção intermediária inexistente. Conclusão em `t=4` para deadline 4 é atendida porque a conclusão é processada primeiro.

## Conclusões antigas e versões

Suponha B começar em 0 com C=5: sua conclusão prevista é 5. Em 2, B é preemptado com restante 3. O evento antigo em 5 deixa de representar sua execução. A cada interrupção/início, um contador de versão muda. O motor só aceita uma conclusão se job, CPU e versão ainda correspondem à execução atual.

Se B retomar em 4, uma nova conclusão é prevista para 7. O evento antigo em 5 será descartado antes do avanço, quando atingir o topo. Se não existir outro evento válido em 5, o relógio não visitará 5. O teste de invalidação confere o restante e os instantes visitados.

## Seleção e atribuição em múltiplas CPUs

As políticas ordenam todos os jobs elegíveis. Os primeiros m formam o conjunto escolhido. Não existe uma fila privada com prioridades diferentes por CPU.

O motor preserva na mesma CPU os jobs escolhidos que já estão executando. Os que saem do conjunto são preemptados. Depois, os escolhidos que ainda não executam recebem primeiro sua CPU anterior, se livre; caso contrário, a menor CPU disponível. Isso conserva prioridades e evita mover uma execução que já poderia continuar no lugar.

Os identificadores dos jobs são únicos. Um job escolhido é atribuído uma única vez, e uma CPU aceita apenas uma atribuição. O tempo restante é reduzido somente enquanto o job ocupa uma CPU. Segmentos fecham em troca, conclusão, descarte ou fim; não precisam quebrar em cada deadline ou liberação sem troca.

## Métricas e exportações

As métricas são calculadas a partir dos jobs, segmentos, registros e sequência do relógio. A ociosidade explícita permite verificar `ocupado + ocioso = H` para cada CPU. O resultado serializado inclui a configuração, permitindo saber como os números foram produzidos.

O Gantt usa diretamente os segmentos `[start,end)`. Não amostra o tempo e não reconstrói resultados a partir de uma malha. As tabelas de jobs e eventos mostram os mesmos identificadores, para confrontar visualização, exportação e motor.

## Complexidade e limites práticos

A fila insere e remove eventos em `O(log E)`. A política ordena os jobs prontos a cada decisão, uma opção simples e didática; com J jobs prontos, isso custa `O(J log J)`. O projeto não pretende otimizar cargas de milhões de jobs.

A proteção de recursos se baseia no número previsto de liberações. Ela impede gerar resultados excessivos por engano sem transformar o motor em uma simulação por passos. Um período de 100000 pode ser muito barato se produzir poucos eventos; um horizonte de 100000 com centenas de tarefas de período 1 pode ser caro.

Os limites atuais são 200 tarefas, 50000 jobs previstos e `10^12` para cada parâmetro temporal e horizonte. Um backlog extenso pode tornar a ordenação dos ativos custosa mesmo antes desses limites. A GUI oferece de uma a quatro CPUs; o núcleo admite até 64 para experimentos pela CLI/API. As decisões teóricas utilizam soma racional exata, evitando garantias baseadas em arredondamento.

O modelo considera prioridades, execução e prazos. Não inclui custos de troca, bloqueios, compartilhamento de recursos, cache ou diferenças entre CPUs. Essas escolhas estão documentadas como hipóteses e devem ser mencionadas na apresentação.
