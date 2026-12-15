# Fundamentação teórica

## Sistemas em tempo real

Um resultado pode estar logicamente correto e ainda chegar tarde demais para ser útil. Em um sistema em tempo real, o instante da resposta faz parte da especificação. Isso não significa simplesmente executar o mais rápido possível: é necessário atender aos limites de tempo definidos para cada operação.

Em **hard real-time**, perder um prazo viola uma exigência rígida do sistema. Em **firm real-time**, um resultado atrasado perde seu valor e pode ser descartado. Em **soft real-time**, atrasos degradam a qualidade, mas resultados posteriores ainda podem ter utilidade. O simulador registra perdas objetivamente e permite continuar ou descartar um job atrasado. Essa escolha é uma simplificação de tratamento de atrasos; não transforma a simulação em uma certificação de um sistema real.

## Tarefa periódica e instância

Uma tarefa é uma especificação recorrente. Uma instância, ou **job**, é uma ativação concreta. A tarefa T1 com período 4 pode liberar T1-J1 em 0, T1-J2 em 4 e T1-J3 em 8. Cada job tem restante, deadline e estado próprios. Se o job anterior ainda não acabou, as instâncias coexistem.

| Parâmetro | Significado | Exemplo |
|---|---|---|
| C ou WCET | Pior tempo de execução; neste modelo é o tempo efetivamente exigido | 2 |
| T | Período entre liberações | 5 |
| D | Deadline relativo à liberação | 4 |
| O | Offset, primeira liberação | 1 |

Para o job de número `k`, começando em 1:

```text
liberação r_k = O + (k - 1) × T
deadline absoluto d_k = r_k + D
```

No exemplo, o primeiro job é liberado em 1 e vence em 5; o segundo é liberado em 6 e vence em 10. Um deadline implícito tem `D=T`; um deadline restrito tem `D<=T`; um deadline arbitrário pode ser maior que T.

**Conclusão no prazo** significa `completion_time <= absolute_deadline`. Concluir exatamente em 5 para um deadline em 5 atende ao prazo.

## Preempção, prioridade e migração

Um job é preemptado quando deixa de executar antes de terminar para ceder a CPU. Seu tempo restante é preservado. Uma retomada é sua volta à execução. Uma migração ocorre quando um job que já executou passa a outra CPU; a primeira atribuição não conta como migração.

Prioridade fixa depende de uma propriedade da tarefa e permanece igual entre suas instâncias. Prioridade dinâmica depende da instância. O escalonador é preemptivo e sem custo de troca: no instante de uma liberação, pode interromper imediatamente um job de menor prioridade. Os desempates deste projeto usam liberação, identificador e número do job, para que a mesma entrada produza o mesmo resultado.

## RM e EDF

**Rate Monotonic** favorece o menor período. **Earliest Deadline First** favorece o menor deadline absoluto entre jobs prontos. Sob o modelo clássico de tarefas periódicas independentes, preemptivas, com deadlines implícitos, execução limitada por C e uma CPU, o limite suficiente de RM é `n × (2^(1/n) - 1)`. Ultrapassá-lo deixa o teste inconclusivo; não prova falha. No mesmo modelo, EDF é escalonável se e somente se `Σ(C/T) <= 1`. São resultados teóricos sujeitos a hipóteses, distintos de observar uma execução finita. Referência: [Liu e Layland, 1973](https://web.cs.wpi.edu/~cs502/f07/Papers/Liu%20%26%20Layland%2C%20Real-time%20Scheduling.pdf).

No código, todas as tarefas são independentes, sem bloqueio e com preempção permitida. A análise clássica da aplicação usa uma condição conservadora adicional: offsets iguais a zero. Quando os critérios de aplicabilidade não forem satisfeitos, a interface deve informar a razão em vez de aplicar automaticamente as fórmulas como garantias.

## Deadline Monotonic

**Deadline Monotonic** favorece o menor deadline relativo. RM e DM coincidem quando `D=T` para todas as tarefas. Para deadlines distintos dos períodos, as ordens podem diferir. A justificativa clássica de DM como atribuição ótima de prioridades fixas pressupõe o modelo uniprocessado apropriado com deadlines restritos; não é uma garantia para deadlines arbitrários ou escalonamento global. Referência: [Audsley, Burns, Richardson e Wellings, 1991](https://www.sciencedirect.com/science/article/pii/S1474667017512835).

Exemplo próprio: A tem `C=1,T=4,D=4`; B tem `C=1,T=8,D=2`. RM prefere A por seu período; DM prefere B por seu deadline relativo. EDF compara os prazos absolutos dos jobs disponíveis, podendo mudar a ordem conforme suas liberações.

## Utilização teórica e utilização observada

A demanda média teórica das tarefas é:

```text
U = Σ (C_i / T_i)
```

No código, `total_utilization` soma razões com `fractions.Fraction`, evitando que arredondamento decida incorretamente um teste no limite. A decisão de EDF compara a razão exata com 1. A decisão suficiente de RM usa a equivalência `(1+U/n)^n <= 2`, também exata; o limite com raiz é convertido em número decimal apenas para exibição.

É uma razão, não um percentual: `U=0,75` equivale a 75% de uma CPU. Com várias CPUs, U pode ser maior que 1. Por exemplo, quatro tarefas `C=2,T=5` somam `U=1,6`.

A ocupação observada depende do horizonte e dos offsets:

```text
utilização da CPU p = tempo ocupado em p / H
utilização global = soma dos tempos ocupados / (m × H)
ociosidade da CPU p = H - tempo ocupado em p
```

A análise `U<=m` é apenas uma condição necessária de capacidade média no modelo de m CPUs, sem provar escalonabilidade global. O simulador não aplica o limite de RM nem o critério uniprocessado de EDF a várias CPUs.

## Hiperperíodo

O hiperperíodo é o mínimo múltiplo comum dos períodos:

```text
H_hiper = mmc(T_1, T_2, ..., T_n)
```

Para períodos 4, 5 e 10, o valor é 20. Nesse intervalo, os padrões de liberações periódicas sem offsets completam um ciclo. Entretanto, repetir as liberações não basta para garantir repetição do estado do sistema. Offsets, deadlines maiores que períodos e trabalho pendente podem atravessar a fronteira. Analisar um único hiperperíodo nessas condições pode esconder perdas posteriores. Períodos primos grandes também podem produzir um hiperperíodo enorme; a opção automática tem proteção de recursos.

## Escalonamento global em múltiplos processadores

Todos os jobs prontos compartilham uma fila lógica. Em cada decisão, selecionam-se até m jobs de maior prioridade, para m CPUs idênticas. Um job selecionado que já está executando mantém a CPU. Os outros ocupam CPUs livres, com preferência pela CPU anterior quando possível. Isso evita migrações desnecessárias.

Uma instância é sequencial e executa em no máximo uma CPU por vez. Instâncias diferentes de uma mesma tarefa podem executar em paralelo. O modelo permite essa coexistência e não impõe uma trava por tarefa. Cada processador executa no máximo um job. Preempção e migração custam zero; se houvesse custo real, a demanda e os prazos observados poderiam mudar.

## Simulação de eventos discretos e fila de prioridade

Um evento representa uma mudança relevante em um instante: liberação, conclusão, verificação de deadline ou encerramento. Uma fila de prioridade permite encontrar o menor instante sem ordenar a lista toda a cada inserção. O projeto utiliza `heapq`; inserção e remoção do menor elemento custam `O(log E)`, com E eventos armazenados.

O relógio passa ao próximo evento válido e a execução restante é atualizada pelo intervalo entre os dois instantes. Para `C=1,T=100000`, pode saltar de 1 a 100000 sem simular os 99998 inteiros intermediários. A CPU ficou ociosa nesse intervalo e isso é registrado como um segmento, não como milhares de registros.

Eventos futuros diferem de ocorrências derivadas. Uma liberação é colocada antecipadamente na fila. Uma preempção é consequência da decisão tomada após processá-la e vai para o registro. Uma conclusão prevista pode perder validade se o job for preemptado; versões impedem que ela conclua o job incorretamente ou gere um salto fictício.

## Definição das métricas

| Métrica | Definição e população |
|---|---|
| Ativados | Jobs liberados em `[0,H)` |
| Concluídos | Jobs que terminaram até H, inclusive |
| Concluídos no prazo | Concluídos com fim menor ou igual ao deadline, mesmo que o deadline seja posterior a H |
| Deadlines avaliados | Jobs ativados com deadline absoluto `<=H` |
| Perdas de deadline | Jobs não concluídos quando seu deadline é verificado |
| Cumprimento de deadlines | Jobs pontuais entre os deadlines avaliados / total de deadlines avaliados |
| Deadlines futuros | Jobs ativados com deadline absoluto `>H`, completos ou não |
| Incompletos | Jobs que não terminaram e não foram descartados até H |
| Descartados | Jobs removidos pela política de descartar no deadline |
| Resposta | `fim - liberação`, somente para jobs concluídos |
| Espera | `fim observado - liberação - execução efetiva`, para todos os ativados |
| Fim observado | Conclusão, descarte ou H, conforme a situação do job |
| Preempções | Interrupções por uma decisão do escalonador antes da conclusão |
| Migrações | Trocas de CPU de jobs que já executaram |

Sem deadlines avaliados, a taxa de cumprimento é indefinida e aparece como valor ausente, em vez de 0% ou 100%. Um job incompleto com prazo futuro não é contabilizado como perda. Um job atrasado pode concluir depois; isso aumenta o número de concluídos, mas a perda continua registrada.

Para o relógio, contam-se eventos futuros válidos processados, instantes distintos visitados e avanços entre eles. O salto médio é a média dos deltas positivos; o maior salto é seu máximo. Uma abordagem unitária visitaria `H+1` instantes inteiros incluindo 0 e H. A comparação mede instantes visitados, não uma aceleração de tempo de parede prometida.
