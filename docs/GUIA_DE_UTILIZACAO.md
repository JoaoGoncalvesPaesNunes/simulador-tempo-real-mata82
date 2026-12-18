# Guia de utilização

## Preparar o ambiente

Se o ambiente já foi preparado, dê dois cliques em `executar.bat` ou, no terminal do VS Code aberto na pasta do projeto, execute `.\executar.bat`. Em uma cópia recém-clonada do GitHub, execute `instalar.bat` uma vez antes, pois `.venv` não é versionada. O terminal mostrará o endereço local da aplicação. Mantenha o processo aberto durante o uso e encerre com `Ctrl+C`.

O [guia rápido COMO_RODAR.txt](../COMO_RODAR.txt) ensina a abrir e encerrar a aplicação sem repetir a instalação. Se o ambiente estiver ausente, consulte as instruções de instalação no README.

Se preferir os comandos manuais, consulte o [README](../README.md#instalação-no-windows). O Python em `.venv\Scripts\python.exe` permite executar o projeto sem ativar o ambiente virtual.

## Escolher o caso de teste

O simulador abre na configuração com **Escalonamento básico**, RM, uma CPU e horizonte 12. A escolha de outro cenário em **Caso de teste** aplica automaticamente as tarefas, o algoritmo, os processadores e o horizonte correspondentes.

| Caso de teste | O que observar |
|---|---|
| Escalonamento básico | Liberações, conclusões e intervalos ociosos |
| Preempção e retomada | Uma instância é interrompida e depois continua do ponto em que parou |
| Diferença entre RM e EDF | Os mesmos dados geram resultados diferentes conforme a política |
| Sistema sobrecarregado | Perdas de deadline em uma CPU |
| Múltiplos processadores | Jobs distintos executando ao mesmo tempo em duas CPUs |
| Saltos do relógio | Sete visitas ao longo de um horizonte de 300.000 unidades |
| Migração após preempção | Um job retoma a execução em outra CPU |

Os resultados esperados e as contas manuais estão no [guia dos cenários](../examples/README.md).

## Editar tarefas e configurações

Cada linha da tabela representa uma tarefa periódica. Edite as células, adicione uma linha ou selecione uma linha para removê-la. Escolha uma unidade comum, como milissegundos, e use tempos inteiros em todos os campos.

| Campo | Significado |
|---|---|
| Tarefa | Identificador único e preenchido |
| Execução (C) | WCET, tempo de execução exigido por instância, maior que zero |
| Período (T) | Intervalo entre liberações, maior que zero |
| Prazo (D) | Deadline relativo, contado a partir da liberação, maior que zero |
| Offset (O) | Instante da primeira liberação, maior ou igual a zero |

Você pode usar WCET maior que o período ou o deadline para representar sobrecarga. O motor aceita até 200 tarefas e 50.000 instâncias previstas. Os parâmetros temporais e o horizonte podem chegar a `10^12` unidades.

Na mesma tela, ajuste **Algoritmo**, **Processadores** e **Horizonte**. Use **Executar simulação** para rodar a política escolhida ou **Comparar algoritmos** para rodar RM e EDF com as mesmas entradas.

## Mais opções

Em **Mais opções**, o campo **Após perder um prazo** define o tratamento das instâncias atrasadas. **Continuar a execução** mantém a instância elegível para executar. **Descartar a instância** retira a instância da disputa por CPU no deadline.

Marque **Usar hiperperíodo automaticamente** para calcular o horizonte pelo mínimo múltiplo comum dos períodos. Se o limite de quantidade de instâncias impedir a execução, ajuste o horizonte ou o conjunto de tarefas. Use **Restaurar o caso selecionado** para recuperar as tarefas e configurações recomendadas.

Em **Mais opções**, selecione o arquivo no campo **Importar tarefas em CSV** e clique em **Importar tarefas**. Um arquivo de tarefas pode ter este formato.

```csv
task_id,wcet,period,deadline,offset
T1,1,4,4,0
T2,2,5,5,0
```

Use UTF-8 para preservar acentos. A validação sinaliza identificadores repetidos, campos obrigatórios ausentes, números fracionários e parâmetros inválidos. Para voltar a usar um conjunto pela interface, exporte **Tarefas (CSV)** e importe o arquivo em outra execução. O formato JSON continua disponível nos casos predefinidos, na CLI e nos downloads.

## Percorrer o resultado

Em **Resultado da simulação**, use o **Relógio de eventos** para percorrer os instantes calculados pelo motor. **Início** vai ao primeiro instante, **Anterior** recua uma visita, **Próximo evento** vai ao instante seguinte e **Ir para o fim** vai ao encerramento. Os eventos simultâneos aparecem juntos na mesma visita.

**Reproduzir 2,5 s** avança um instante calculado a cada 2,5 segundos de tela. Use **Pausar** para examinar uma visita. A reprodução também para ao usar um controle manual, trocar o algoritmo em exibição, voltar à configuração ou chegar ao fim.

O tempo atual e os saltos anterior e próximo ajudam a relacionar os eventos ao cursor do Gantt. O comparativo de visitas mostra quantos instantes o motor percorreu e quantas visitas uma contagem unitária de 0 até o horizonte faria. **Voltar à configuração** preserva as entradas para ajustar ou repetir o caso.

Para demonstrar, escolha **Saltos do relógio** e execute. A partir de **Início**, dois cliques em **Próximo evento** mostram `0 → 1 → 100000`. O segundo avanço tem 99.999 unidades. A execução completa visita `0 → 1 → 100000 → 100001 → 200000 → 200001 → 300000`. São sete visitas e dez eventos válidos da fila, diante de 300.001 visitas por passo unitário.

## Ler o Gantt

O eixo horizontal representa tempo e o vertical representa CPUs. Cada cor identifica uma tarefa e o texto identifica sua instância. Um intervalo `[início,fim)` inclui o início e termina antes de incluir o instante final, então barras adjacentes podem compartilhar uma borda.

Passe o ponteiro sobre uma barra para ver tarefa, instância, CPU, início, fim, duração e deadline. As faixas cinza mostram ociosidade. Os marcadores de deadline, perda, preempção e retomada ajudam a localizar ocorrências no registro. A linha do tempo selecionado acompanha os controles de navegação.

## Consultar o registro e as métricas

O painel de eventos mostra o instante selecionado. Ative **Ver detalhes e exportação** e abra **Registro completo de eventos** para consultar toda a execução. Você pode filtrar por tipo de evento, tarefa e processador. A coluna **Origem** distingue eventos da fila, como ativações e conclusões, de ocorrências produzidas pelo escalonamento, como preempções e retomadas.

Em **Instâncias, métricas e exportação**, as abas **Instâncias** e **Métricas** detalham o resultado. A taxa de cumprimento é a proporção de instâncias pontuais entre as que têm deadline até o horizonte. A resposta média usa instâncias concluídas. A espera média considera o tempo observado de todas as instâncias ativadas até conclusão, descarte ou fim da simulação. A utilização global divide a soma dos tempos ocupados por `CPUs × horizonte`.

## Comparar algoritmos

Escolha **Diferença entre RM e EDF**, mantenha a política de continuar e clique em **Comparar algoritmos**. O caso usa uma CPU e horizonte 35. A tarefa A tem período 5 e a tarefa B tem período 7, ambos iguais a seus deadlines relativos.

Na tela **Comparação de algoritmos**, a tabela resume as duas execuções. Em **Algoritmo em exibição**, escolha a política cujo relógio, Gantt e eventos deseja consultar. A mudança volta o relógio ao início daquele resultado.

Compare os resultados em `t=5`. RM dá prioridade a A e interrompe B-J1. Essa instância perde seu prazo em `t=7`. EDF mantém B-J1 porque seu deadline absoluto é 7 e o de A-J2 é 10. B-J1 termina em `t=6`. No horizonte do caso, RM registra uma perda e EDF atende todos os deadlines avaliados.

## Exportar e utilizar a CLI

Ative **Ver detalhes e exportação**, abra **Instâncias, métricas e exportação** e entre na aba **Exportação**. Escolha a opção em **Dados para baixar** e clique em **Baixar arquivo**. O JSON completo preserva a configuração usada e o CSV permite abrir os dados como tabela. Um segmento ocioso tem os identificadores de tarefa e instância vazios. Na comparação, **Comparação completa (JSON)** inclui as duas execuções.

A CLI usa os parâmetros fornecidos no comando. Este exemplo roda EDF com duas CPUs até o instante 40 e mostra como consultar a ajuda.

```powershell
.venv\Scripts\python.exe main.py --input examples/tarefas_basicas.json --algorithm edf --processors 2 --duration 40
.venv\Scripts\python.exe main.py --help
```

Para executar os testes, use o Python do ambiente virtual.

```powershell
.venv\Scripts\python.exe -m pytest -v
```

O roteiro de cinco minutos e as capturas desta interface estão no [guia de apresentação em PDF](../output/pdf/Guia_de_apresentacao_MATA82.pdf).
