# Guia didático do código

Este documento acompanha uma execução da entrada até o gráfico. Comece por uma tarefa pequena e uma CPU antes de estudar migrações. Os nomes internos estão em inglês; explicações, mensagens e interface estão em português.

## 1. Como ler o projeto

Uma classe reúne dados e operações de uma entidade. Um objeto é uma instância dessa classe. `Task("A", 1, 4, 4)` cria um objeto Task que especifica uma tarefa. Isso é diferente de um job de tempo real: o motor cria um objeto Job para cada liberação dessa tarefa.

Uma `dataclass` evita escrever manualmente código repetitivo de inicialização. `frozen=True` impede alterar atributos depois da construção, apropriado para parâmetros que não mudam durante uma simulação. Um `Enum` limita valores a opções nomeadas, como `JobState.RUNNING`. Type hints, como `list[Task]` e `int | None`, documentam os tipos esperados. `None` representa ausência: um job que ainda não começou tem `start_time=None`.

Não é necessário entender Streamlit para estudar o escalonamento. O caminho mais curto é `Task → SimulationConfig → SimulationEngine.run → SimulationResult`.

```python
from simulator.engine import SimulationConfig, SimulationEngine
from simulator.task import Task

tasks = [Task("A", 1, 4, 4), Task("B", 2, 6, 6)]
config = SimulationConfig(algorithm="edf", processors=1, duration=12)
result = SimulationEngine(tasks, config).run()
print(result.clock_times)
print(result.metrics)
```

Crie um novo motor para repetir a execução. `run()` é intencionalmente de uso único, evitando misturar registros de duas simulações.

## 2. Responsabilidade de cada arquivo

| Arquivo | O que procurar nele |
|---|---|
| `app.py` | Configuração, tabela editável, importação de tarefas e execução do motor |
| `main.py` | Argumentos do terminal, chamada ao mesmo motor e exportação |
| `simulator/__init__.py` | Identificação/exportações do pacote do núcleo |
| `simulator/task.py` | `Task` e validação dos parâmetros inteiros |
| `simulator/job.py` | `Job`, seus estados, restante e contadores |
| `simulator/event.py` | `EventType`, `Event`, ordem simultânea e `EventRecord` |
| `simulator/event_queue.py` | Inserção, consulta, retirada em lote e limpeza de eventos obsoletos |
| `simulator/processor.py` | `Processor`, `Segment` e duração dos segmentos |
| `simulator/engine.py` | Configuração, resultado e todo o ciclo da simulação |
| `simulator/metrics.py` | Fórmulas sobre jobs, segmentos e relógio reais |
| `simulator/validation.py` | Conjunto de tarefas, limites, MMC, estimativa de jobs, utilização racional exata e análise teórica |
| `simulator/io.py` | Conversão JSON/CSV e serialização dos resultados |
| `schedulers/__init__.py` | Seleção de política pelo nome `rm` ou `edf` |
| `schedulers/base.py` | Interface abstrata `Scheduler` e seleção ordenada |
| `schedulers/rate_monotonic.py` | Chave de prioridade por período |
| `schedulers/earliest_deadline_first.py` | Chave de prioridade por deadline absoluto |
| `visualization/__init__.py` | Identificação do pacote gráfico |
| `visualization/gantt.py` | Barras a partir dos segmentos e marcadores das ocorrências |
| `visualization/charts.py` | Gráficos do relógio, ocupação e comparação |
| `visualization/results_page.py` | Relógio interativo, comparação de RM e EDF, registro, métricas e downloads |
| `examples/*.json` e `examples/tarefas.csv` | Entradas reproduzíveis |
| `examples/README.md` | Configurações e resultados calculados manualmente |
| `tests/test_*.py` | Casos automatizados que verificam o comportamento |
| `pytest.ini` | Configuração de descoberta/execução dos testes |
| `requirements.txt` | Bibliotecas externas necessárias |
| `requirements-lock.txt` | Versões efetivamente instaladas no ambiente validado |
| `instalar.bat` / `executar.bat` | Facilidades de instalação e inicialização no Windows |
| `.gitignore` | Exclusão de ambiente virtual, caches e saídas locais do versionamento |
| `.streamlit/config.toml` | Tema claro azul, barra mínima e coleta de estatísticas de uso desativada |
| `PLANEJAMENTO.md` | Contrato inicial e convenções adotadas |
| `docs/*.md` | Teoria, arquitetura, uso, apresentação e validação |

## 3. Entrada e validação

Pela GUI, `tasks_from_editor` transforma linhas da tabela em objetos Task e a opção de importação lê CSV. Pela CLI, `load_tasks` lê JSON ou CSV e usa as funções do módulo `simulator.io`. Os casos predefinidos da GUI continuam em JSON. Em todos os caminhos, os mesmos objetos chegam ao motor.

`Task.__post_init__` é chamado automaticamente depois de a dataclass receber seus campos. Ele remove espaços das extremidades do identificador, exige nome não vazio e valida os números. O `require_integer` rejeita frações, booleanos e valores abaixo do mínimo. Offset aceita zero; WCET, período e deadline começam em um.

`validate_task_set` verifica que existe pelo menos uma tarefa, que os itens são Task e que não há identificadores duplicados. O motor também estima o número de liberações antes de executar. Uma entrada pode ser numericamente válida e ainda ser grande demais para uma aplicação didática local.

O limite `MAX_TIME=10**12` protege os campos C, T, D, O e horizonte. O conjunto admite até 200 tarefas e a execução estima no máximo 50000 jobs. O CSV verifica cabeçalhos duplicados antes de usar `DictReader`, evitando que colunas de mesmo nome sobrescrevam dados sem aviso.

O código permite `C>T` e `C>D`. Isso não é um erro de entrada: são configurações legítimas para investigar sobrecarga. Não se deve “corrigir” esses valores silenciosamente.

## 4. Como uma tarefa gera jobs

O motor insere inicialmente uma liberação no offset de cada tarefa que será ativada antes do horizonte. Quando `_release` trata essa liberação, cria um Job, registra a ativação e programa a próxima liberação da mesma tarefa, se ela estiver em `[0,H)`.

O número da instância é calculado a partir de offset e período. No `Job.__post_init__`:

```python
self.job_id = f"{self.task.task_id}-J{self.number}"
self.absolute_deadline = self.release_time + self.task.deadline
self.remaining_time = self.task.wcet
```

Se o deadline ocorrer até H, sua verificação é inserida na fila. Se ficar após H, o job ainda guarda o prazo, mas não é preciso processar um evento fora da simulação.

O motor mantém todos os jobs em `_jobs`, para métricas e exportação, e somente os elegíveis em `_active`. Quando um job conclui ou é descartado, sai de `_active`, mas continua no histórico. Criar o segundo job de uma tarefa nunca sobrescreve o primeiro.

```mermaid
stateDiagram-v2
    [*] --> ready: liberação
    ready --> running: primeiro despacho
    running --> preempted: sai do conjunto selecionado
    preempted --> running: retomada
    running --> completed: restante chega a zero
    ready --> dropped: deadline e política descartar
    preempted --> dropped: deadline e política descartar
    running --> dropped: deadline e política descartar
    completed --> [*]
    dropped --> [*]
```

Perder deadline não é um estado exclusivo. Com a política de continuar, um job pode estar `running` e `deadline_missed=True`; depois, pode estar `completed` e continuar com a perda registrada.

## 5. Eventos e heap

`Event` representa um acontecimento futuro. Seu `time` é o instante previsto, não uma quantidade de tempo que ainda falta. Para uma conclusão, os campos adicionais identificam job, tarefa, CPU e versão.

`EventQueue.push` usa:

```python
heapq.heappush(
    self._heap,
    (event.time, EVENT_PRIORITY[event.event_type], next(self._sequence), event),
)
```

Python compara tuplas da esquerda para a direita. Primeiro vem o menor tempo. Se dois eventos ocorrem juntos, vem a prioridade do tipo. Se ainda empatam, o contador de inserção mantém a ordem estável e impede comparar objetos Event diretamente. O heap não precisa estar totalmente ordenado; basta conservar a propriedade que permite retirar o mínimo.

`peek_time` consulta o primeiro instante. `pop_batch` retira todos os eventos nesse instante. Seu `while` percorre eventos simultâneos, não unidades temporais. `discard_invalid` remove conclusões obsoletas do topo antes de o relógio consultá-las.

## 6. A função principal do avanço do relógio

Para localizar o requisito do professor, procure `EVENTOS DISCRETOS` dentro de `SimulationEngine.run` em `simulator/engine.py`. O trecho abaixo obtém o próximo instante válido e delega o salto a `_advance_to`.

```python
while self.queue:
    # Uma conclusão antiga não pode causar sequer um salto no relógio.
    self.queue.discard_invalid(self._is_valid)
    if not self.queue:
        break
    self._advance_to(self.queue.peek_time())
    batch = self.queue.pop_batch()
```

O laço continua enquanto houver eventos. Cada repetição escolhe um instante do heap, não o “segundo seguinte”. O núcleo de `_advance_to` é:

```python
delta = next_time - self._time
if delta < 0:
    raise RuntimeError("A fila tentou fazer o relógio retroceder.")
for processor in self.processors:
    if processor.job_id is not None:
        job = self._jobs_by_id[processor.job_id]
        if delta > job.remaining_time:
            raise RuntimeError("Execução ultrapassou o tempo restante da instância.")
        job.remaining_time -= delta
        job.executed_time += delta
self._time = next_time
if self._clock_times[-1] != next_time:
    self._clock_times.append(next_time)
```

O `for` percorre processadores, não o tempo. Se o salto é de 2 para 100000, o cálculo usa `delta=99998` uma única vez. Um job que esteja executando consome esse intervalo; uma CPU ociosa não consome execução. Há sempre um evento válido de conclusão antes de um job ultrapassar seu restante. A verificação `delta > remaining_time` protege esse invariante.

`self._time = next_time` é a operação que move o relógio. Não existe incremento fixo. `_clock_times` armazena cada instante distinto para mostrar na interface e testar. Os tempos inteiros simplificam comparações exatas, mas a arquitetura não depende de incrementos unitários. Estender para frações exigiria uma política numérica explícita para simultaneidade, não um laço por unidade.

## 7. Eventos simultâneos e deadlines

O dicionário `EVENT_PRIORITY`, em `event.py`, define conclusão antes de deadline, depois liberação e encerramento. O lote já sai nessa ordem de `pop_batch`. O motor processa todas as entradas do lote e chama `_reschedule` uma única vez, exceto se estiver encerrando.

`_complete` exige restante zero, fecha o segmento, libera a CPU, guarda o instante de conclusão e retira o job dos ativos. `_check_deadline` sempre registra a verificação, mas só marca perda se o job não estiver concluído. Como as conclusões vieram antes, terminar exatamente no deadline é pontual.

Na política `drop`, o motor fecha a execução se necessário, marca o estado como descartado, registra seu instante final e o remove dos ativos. Na política `continue`, ele permanece elegível mesmo depois de perder o prazo.

## 8. Como a política escolhe jobs

`Scheduler` é uma classe abstrata. As subclasses implementam `priority`. A seleção comum é:

```python
def select(self, jobs: Iterable[Job], count: int) -> list[Job]:
    return sorted(jobs, key=self.priority)[:count]
```

Uma tupla menor representa prioridade maior. RM retorna:

```python
return (job.task.period, job.release_time, job.task.task_id, job.number)
```

EDF usa `job.absolute_deadline` no primeiro campo. Os demais campos garantem desempate determinístico. Em RM, o período continua sendo o primeiro critério, seguido pelo instante de liberação e pelos demais desempates.

O motor não precisa conhecer a fórmula de cada algoritmo. Para adicionar outra política, implemente uma subclasse e registre seu nome em `get_scheduler`. Isso mantém a política separada da atualização dos processadores e do relógio.

## 9. Preempção, retomada e conclusões obsoletas

Depois do lote, `_reschedule` seleciona até m jobs e compara o conjunto com as CPUs. Se um job em execução deixa de ser selecionado, `_detach` fecha seu segmento e libera a CPU. O job ganha uma preempção e sua versão de execução é incrementada.

Seu restante já foi atualizado por `_advance_to`, portanto não é preciso recalcular quanto executou pela soma das barras. Quando `_dispatch` o coloca em uma CPU, ele mantém o restante e recebe outra conclusão prevista:

```python
completion_time = self._time + job.remaining_time
```

Uma conclusão só vale se `_is_valid` encontra o mesmo job executando, na mesma CPU e com a mesma versão. Um evento antigo pode continuar fisicamente no heap por algum tempo, mas não pode mudar o estado nem produzir uma visita do relógio quando chegar ao topo sem outro evento válido naquele instante.

Exemplo manual: B começa em 0 e precisava de 5. Em 2, é preemptado por A, que executa até 3. B retoma e conclui em 6. A previsão antiga de B em 5 está inválida. O relógio salta de 3 para 6 quando não há outro evento válido no meio.

## 10. Distribuição em múltiplos processadores

Selecionar jobs e escolher CPUs são etapas diferentes. As prioridades determinam **quem** executa; o motor escolhe **onde**, sem alterar esse conjunto. Ele preserva jobs selecionados que já executam na CPU atual. Para jobs pendentes, reserva a CPU anterior se ela estiver livre. Só depois preenche os demais lugares com a menor CPU disponível.

Essa reserva anterior à atribuição genérica evita que um job novo ocupe desnecessariamente a CPU que um job retomado poderia reutilizar. Quando a CPU anterior continua ocupada e outra está livre, uma migração é válida. `_dispatch` compara `last_processor_id` e a nova CPU e incrementa o contador, sem cobrar custo temporal.

Cada CPU guarda um único `job_id`. Cada job possui um único `processor_id` atual ou `None`. Depois de atribuir um job, ele deixa de ser pendente; por isso não é colocado em outra CPU simultaneamente. Testes verificam os intervalos, não apenas esses campos finais.

## 11. Segmentos, resultados e métricas

`_close_segment` gera um segmento se houve duração positiva desde a última troca. Quando há job, guarda tarefa, instância e deadline; sem job, guarda um intervalo ocioso. A duração é `end-start`. Eventos que não trocam a execução não precisam quebrar a barra.

Ao encerrar, o motor fecha todos os segmentos e fixa o fim observado dos jobs ainda ativos no horizonte. `SimulationResult` reúne os objetos. `calculate_metrics` calcula resposta apenas para concluídos e espera para todos os ativados. A ocupação é a soma dos segmentos com job; a ociosidade é o horizonte menos essa soma em cada CPU.

Um exemplo de espera: job liberado em 0, concluído em 6 e que executou 4 unidades esperou 2. Um job ainda incompleto em H=6, com 3 unidades executadas, esperou 3 no intervalo observado. O fato de estar incompleto não implica que perdeu deadline.

`result_to_dict` transforma dataclasses, estados e estruturas do resultado em dados serializáveis. A exportação não inventa outro escalonamento; preserva os números do motor. O JSON completo é indicado para revisar uma execução; CSV é útil para tabelas.

`validation.total_utilization` usa `Fraction` para somar C/T exatamente. Comparações teóricas não usam um float arredondado: EDF compara U com 1, e RM compara `(1+U/n)**n` com 2. O valor decimal do limite de RM serve à apresentação. Testes específicos verificam casos em que a soma de floats poderia passar um pouco de 1 por erro de arredondamento.

## 12. Interface e Gantt

`app.py` guarda entradas e resultados em `st.session_state`. **Executar simulação** cria um motor para a política selecionada. **Comparar algoritmos** cria um para RM e outro para EDF com as mesmas tarefas, CPUs, horizonte e política de atrasos.

Ao escolher um caso, `apply_case` usa os metadados `recommended` para preencher a configuração. Ao voltar do resultado, `return_to_setup` restaura as tarefas e configurações usadas. Em `visualization/results_page.py`, os botões movem o índice em `result.clock_times`, e `render_timeline` posiciona o cursor no Gantt.

Em `visualization/results_page.py`, `render_playback` atualiza o relógio, o Gantt e os eventos da visita. Quando a reprodução está ativa, chama `advance_playback` para avançar um índice de `result.clock_times` por vez. `PLAYBACK_SECONDS = 2.5` define o intervalo de exibição. Os eventos de cada visita vêm do resultado calculado pelo motor, incluindo os simultâneos.

Em `build_gantt`, cada barra horizontal usa `base=segment.start` e duração `segment.end-segment.start`. A linha da CPU é o eixo vertical. Não é preciso criar um ponto para 0, outro para 1 e assim por diante. Uma barra pode representar 99999 unidades sem aumentar o número de objetos pela duração.

As cores são escolhidas pela lista ordenada de tarefas, mantendo consistência entre algoritmos do mesmo conjunto. Ociosidade é cinza. Jobs que perderam prazo recebem destaque; os marcadores de deadline usam a última CPU ocupada pelo job ou CPU 1 quando ele nunca executou. Esse posicionamento é uma convenção visual, não uma atribuição de execução.

Marcadores de preempção, retomada e migração vêm do registro real. O cursor usa `customdata` para mostrar os campos do segmento. Os gráficos do relógio e da comparação também recebem dados do resultado, sem recalcular o motor.

## 13. Como os testes funcionam

Pytest descobre arquivos `test_*.py` e funções `test_*`. Cada teste prepara uma entrada, chama uma função e compara o resultado com uma expectativa usando `assert`. Se a comparação falhar, o relatório mostra a diferença. `pytest.raises(ValueError)` confere rejeição de entradas inválidas.

Há três níveis de verificação:

1. Unidades: ordem do heap, prioridades e validações.
2. Integração: sequências completas do motor e métricas calculadas à mão.
3. Apresentação: construção dos gráficos e execução de interações na interface com `streamlit.testing.v1.AppTest`.

Testes de invariantes verificam ausência de sobreposição por job/CPU, execução depois da liberação e execução total limitada a C. Testes manuais verificam barras específicas, tornando a expectativa independente de outra execução do mesmo algoritmo. O teste do grande salto confere a lista de visitas, mostrando que o relógio não percorreu todos os inteiros.

`test_reference_model.py` contém um modelo de referência que visita cada inteiro exclusivamente dentro dos testes. Com semente fixa 8242, o teste roda 30 cenários por combinação de RM ou EDF com continuar ou descartar. São 120 execuções de cenário com uma a quatro CPUs. O teste compara o conjunto de jobs selecionados em cada intervalo, conclusões, restantes e perdas. O modelo de referência tem sua própria implementação, baseada em avanços unitários.

Execute `.venv\Scripts\python.exe -m pytest -v` para reproduzir a validação. Consulte [VALIDACAO_DOS_RESULTADOS.md](VALIDACAO_DOS_RESULTADOS.md) para resultados realmente obtidos, nomes dos casos e rastreabilidade.
