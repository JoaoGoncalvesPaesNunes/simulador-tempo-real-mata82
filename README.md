# Simulador de eventos discretos para sistemas em tempo real

Projeto acadêmico da disciplina **MATA82 — Sistemas em Tempo Real, Universidade Federal da Bahia (UFBA)**. Recebe tarefas periódicas, gera suas instâncias e mostra o escalonamento preemptivo global em um ou mais processadores idênticos, usando **Rate Monotonic (RM)** e **Earliest Deadline First (EDF)**.

**Integrante 1:** [preencher]  
**Integrante 2:** [preencher]  
**Professor(a):** [preencher]

## Enunciado original

> Trabalho em dupla:
>
> Desenvolver (na linguagem de escolha de vocês) um simulador de eventos discretos que recebe em entrada um conjunto de tarefas de tempo real e gera o escalonamento destas tarefas em um ou mais processadores.
>
> Devem usar pelo menos dois algoritmos da escolha de vocês. A implementação deverá incrementar o tempo de evento em evento, ou seja não 'parando' em instante sem evento.

O objetivo é experimentar escalonamentos, compreender preempções e migrações, identificar perdas de deadline e comparar políticas usando os mesmos dados. A execução é local; não exige máquina virtual, Docker, WSL ou serviços pagos.

## Instalação no Windows

Se você está usando a pasta original com o ambiente já preparado, siga o [guia rápido COMO_RODAR.txt](COMO_RODAR.txt) para abrir o simulador. Ao clonar ou baixar o projeto do GitHub, prepare o ambiente uma vez com as instruções abaixo: a pasta `.venv` é local e não acompanha o repositório.

Requisitos: Python 3.11 ou superior, `pip` e um navegador. O Python deve estar disponível como `python` ou pelo inicializador `py`. O Visual Studio Code é opcional.

Na pasta do projeto, execute:

```bat
instalar.bat
executar.bat
```

O instalador cria `.venv` e instala [requirements.txt](requirements.txt). O executável inicia o Streamlit usando o Python desse ambiente.

[requirements-lock.txt](requirements-lock.txt) registra as versões efetivamente instaladas durante a validação no Windows com Python 3.14.2. O arquivo principal mantém intervalos de versões para instalação em outros ambientes compatíveis.

Instalação manual em PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

No Prompt de Comando, a ativação equivalente é `.venv\Scripts\activate`. Se a política do PowerShell impedir a ativação, use diretamente o executável, sem alterar a política do sistema:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

O endereço local, normalmente `http://localhost:8501`, aparece no terminal. Para encerrar, pressione `Ctrl+C` no terminal.

## Utilização

Na tela de configuração, escolha um dos sete cenários no seletor **Caso de teste**. A escolha preenche as tarefas, o algoritmo, o número de processadores e o horizonte recomendados. Você pode editar esses valores antes de rodar. **Mais opções** reúne importação de tarefas em CSV, hiperperíodo e política de atrasos.

Clique em **Executar simulação** para abrir **Resultado da simulação**. No **Relógio de eventos**, use **Início**, **Anterior**, **Próximo evento** ou **Ir para o fim** para navegar manualmente. **Reproduzir 2,5 s** mostra um instante calculado a cada 2,5 segundos de tela. **Pausar** interrompe a reprodução para examinar o Gantt e os eventos daquela visita. Ative **Ver detalhes e exportação** para consultar ou baixar os resultados. **Voltar à configuração** preserva as entradas.

Escolha **Saltos do relógio** para ver sete instantes visitados em um horizonte de 300.000 unidades. No cenário **Diferença entre RM e EDF**, clique em **Comparar algoritmos** para rodar as duas políticas com as mesmas entradas. Selecione **Algoritmo em exibição** para alternar o relógio, o Gantt e os eventos mostrados. RM perde o prazo da primeira instância de B em `t=7`. EDF atende todos os prazos avaliados no horizonte do exemplo. Confira as contas e sequências dos sete cenários em [examples/README.md](examples/README.md).

O passo a passo das duas telas está no [guia de utilização](docs/GUIA_DE_UTILIZACAO.md). O roteiro de cinco minutos e as capturas da interface atual estão no [guia de apresentação em PDF](output/pdf/Guia_de_apresentacao_MATA82.pdf).

Para executar sem abrir a interface:

```powershell
.venv\Scripts\python.exe main.py --input examples/tarefas_basicas.json --algorithm edf --processors 2 --duration 40
```

Veja todas as opções da CLI:

```powershell
.venv\Scripts\python.exe main.py --help
```

A CLI aceita JSON com uma lista de tarefas ou um objeto com a chave `tasks`. A interface e a CLI importam CSV com as colunas `task_id,wcet,period,deadline,offset`. Resultados e métricas continuam disponíveis para exportação em JSON. Veja o [CSV de exemplo](examples/tarefas.csv).

## Funcionalidades

- Cadastro editável de tarefas, importação CSV na interface e exportação JSON/CSV.
- RM e EDF com preempção, desempate determinístico e uma fila global de jobs.
- De uma a quatro CPUs na interface; execução paralela de jobs distintos e migração quando necessária.
- Políticas de continuar jobs atrasados ou descartá-los no deadline.
- Gantt construído a partir de segmentos, com ociosidade, deadlines e ocorrências de escalonamento.
- Navegação manual ou reprodução dos instantes de evento, com cursor no Gantt e comparação com passos unitários.
- Métricas de resposta, espera, prazos, ocupação, preempções, migrações e eventos processados.
- Análise teórica com verificação das hipóteses e hiperperíodo calculado por MMC.
- Cenários didáticos, interface de linha de comando e testes automatizados.

## Como o tempo avança

O motor mantém eventos futuros de liberação, conclusão, deadline e encerramento em uma fila `heapq`. Em cada iteração, identifica o menor instante válido da fila, desconta das execuções o intervalo decorrido e move o relógio diretamente para esse instante. Não percorre cada unidade temporal. Eventos de conclusão invalidados por preempção são removidos antes de determinar o próximo instante.

Para mostrar o requisito central ao professor, procure `EVENTOS DISCRETOS` dentro de `SimulationEngine.run` em [simulator/engine.py](simulator/engine.py). Os segundos do controle de reprodução definem apenas o ritmo de exibição dos instantes calculados.

Uma tarefa com `C=1`, `T=D=100000`, `O=0` e horizonte `300000` leva o relógio por `0 → 1 → 100000 → 100001 → 200000 → 200001 → 300000`, em vez de visitar todos os inteiros do intervalo. O teste específico verifica a sequência; [docs/ARQUITETURA.md](docs/ARQUITETURA.md) descreve o mecanismo.

No mesmo instante, o motor trata **conclusões, deadlines, liberações e encerramento**, nessa ordem, e só então decide o escalonamento. Uma conclusão no próprio deadline é pontual. Há liberações em `[0,H)` e processamento de conclusões e deadlines em `H`.

## Algoritmos e métricas

RM atribui prioridade fixa ao menor período. EDF escolhe o menor deadline absoluto entre os jobs prontos. As duas políticas compartilham o motor e estão em classes separadas em `schedulers/`.

A taxa de cumprimento considera somente os jobs ativados cujo deadline absoluto ocorre até o horizonte. Jobs com deadline posterior são apresentados separadamente. O tempo de resposta médio usa somente concluídos; a espera média considera o tempo observado de todos os jobs, até conclusão, descarte ou horizonte. Definições completas e hipóteses estão em [docs/FUNDAMENTACAO_TEORICA.md](docs/FUNDAMENTACAO_TEORICA.md).

## Arquitetura e pastas

```text
.
├── app.py                    # Interface Streamlit
├── main.py                   # Interface de linha de comando
├── requirements.txt          # Dependências do ambiente
├── requirements-lock.txt     # Versões usadas na validação
├── .streamlit/config.toml    # Tema e telemetria desativada
├── instalar.bat              # Criação da .venv e instalação
├── executar.bat              # Inicialização da interface
├── PLANEJAMENTO.md            # Decisões e contrato dos módulos
├── simulator/                # Entidades, eventos, motor, métricas, validação e E/S
├── schedulers/               # Interface de políticas e implementações RM e EDF
├── visualization/            # Gantt e gráficos dos resultados reais
├── examples/                 # Entradas JSON/CSV e resultados manuais esperados
├── tests/                    # Testes automatizados
└── docs/                     # Teoria, guias, arquitetura e validação
```

O núcleo depende somente da biblioteca padrão. Streamlit cuida da interface; Plotly desenha os gráficos; Pandas organiza tabelas; Pytest executa os testes. Dataclasses representam as entidades, Enum distingue estados/tipos e `heapq` organiza eventos.

## Testes e documentação

```powershell
.venv\Scripts\python.exe -m pytest -v
```

Os testes incluem sequências calculadas manualmente, eventos simultâneos, conclusão no deadline, invalidação de conclusões antigas, jobs sobrepostos, invariantes em múltiplas CPUs e saltos de 100 mil unidades. O registro da execução real e a matriz de rastreabilidade estão em [docs/VALIDACAO_DOS_RESULTADOS.md](docs/VALIDACAO_DOS_RESULTADOS.md).

A execução de 18/12/2026 no Windows com Python 3.14.2 registrou **110 testes aprovados em 7,84 segundos**. O [relatório JUnit](docs/resultado_testes.xml) reúne os casos executados.

Há também um modelo de referência independente, restrito aos testes, que usa passos unitários em cenários pequenos para confrontar a seleção e os resultados do motor de eventos. Esse modelo não é utilizado pela aplicação e não participa de sua simulação.

Leitura sugerida:

1. [Guia de utilização](docs/GUIA_DE_UTILIZACAO.md).
2. [Fundamentação teórica](docs/FUNDAMENTACAO_TEORICA.md).
3. [Arquitetura e eventos discretos](docs/ARQUITETURA.md).
4. [Guia didático do código](docs/GUIA_DO_CODIGO.md).
5. [Roteiro de apresentação em dupla](docs/GUIA_DE_APRESENTACAO.md).
6. [Resumo para análise externa](docs/RESUMO_PARA_CHATGPT.txt).

## Limitações e melhorias futuras

O modelo usa CPUs idênticas, tarefas periódicas independentes, execução determinística igual ao WCET, tempos inteiros e custo zero para preempção/migração. Não modela E/S, bloqueio, recursos compartilhados, precedências, afinidade obrigatória, cache, interrupções ou consumo de energia. O paralelismo é entre jobs: uma instância individual nunca ocupa duas CPUs ao mesmo tempo.

Observar um horizonte finito sem falhas não demonstra escalonabilidade geral. Os testes clássicos de utilização uniprocessada são exibidos apenas quando suas hipóteses são satisfeitas. Um hiperperíodo pode ser insuficiente na presença de offsets, deadlines arbitrários ou trabalho pendente. O modelo admite até 200 tarefas, 50000 jobs previstos e parâmetros temporais de até `10^12`. Backlogs grandes podem ser lentos porque a seleção ordena os jobs ativos a cada decisão.

Melhorias possíveis incluem custos de troca, tarefas esporádicas, protocolos de recursos compartilhados, escalonamento particionado e análises de tempo de resposta/demanda mais abrangentes. Essas extensões não fazem parte do modelo implementado.
