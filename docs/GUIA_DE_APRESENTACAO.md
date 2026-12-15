# Guia de apresentação em dupla

Duração sugerida: **12 a 15 minutos**, ajustável ao tempo disponível. Substituam os campos pelos nomes reais e façam um ensaio antes da apresentação.

**Integrante 1:** [preencher]  
**Integrante 2:** [preencher]

## Divisão de tempo e conteúdo

| Tempo | Responsável | Conteúdo |
|---|---|---|
| 0:00–1:00 | Integrante 1 | Enunciado, objetivo e definição de sistema em tempo real |
| 1:00–2:30 | Integrante 1 | Tarefa versus job; C, T, D e O; RM, EDF e DM |
| 2:30–5:00 | Integrante 1 | Arquitetura, heap, avanço do relógio, simultaneidade e versões |
| 5:00–7:00 | Integrante 2 | Interface, cenário básico e preempção |
| 7:00–9:30 | Integrante 2 | Comparação RM/EDF e sobrecarga |
| 9:30–11:00 | Integrante 2 | Múltiplas CPUs, saltos grandes e exportação |
| 11:00–12:30 | Ambos | Testes, limites do modelo e conclusão |
| 12:30–15:00 | Ambos | Perguntas e demonstrações adicionais |

Para dez minutos, reduzam a introdução e mostrem apenas três cenários: preempção, RM versus EDF e eventos discretos. O cenário multiprocessado pode ser exibido brevemente na comparação.

## Introdução sugerida

“Desenvolvemos um simulador que recebe tarefas periódicas e calcula quais instâncias executam em cada processador. Em sistemas em tempo real, a correção depende também de terminar dentro do prazo. O requisito central foi avançar diretamente de evento em evento, sem percorrer cada unidade de tempo.”

Mostrem o enunciado em [ENUNCIADO.md](ENUNCIADO.md) e identifiquem seus três pontos centrais: receber tarefas, comparar pelo menos duas políticas e usar eventos discretos.

## Explicação das políticas

Usem duas tarefas simples para explicar prioridade fixa: período menor em RM e deadline relativo menor em DM. Em seguida, expliquem que EDF compara o deadline absoluto de cada job, calculado por `liberação + D`.

Digam explicitamente que o mesmo motor executa as três políticas. Trocar uma política altera a ordenação dos jobs, não a maneira de avançar o relógio.

## Demonstração do código

Abram `simulator/engine.py`, `simulator/event_queue.py` e uma política em `schedulers/`.

1. Mostrem a consulta ao menor instante válido na fila.
2. Mostrem o cálculo de `delta` e a atualização do restante das CPUs.
3. Mostrem a atribuição direta do próximo instante ao relógio.
4. Mostrem a retirada do lote de eventos simultâneos.
5. Mostrem que a decisão de escalonamento ocorre depois do lote.
6. Mostrem que cada política implementa uma chave de prioridade separada.

Relacionem esse código ao diagrama em [ARQUITETURA.md](ARQUITETURA.md). Não é necessário explicar cada linha. O público deve conseguir localizar o requisito de eventos discretos e entender o restante preservado durante a preempção.

## Preparação para a demonstração prática

Antes da aula, executem os testes, iniciem a aplicação, deixem os exemplos acessíveis e confiram o zoom do navegador. Tenham o terminal aberto com a CLI como alternativa caso a interface não abra. A demonstração funciona sem internet após a instalação das dependências.

Não alterem os dados de um exemplo esperando que a aplicação atualize resultados já calculados: executem novamente. Confiram CPUs, horizonte e política a cada mudança de cenário.

## Roteiro prático

### 1. Escalonamento básico

Carreguem `tarefas_basicas.json`, usem uma CPU, EDF e o horizonte recomendado em `examples/README.md`. Apontem a tabela, executem e localizem no Gantt um job com liberação, execução e conclusão. Mostrem o cursor com os dados do segmento e uma região ociosa.

Fala sugerida: “Cada barra é um intervalo de execução do motor. A aplicação não cria uma barra para cada unidade de tempo.”

### 2. Preempção e retomada

Carreguem `tarefas_preempcao.json` e usem RM. Identifiquem o job que começa, é interrompido por uma tarefa de maior prioridade e retoma com o restante preservado. Filtrem o registro por preempção e retomada. Mostrem que a conclusão antiga não encerra incorretamente o job.

### 3. Comparação RM, EDF e DM

Carreguem `tarefas_rm_vs_edf.json`, uma CPU, política de continuar e horizonte 35. Cliquem em **Comparar algoritmos**.

No começo da execução de RM, A ocupa `[0,2)`, B ocupa `[2,5)` e A volta em `[5,7)`. B tem deadline 7 e ainda precisa de uma unidade; por isso perde o prazo. Em EDF, B tem deadline 7 e A-J2 tem deadline 10: B continua até 6 e A executa depois. A utilização `34/35` atende ao critério clássico de EDF para esse modelo.

Digam: “Esses resultados pertencem ao mesmo conjunto e às mesmas configurações. RM e DM coincidem aqui porque D é igual a T. Nenhum algoritmo será declarado sempre melhor com base em um único exemplo.”

### 4. Sobrecarga e política de descarte

Carreguem o cenário de perdas e mostrem a marcação do deadline. Com **Continuar**, o job pode aparecer concluído depois de ter perdido o prazo. Com **Descartar**, ele deixa de disputar CPU no deadline. Não contem jobs com prazo posterior ao horizonte como atrasados.

### 5. Múltiplos processadores

Carreguem `tarefas_multiprocessador.json` e selecionem duas CPUs. Mostrem barras paralelas pertencentes a jobs diferentes. Expliquem a fila global e a preferência por manter jobs na mesma CPU. Migração pode ocorrer quando a atribuição exige outra CPU, mas não é criada apenas para preencher o gráfico.

### 6. Evidência dos eventos discretos

Carreguem `tarefas_eventos_discretos.json` e usem o horizonte recomendado. Mostrem a sequência do relógio e o maior salto. Localizem o intervalo ocioso grande no Gantt e comparem as visitas com o total de inteiros que uma abordagem unitária percorreria.

Fala sugerida: “O relógio passa diretamente de 1 para 100000. Não existem iterações para 2, 3 e assim por diante. Isso é verificado por um teste que confere a lista de instantes visitados.”

### 7. Validação e encerramento

Mostrem o comando `python -m pytest -v` executado no ambiente virtual e o registro real em [VALIDACAO_DOS_RESULTADOS.md](VALIDACAO_DOS_RESULTADOS.md). Destaquem um teste manual e um teste de invariantes multiprocessados. Encerrem explicando que uma simulação finita é evidência do comportamento naquele intervalo; uma garantia geral depende de hipóteses e análise matemática.

## Perguntas prováveis

**Por que é uma simulação de eventos discretos?**  
Porque o estado só é atualizado nos instantes de eventos válidos. A execução entre eles é contabilizada pelo intervalo inteiro. Não há laço sobre todos os inteiros do horizonte.

**Como o relógio avança e onde isso está implementado?**  
O laço em `SimulationEngine.run`, em `simulator/engine.py`, consulta a fila, calcula a diferença temporal e atribui o próximo instante ao relógio. `EventQueue` organiza os eventos em `simulator/event_queue.py`.

**Qual a diferença entre tarefa e instância?**  
A tarefa é a receita periódica. Um job é uma liberação concreta, com deadline absoluto, restante e estado independentes.

**Como a fila funciona?**  
`heapq` mantém o menor evento acessível. A chave inclui instante e ordem determinística. Eventos simultâneos saem como um lote; conclusões obsoletas são ignoradas por versão antes de produzir avanço.

**Qual a diferença entre RM e EDF?**  
RM ordena pelo período da tarefa, com prioridade fixa. EDF ordena pelo deadline absoluto do job, com prioridade dinâmica.

**Qual a diferença entre RM e DM?**  
RM compara períodos; DM compara deadlines relativos. Se D=T para todas as tarefas, suas prioridades principais coincidem.

**Como ocorre uma preempção?**  
Um novo evento muda o conjunto de maior prioridade. O motor atualiza o restante, fecha o segmento do job retirado, invalida sua conclusão prevista e entrega a CPU ao job escolhido. A retomada agenda uma nova conclusão com o restante atual.

**Como são detectadas perdas de deadline?**  
Cada liberação agenda uma verificação em `liberação+D`. Se o job não estiver concluído nesse instante, a perda é registrada uma vez. Conclusões no mesmo instante são processadas antes da verificação.

**Como funciona com várias CPUs?**  
Selecionam-se os m jobs de maior prioridade na fila global. Cada um recebe uma CPU distinta. Jobs já selecionados continuam no lugar quando possível. Não há execução simultânea da mesma instância em duas CPUs.

**Como são tratados eventos simultâneos?**  
Conclusões, deadlines, liberações e encerramento são processados em conjunto nessa ordem. Só há uma decisão de escalonamento depois do lote.

**O simulador garante que o conjunto é sempre escalonável?**  
Não por observar um horizonte finito. Quando as hipóteses clássicas são satisfeitas, a análise teórica pode fornecer uma garantia específica. Fora delas, os testes de utilização são informados como não aplicáveis.

**Como os resultados foram validados?**  
Por testes da fila, políticas e motor; sequências manuais; casos de fronteira; métricas calculadas à mão; invariantes de CPUs/jobs; e um caso de salto temporal grande. O registro contém os comandos e resultados realmente executados.

**Por que um job incompleto pode não ser uma perda?**  
Porque seu deadline pode estar depois do horizonte. Ele ainda não foi avaliado e aparece separado dos deadlines perdidos.

**Qual o denominador da taxa de cumprimento?**  
Todos os jobs ativados cujo deadline absoluto é menor ou igual ao horizonte. O numerador usa somente os que, nesse grupo, concluíram no prazo.

**Um hiperperíodo é sempre suficiente?**  
Não. Offsets, deadlines arbitrários e jobs pendentes podem atravessar a fronteira. A repetição das liberações não garante, sozinha, a repetição do estado de execução.

**O modelo inclui custo de preempção ou migração?**  
Não. Os custos são zero, conforme a hipótese inicial do projeto. Incluir custos seria uma extensão que pode alterar as perdas de prazo.
