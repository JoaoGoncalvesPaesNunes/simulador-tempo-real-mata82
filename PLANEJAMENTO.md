# Planejamento técnico

Projeto MATA82/UFBA, desenvolvido diretamente nesta pasta. Não havia código ou materiais de aula na pasta no início.

1. Motor independente de bibliotecas gráficas: entidades, fila heapq e relógio que salta entre eventos.
2. Políticas RM e EDF independentes do motor, com seleção global preemptiva em CPUs idênticas.
3. Métricas, entradas/saídas JSON/CSV e testes com resultados manuais.
4. Interface Streamlit, Gantt Plotly, comparação e exportação.
5. CLI, scripts Windows, documentação didática e revisão final com testes executados.

## Contrato entre módulos

- `Task(task_id, wcet, period, deadline, offset=0)` em `simulator.task`, campos inteiros positivos (offset >= 0).
- `SimulationConfig(algorithm='edf', processors=1, duration=40, deadline_policy='continue')` em `simulator.engine`. Políticas `continue` ou `drop`.
- `SimulationEngine(tasks, config).run()` retorna `SimulationResult`, com `tasks`, `config`, `jobs` (lista Job), `segments` (lista Segment), `events` (lista EventRecord), `clock_times` (lista int), `metrics` (dict).
- Job: `job_id`, `task` (Task), `number`, `release_time`, `absolute_deadline`, `remaining_time`, `start_time`, `completion_time`, `state`, `processor_id`, `preemptions`, `migrations`, `deadline_missed`, `executed_time`, `end_time`. Estados Enum `ready`, `running`, `preempted`, `completed`, `dropped`.
- Segment: `processor_id` (1..m), `start`, `end`, `task_id`/`job_id`/`absolute_deadline` (None para ociosidade). Intervalos [start,end).
- EventRecord: `sequence`, `time`, `event_type` (texto PT-BR), `task_id`, `job_id`, `processor_id`, `description`, `category` (`future` ou `occurrence`).
- Métricas: `activated_jobs`, `completed_jobs`, `on_time_jobs`, `missed_deadlines`, `evaluated_deadlines`, `deadline_compliance_percent` (None sem deadlines avaliados), `future_deadline_jobs`, `incomplete_jobs`, `dropped_jobs`, `average_response_time`, `max_response_time`, `average_waiting_time`, `preemptions`, `migrations`, `idle_time_by_processor`, `utilization_by_processor`, `global_utilization`, `processed_events`, `visited_instants`, `clock_advances`, `average_clock_jump`, `max_clock_jump`, `unit_step_instants`, `instant_reduction_percent`, `theoretical_utilization`.
- `simulator.io`: `load_tasks(path)`, `tasks_from_json(text)`, `tasks_from_csv(text)`, `tasks_to_json(tasks)`, `tasks_to_csv(tasks)`, `result_to_dict(result)`, `records_to_csv(records)`.
- JSON de entrada: lista de objetos com `task_id`, `wcet`, `period`, `deadline`, `offset`, ou objeto com chave `tasks` para a mesma lista. CSV usa esses nomes. Aceitar aliases portugueses é opcional.
- `simulator.validation`: `validate_task_set(tasks)`, `hyperperiod(tasks)`, `theoretical_analysis(tasks, processors)`.

## Convenções de correção

Relógio inicia em 0. Ativações em [0,H); conclusões e deadlines em H são processados. No mesmo instante: conclusão, deadline, liberação, encerramento; uma única decisão depois do lote. Eventos de conclusão obsoletos são descartados antes de avançar o relógio. Jobs atrasados continuam por padrão; `drop` descarta no deadline. Conclusão exatamente no deadline é pontual.

RM prioriza o menor período e EDF prioriza o menor deadline absoluto. O desempate usa o instante de ativação, o identificador da tarefa e o número do job. Jobs selecionados que já executam mantêm sua CPU. Os demais usam primeiro a CPU anterior livre, depois a menor CPU livre. Uma migração ocorre quando um job que já executou troca de CPU e tem custo zero no modelo.

Taxa de cumprimento: jobs com deadline absoluto <= H que concluíram no prazo / total de jobs ativados com deadline <= H. Jobs com deadline futuro são separados. Espera: tempo observado desde ativação até conclusão/descarte/horizonte, menos execução efetiva, média sobre todos os jobs ativados. Resposta usa somente concluídos.

Proteção de recursos: limitar jobs estimados e hiperperíodo automático antes de criar cenários gigantes; limite não depende do tamanho numérico do relógio.
