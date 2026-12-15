# Cenários e resultados esperados

As sequências abaixo foram calculadas manualmente. Intervalos são `[início,fim)`. Use a política **continuar**. Ativações no horizonte final não são criadas. Os testes comparam essas contas ao motor.

| Arquivo | Algoritmo | CPUs | Horizonte | Resultado esperado |
|---|---|---:|---:|---|
| tarefas_basicas.json | RM, EDF ou DM | 1 | 12 | 6 jobs concluídos; nenhuma perda; ocupação 50% |
| tarefas_preempcao.json | RM | 1 | 8 | 1 preempção; B retoma em 3; 3 jobs concluídos |
| tarefas_rm_vs_edf.json | comparar | 1 | 35 | RM/DM: 1 perda; EDF: nenhuma perda |
| tarefas_deadline_miss.json | RM | 1 | 20 | 9 jobs ativados; 6 concluídos; 4 perdas; ocupação 100% |
| tarefas_multiprocessador.json | RM | 2 | 12 | 8 jobs concluídos; nenhuma perda; ocupação global 75% |
| tarefas_eventos_discretos.json | EDF | 1 | 300000 | 3 jobs concluídos; somente 7 instantes visitados |
| tarefas_migracao.json | RM | 2 | 8 | 1 preempção; 1 migração; B conclui em 6 |

## 1. Básico

`T1 0–1; T2 1–2; T3 2–3; ocioso 3–4; T1 4–5; ocioso 5–6; T2 6–7; ocioso 7–8; T1 8–9; ocioso 9–12`.

Tempo ocupado = 6. Respostas dos seis jobs: 1, 2, 3, 1, 1 e 1; média = 1,5. Esperas: 0, 1, 2, 0, 0 e 0; média = 0,5. Todos os seis deadlines ocorrem até 12 e são cumpridos.

## 2. Preempção

`B 0–2; A 2–3; B 3–6; A 6–7; ocioso 7–8`.

Em 2, A é liberada e tem período 4, menor que 20 de B. A antiga previsão de conclusão de B em 5 é invalidada; **o relógio não visita 5**. Instantes: `0 → 2 → 3 → 6 → 7 → 8`. O primeiro deadline de A ocorre em 6; o deadline de B e o segundo de A ficam após o horizonte e não entram no denominador da taxa.

## 3. RM versus EDF

`U = 2/5 + 4/7 = 34/35 < 1`. As tarefas são periódicas, independentes, preemptivas e têm deadlines implícitos em uma CPU; portanto o teste clássico de EDF se aplica. O limite suficiente de RM para duas tarefas é aproximadamente 0,8284; estar acima dele não seria, por si só, uma prova de falha. A sequência seguinte fornece o contraexemplo concreto para RM:

RM: `A 0–2; B 2–5; A 5–7; B 7–8`. B-J1 tem deadline 7, mas conclui em 8. Continuando até 35, somente essa instância perde prazo. DM coincide com RM porque D=T.

EDF: `A 0–2; B 2–6; A 6–8; B 8–12; A 12–14; B 14–15; A 15–17; B 17–20; A 20–22; B 22–26; A 26–28; B 28–32; A 32–34; ocioso 34–35`.

Em 5, EDF mantém B-J1, cujo deadline 7 precede o deadline 10 de A-J2. Todas as 12 instâncias concluem no prazo no horizonte 35. Em ambos os algoritmos, ocupação = 34/35. A garantia teórica decorre das hipóteses do teste, enquanto o Gantt mostra apenas o intervalo simulado.

## 4. Sobrecarga

`U = 3/4 + 3/5 = 1,35`, acima da capacidade de uma CPU. Para RM:

`A 0–3; B 3–4; A 4–7; B 7–8; A 8–11; B 11–12; A 12–15; B 15–16; A 16–19; B 19–20`.

As cinco instâncias de A concluem pontualmente; B-J1 conclui atrasada em 12; B-J2 permanece incompleta e B-J3/B-J4 ainda não executaram. Os quatro deadlines de B em 5, 10, 15 e 20 são perdidos. Cumprimento = 5/9 = 55,56%. Não há tempo ocioso. A opção descartar produzirá um resultado diferente e deve ser analisada separadamente.

## 5. Duas CPUs

CPU1: `A 0–3; C 3–5; ocioso 5–6; A 6–9; C 9–11; ocioso 11–12`.

CPU2: `B 0–3; D 3–4; ocioso 4–6; B 6–9; D 9–10; ocioso 10–12`.

Ocupação CPU1 = 10/12; CPU2 = 8/12; global = 18/24 = 75%. A utilização teórica das tarefas é 1,375 (3/6 + 3/6 + 2/8 + 1/8); a ocupação observada pode diferir no horizonte finito, pois os últimos jobs de C e D têm deadlines posteriores a 12. Não aplicar limites uniprocessados a esse cenário.

## 6. Eventos discretos

Execuções: `P 0–1`, `P 100000–100001`, `P 200000–200001`; demais segmentos ociosos. Relógio: `0 → 1 → 100000 → 100001 → 200000 → 200001 → 300000`.

São 6 avanços, salto máximo 99999 e 300001 instantes inteiros em uma abordagem unitária incluindo os dois extremos. A fila processa 3 ativações + 3 conclusões + 3 deadlines + 1 encerramento = 10 eventos futuros, distribuídos em sete instantes.

## 7. Migração

CPU1: `A 0–3; B 3–6; ocioso 6–8`.

CPU2: `B 0–2; H 2–6; ocioso 6–8`.

H tem maior prioridade e interrompe B em 2. A conserva a CPU1 até concluir em 3. B retoma na CPU1 enquanto H ocupa CPU2, gerando uma migração real. Nenhuma instância executa simultaneamente nas duas CPUs. Ocupação global = 12/16 = 75%. Os deadlines ainda estão no futuro em H=8; a taxa de cumprimento fica sem valor, em vez de presumir 100%.

## CLI

```powershell
python main.py --input examples/tarefas_rm_vs_edf.json --algorithm edf --duration 35
python main.py --input examples/tarefas_migracao.json --algorithm rm --processors 2 --duration 8 --export-dir saida
python main.py --input examples/tarefas.csv --algorithm rm --hyperperiod
```

Os campos `name`, `description` e `recommended` são metadados para consulta. A CLI usa as opções fornecidas no comando; não altera silenciosamente configurações a partir dos metadados.
