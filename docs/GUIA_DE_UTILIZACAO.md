# Guia de utilização

## Preparar o ambiente

Se o ambiente já foi preparado, dê dois cliques em `executar.bat` ou, no terminal do VS Code aberto na pasta do projeto, execute `.\executar.bat`. Em uma cópia recém-clonada do GitHub, execute `instalar.bat` uma vez antes, pois `.venv` não é versionada. O terminal mostrará o endereço local da aplicação. Mantenha o processo aberto durante o uso e encerre com `Ctrl+C`.

O [guia rápido COMO_RODAR.txt](../COMO_RODAR.txt) ensina a abrir e encerrar a aplicação sem repetir a instalação. Se o ambiente estiver ausente, consulte as instruções de instalação no README.

Se preferir os comandos manuais, consulte o [README](../README.md#instalação-no-windows). O Python em `.venv\Scripts\python.exe` permite executar o projeto sem ativar o ambiente virtual.

## Cadastrar tarefas

Cada linha da tabela corresponde a uma tarefa periódica. Edite diretamente os campos, adicione novas linhas ou remova linhas pela seleção da tabela. Os tempos são unidades abstratas: escolha uma interpretação consistente, como milissegundos, e use-a em todos os campos.

- **Tarefa:** nome único e não vazio.
- **WCET:** execução exigida por cada instância, inteiro maior que zero.
- **Período:** intervalo entre liberações, inteiro maior que zero.
- **Deadline:** prazo relativo a cada liberação, inteiro maior que zero.
- **Offset:** instante da primeira liberação, inteiro maior ou igual a zero.

Os parâmetros temporais e o horizonte devem ser menores ou iguais a `10^12`. Há limite de 200 tarefas e 50000 instâncias previstas por execução. Esses limites protegem o uso local e a representação numérica; o relógio continua podendo saltar intervalos grandes.

Não é obrigatório que WCET seja menor que o período ou deadline. Valores maiores são úteis para demonstrar sobrecarga e instâncias sobrepostas. A entrada é válida, embora possa produzir perdas.

## Importar e carregar exemplos

A aplicação disponibiliza cenários predefinidos. Carregar um cenário preenche a tabela e aplica suas configurações recomendadas; confira-as antes de executar. Os resultados esperados estão em [examples/README.md](../examples/README.md). A CLI usa as opções do comando e não aplica esses metadados automaticamente.

Para importar JSON, use uma lista como:

```json
[
  {"task_id": "T1", "wcet": 1, "period": 4, "deadline": 4, "offset": 0},
  {"task_id": "T2", "wcet": 2, "period": 5, "deadline": 5, "offset": 0}
]
```

Também é aceito um objeto com essa lista na chave `tasks`. Para CSV:

```csv
task_id,wcet,period,deadline,offset
T1,1,4,4,0
T2,2,5,5,0
```

Nomes repetidos, campos ausentes, números fracionários ou parâmetros inválidos são rejeitados com mensagem. Use UTF-8 para preservar acentos. A exportação de tarefas fornece um arquivo compatível com a importação.

## Configurar e executar

Escolha RM, EDF ou DM; uma a quatro CPUs; horizonte positivo; e a política de atrasos:

- **Continuar:** o job perde o deadline, mas permanece elegível para concluir depois.
- **Descartar:** o job perde o deadline e é removido naquele instante.

O hiperperíodo automático utiliza o MMC dos períodos. Confira o horizonte calculado e a estimativa de quantidade de jobs. Se a proteção de recursos bloquear um caso grande, use horizonte menor. Um número temporal grande com poucos eventos não é, por si só, um problema para o motor.

Clique em **Executar simulação**. Os resultados correspondem aos dados usados nesse clique. Após editar as tarefas ou configurações, execute novamente para gerar novos resultados.

Se as entradas mudarem, a interface avisa que o resultado armazenado está desatualizado. Se nenhuma tarefa tiver ativação antes do horizonte, a interface solicita ajustar offset ou horizonte; o núcleo pode representar esse caso como ociosidade, e isso também é testado.

## Ler o Gantt

O eixo horizontal representa tempo e o vertical representa CPUs. Cada cor identifica uma tarefa; o texto identifica seu job. O intervalo de uma barra é `[início,fim)`: termina antes de incluir o instante final. Barras adjacentes podem compartilhar a borda sem executar simultaneamente.

Passe o cursor sobre uma barra para ver tarefa, job, CPU, início, fim, duração e deadline. Ociosidade também tem intervalos. Marcadores de deadlines e perdas ajudam a localizar atrasos; ocorrências de preempção e retomada permitem relacionar o gráfico ao registro.

## Examinar os eventos e os saltos

Em **Registro de eventos**, filtre por tipo, tarefa e CPU. O número sequencial identifica a ordem de registro, inclusive entre ocorrências no mesmo instante. A categoria distingue evento retirado da fila de ocorrência derivada do escalonamento.

A sequência do relógio mostra os instantes efetivamente visitados. Compare o número de visitas com `horizonte+1`, a contagem que uma execução unitária faria. O cenário de eventos discretos torna essa diferença visível sem um horizonte preenchido artificialmente.

## Interpretar as métricas

A taxa de cumprimento usa apenas deadlines que ocorreram até o horizonte. Jobs com deadline futuro são separados. Concluídos podem incluir jobs cujo prazo ainda estava no futuro; por isso o total de pontuais não deve ser dividido indiscriminadamente pelo número de deadlines avaliados.

A resposta média considera concluídos. A espera média considera todos os jobs ativados e o tempo observado até conclusão, descarte ou final da simulação. A utilização global normaliza pelo número de CPUs: `soma dos tempos ocupados/(CPUs × horizonte)`.

## Comparar algoritmos

Clique em **Comparar algoritmos** para executar RM, EDF e DM com a mesma entrada, CPUs, horizonte e política. Examine a tabela e os três Gantts. Uma diferença em preempções não implica automaticamente uma diferença em deadlines. Com `D=T`, RM e DM usam a mesma prioridade principal.

Para mostrar um caso de EDF atendendo prazos e RM perdendo, use o exemplo específico em uma CPU. Para mostrar uma diferença entre RM e DM, utilize tarefas com períodos e deadlines relativos em ordens distintas.

## Exportar e utilizar a CLI

Os downloads disponibilizam tarefas, resultados completos, métricas, eventos e segmentos. O JSON completo preserva configurações e contexto; o CSV facilita abrir tabelas em outra ferramenta. Ociosidade aparece nos segmentos sem identificador de tarefa/job.

Exemplo pela linha de comando:

```powershell
.venv\Scripts\python.exe main.py --input examples/tarefas_basicas.json --algorithm edf --processors 2 --duration 40
.venv\Scripts\python.exe main.py --help
```

O núcleo da simulação não precisa do Streamlit para funcionar. Para executar testes:

```powershell
.venv\Scripts\python.exe -m pytest -v
```
