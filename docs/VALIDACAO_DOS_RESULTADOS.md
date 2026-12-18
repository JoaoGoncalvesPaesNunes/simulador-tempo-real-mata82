# Validação dos resultados e rastreabilidade

## Estratégia

A validação combina expectativas calculadas manualmente, testes unitários de políticas/fila, integração do motor, métricas, invariantes multiprocessados, importação/exportação, CLI e execução da interface com AppTest. Os gráficos são conferidos em relação aos segmentos reais; não são usados como fonte independente para provar o motor.

`tests/test_reference_model.py` usa um modelo independente em passos unitários para confrontar o motor de eventos. A semente 8242 torna reproduzíveis 30 cenários por combinação de RM ou EDF com continuar ou descartar. Os quatro casos parametrizados avaliam 120 execuções de cenário com uma a quatro CPUs e conferem seleção, conclusão, restante e perda de deadline.

Os casos de exemplo e suas contas estão em [examples/README.md](../examples/README.md). Em particular:

- O cenário básico tem seis jobs, ocupação de 50%, resposta média 1,5 e espera média 0,5 em H=12.
- A preempção de B em 2 preserva seu restante, invalida a conclusão antiga em 5 e leva à conclusão real em 6.
- RM perde o deadline de B-J1 em 7 no conjunto `A=(2,5), B=(4,7)`; EDF atende os prazos no horizonte 35.
- A sobrecarga de RM tem nove deadlines avaliados, quatro perdas e cumprimento de `5/9` em H=20.
- O exemplo esparso visita sete instantes para H=300000, com salto máximo 99999 e dez eventos futuros processados.

Essas expectativas foram obtidas a partir das prioridades e dos intervalos de execução descritos, não por copiar uma saída do próprio simulador.

## Comandos reproduzíveis

```powershell
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe main.py --input examples/tarefas_rm_vs_edf.json --algorithm rm --duration 35
.venv\Scripts\python.exe main.py --input examples/tarefas_rm_vs_edf.json --algorithm edf --duration 35
.venv\Scripts\python.exe main.py --input examples/tarefas_eventos_discretos.json --algorithm edf --duration 300000
```

## Registro da execução real

Ambiente: Windows, Python **3.14.2**, Streamlit **1.68.0**, Plotly **6.9.0**, Pandas **3.1.2** e Pytest **9.2.0**. As versões completas instaladas estão em [requirements-lock.txt](../requirements-lock.txt).

Em **18/12/2026, às 16:44 (UTC−3)**, foi executado o comando abaixo.

```powershell
.venv\Scripts\python.exe -m pytest -q --junitxml=docs/resultado_testes.xml
```

O terminal registrou **110 testes aprovados em 7,84 segundos**. O [relatório JUnit](resultado_testes.xml) registra 7,835 segundos de suíte e zero falhas, erros ou casos ignorados. A suíte inclui quatro casos parametrizados do modelo de referência, cada um com 30 cenários. Os testes AppTest cobrem configuração, resultados, comparação entre RM e EDF, navegação pelo relógio, reprodução com intervalo de 2,5 s e upload apenas de CSV.

No navegador, a reprodução do caso **Saltos do relógio** percorreu `0 → 1 → 100.000`. **Pausar** fixou a visita em `100.000` e **Ir para o fim** interrompeu a reprodução em `300.000`.

A validação inicial dos scripts no Windows, realizada em 14/12/2026, teve os resultados abaixo.

- `cmd /c instalar.bat`: código de saída 0; criação/uso do ambiente virtual e instalação/verificação das dependências. O ensaio final usou a `.venv` já existente; o [log de instalação](verificacao_instalacao.log) registra a execução após a versão final de `requirements.txt`.
- `executar.bat`, iniciado por `cmd` com endereço `127.0.0.1`, porta 8512 e modo headless: o servidor respondeu **HTTP 200**, corpo `ok`, em `/_stcore/health` e **HTTP 200** em `/`; o processo foi encerrado após a verificação. O [log do servidor](verificacao_streamlit.log) registra sua inicialização.
- `.venv\Scripts\python.exe -m pip check`: resposta `No broken requirements found`, sem dependências incompatíveis detectadas.

O ambiente restrito do Codex bloqueou inicialmente sockets locais usados por `asyncio` no AppTest. A execução completa foi realizada com a permissão de execução necessária para sockets de loopback, sem mudar a implementação para contornar o teste. Isso é uma limitação do ambiente de execução restrito, não uma dependência da aplicação em um serviço externo.

## Matriz dos requisitos do professor

“Coberto” identifica implementação existente e teste correspondente. O resultado da suíte está na seção “Registro da execução real”.

| Requisito do enunciado | Arquivo responsável | Função ou classe | Teste correspondente | Situação |
|---|---|---|---|---|
| Receber tarefas | `simulator/task.py`, `simulator/io.py`, `app.py`, `main.py` | `Task`, `load_tasks`, `tasks_from_editor` | `test_json_and_csv_round_trip`, `test_cli_exports_actual_results`, `test_app_executes_simulation_and_renders_results` | Implementado e coberto |
| Gerar escalonamento | `simulator/engine.py` | `SimulationEngine.run` | `test_basic_hand_calculated_schedule` | Implementado e coberto |
| Executar em uma CPU | `simulator/engine.py` | `_reschedule`, `_dispatch` | `test_basic_hand_calculated_schedule` | Implementado e coberto |
| Executar em múltiplas CPUs | `simulator/engine.py`, `simulator/processor.py` | `Processor`, `_reschedule` | `test_two_processors_manual_schedule`, `test_global_scheduling_preserves_execution_invariants` | Implementado e coberto |
| Pelo menos dois algoritmos | `schedulers/` | `RateMonotonic`, `EarliestDeadlineFirst` | `test_rm_uses_period_instead_of_relative_deadline`, `test_edf_uses_absolute_deadline` | RM e EDF implementados e cobertos |
| Avançar de evento em evento | `simulator/engine.py`, `simulator/event_queue.py` | `run`, `_advance_to`, `peek_time` | `test_large_intervals_visit_only_relevant_instants`, `test_preemption_resume_and_stale_completion_skip` | Implementado e coberto |
| Trabalho em dupla | `README.md`, `docs/GUIA_DE_APRESENTACAO.md` | Campos de autoria e divisão do roteiro | Verificação pelos integrantes | Campos de nomes a preencher |

## Cobertura dos comportamentos principais

Os nomes abaixo referem-se às funções reais em `tests/`. Parametrizações executam uma função em várias combinações.

| Nº | Comportamento | Arquivo de teste | Função principal |
|---:|---|---|---|
| 1 | Ordenação cronológica | `test_event_queue.py` | `test_chronological_order` |
| 2 | Simultaneidade | `test_event_queue.py`, `test_engine.py` | `test_simultaneous_events_have_documented_order`, `test_simultaneous_releases_are_batched_before_scheduling` |
| 3 | Prioridade RM | `test_rate_monotonic.py` | `test_rm_uses_period_instead_of_relative_deadline` |
| 4 | Prioridade EDF | `test_earliest_deadline_first.py` | `test_edf_uses_absolute_deadline` |
| 5 | Ativações periódicas e offset | `test_engine.py` | `test_periodic_activations_obey_offset_and_exclude_horizon` |
| 6 | Conclusão | `test_engine.py` | `test_basic_hand_calculated_schedule` |
| 7 | Preempção | `test_engine.py` | `test_preemption_resume_and_stale_completion_skip` |
| 8 | Retomada | `test_engine.py` | `test_preemption_resume_and_stale_completion_skip` |
| 9 | Perda de deadline | `test_engine.py` | `test_missed_deadline_does_not_stop_job_in_continue_policy` |
| 10 | Conclusão exatamente no deadline | `test_engine.py` | `test_completion_exactly_at_deadline_precedes_deadline_check` |
| 11 | Ociosidade | `test_engine.py`, `test_metrics.py` | `test_offset_after_horizon_has_only_idle_interval`, `test_basic_response_waiting_and_utilization` |
| 12 | Várias CPUs | `test_multiprocessor.py` | `test_two_processors_manual_schedule` |
| 13 | Um job nunca executa em duas CPUs simultaneamente | `test_multiprocessor.py`, `conftest.py` | `test_global_scheduling_preserves_execution_invariants`, `assert_schedule_invariants` |
| 14 | Métricas | `test_metrics.py` | `test_basic_response_waiting_and_utilization`, `test_deadline_denominator_excludes_future_deadlines` |
| 15 | Hiperperíodo | `test_validation.py`, `test_io_cli.py` | `test_hyperperiod_uses_lcm`, `test_cli_hyperperiod_option` |
| 16 | Entradas inválidas | `test_validation.py`, `test_io_cli.py` | `test_invalid_task_fields_are_rejected`, `test_invalid_config_is_rejected`, `test_invalid_json_rejected` |
| 17 | Conclusão antiga invalidada | `test_engine.py`, `test_event_queue.py` | `test_preemption_resume_and_stale_completion_skip`, `test_invalid_completion_is_removed_before_clock_advance` |
| 18 | Jobs sobrepostos da mesma tarefa | `test_engine.py` | `test_overlapping_instances_are_distinct` |
| 19 | Encerramento | `test_engine.py` | `test_horizon_stops_without_artificial_completion_or_miss` |
| 20 | Desempates determinísticos | `test_rate_monotonic.py`, `test_engine.py` | `test_rm_ties_use_release_task_id_and_job_number`, `test_input_order_does_not_change_deterministic_schedule` |
| 21 | Ausência de avanço unitário | `test_engine.py` | `test_large_intervals_visit_only_relevant_instants` |

## Extensões e verificações adicionais

| Extensão além do enunciado | Implementação | Verificação |
|---|---|---|
| Descartar jobs atrasados | `_check_deadline` | `test_drop_policy_stops_at_deadline_and_invalidates_completion` |
| Migração real e afinidade quando possível | `_dispatch`, `_reschedule` | `test_migration_after_preemption_has_manual_expected_trace`, `test_running_jobs_keep_cpu_when_selected` |
| Comparar RM e EDF com a mesma entrada | `app.execute` | `test_app_compares_algorithms_using_identical_configuration` |
| Gantt diretamente dos segmentos | `visualization.gantt.build_gantt` | `test_gantt_uses_segment_durations_and_idle_time` |
| Marcadores de preempção, retomada e deadline | `visualization.gantt.build_gantt` | `test_gantt_marks_preemption_resume_and_missed_deadlines` |
| Cores consistentes | `visualization.gantt.task_colors` | `test_colors_are_consistent_independent_of_input_order` |
| Gráfico dos saltos do relógio | `visualization.charts.build_clock_chart` | `test_clock_plot_has_one_point_per_actual_visit` |
| Métricas reais nos gráficos | `visualization/charts.py` | `test_auxiliary_charts_use_engine_metrics` |
| Entrada/saída JSON e CSV | `simulator/io.py` | `test_json_and_csv_round_trip`, `test_result_can_be_serialized_as_json` |
| CLI e arquivos exportados | `main.py` | `test_cli_exports_actual_results` |
| Tabela editável sem arredondar frações | `app.tasks_from_editor` | `test_editor_rejects_fractional_times` |
| Interface executável | `app.py` | `test_app_executes_simulation_and_renders_results` |
| Proteção contra excesso de jobs | `validation.estimate_jobs`, construtor do motor | `test_job_limit_prevents_accidental_memory_exhaustion` |
| Hipóteses dos testes clássicos | `validation.theoretical_analysis` | `test_classic_theory_applies_to_implicit_deadlines_on_one_cpu`, `test_rm_bound_failure_does_not_reject_edf_feasibility`, `test_classic_tests_are_guarded_when_hypotheses_differ` |
| Confronto com modelo independente | `tests/test_reference_model.py` | `test_event_engine_matches_independent_reference`, quatro parametrizações e 120 execuções de cenário |
| Fronteiras numéricas e CSV sem perda silenciosa | `task.require_integer`, `validation.total_utilization`, `io.tasks_from_csv` | `test_time_domain_is_validated_before_numeric_overflow`, `test_twenty_terms_of_five_percent_have_exact_full_utilization`, `test_exact_rm_and_edf_boundaries_for_one_task`, `test_duplicate_csv_headers_are_rejected_before_data_loss` |
| Seleção de caso e preservação da configuração | `app.apply_case`, `app.return_to_setup` | `test_return_to_setup_preserves_selected_scenario_and_configuration` |
| Navegação pelos instantes do relógio | `visualization.results_page.render_clock` | `test_discrete_example_player_visits_events_in_both_directions` |
| Reprodução com timer, pausa e parada | `visualization.results_page.render_playback`, `advance_playback` | `test_automatic_playback_waits_pauses_and_stops` |
| Upload somente de CSV na interface | `app.advanced_options` | `test_app_upload_accepts_only_csv` |
| Validação do horizonte vazio | `app.configuration_page` | `test_app_disables_simulation_when_horizon_is_empty` |

## Limites da validação

Nos registros publicados, o nome da máquina foi omitido e os caminhos locais da instalação foram substituídos por `[PASTA_DO_PROJETO]`. Os resultados, casos e tempos dos testes foram preservados.

As expectativas manuais cobrem cenários conhecidos e os invariantes detectam classes de erros. Uma suíte aprovada não é uma prova formal de ausência de defeitos. A simulação usa o modelo documentado, com custos zero e tarefas independentes; não mede uma CPU real.

AppTest executa a aplicação Streamlit e suas interações programaticamente. Essa verificação não substitui uma inspeção visual manual de todos os navegadores, resoluções ou versões do Windows. A validação dos scripts deve distinguir sua execução real de uma leitura do conteúdo.
