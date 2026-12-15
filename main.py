"""Interface de linha de comando, independente do Streamlit."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Sequence

from simulator.engine import SimulationConfig, SimulationEngine, SimulationResult
from simulator.io import load_tasks, records_to_csv, result_to_dict, tasks_to_csv, tasks_to_json
from simulator.validation import hyperperiod


def build_parser() -> argparse.ArgumentParser:
    """Descreve as opções públicas da aplicação de terminal."""
    parser = argparse.ArgumentParser(
        description="Simulador de eventos discretos para tarefas periódicas de tempo real."
    )
    parser.add_argument("--input", required=True, type=Path, help="Arquivo de tarefas JSON ou CSV.")
    parser.add_argument("--algorithm", choices=("rm", "edf", "dm"), default="edf", help="Algoritmo (padrão: edf).")
    parser.add_argument("--processors", type=int, default=1, help="Quantidade de processadores (padrão: 1).")
    parser.add_argument("--duration", type=int, default=40, help="Horizonte de simulação (padrão: 40).")
    parser.add_argument("--hyperperiod", action="store_true", help="Usa o MMC dos períodos como horizonte.")
    parser.add_argument("--deadline-policy", choices=("continue", "drop"), default="continue", help="Continuar ou descartar jobs atrasados.")
    parser.add_argument("--output", type=Path, help="Salva o resultado completo em JSON.")
    parser.add_argument("--export-dir", type=Path, help="Exporta tarefas, eventos, segmentos e métricas nesta pasta.")
    return parser


def export_result(result: SimulationResult, directory: Path) -> None:
    """Exporta dados produzidos pelo motor, sem recalcular o escalonamento."""
    directory.mkdir(parents=True, exist_ok=True)
    files = {
        "tarefas.json": tasks_to_json(result.tasks),
        "tarefas.csv": tasks_to_csv(result.tasks),
        "resultado.json": json.dumps(result_to_dict(result), ensure_ascii=False, indent=2),
        "eventos.csv": records_to_csv([asdict(event) for event in result.events]),
        "segmentos.csv": records_to_csv([asdict(segment) for segment in result.segments]),
        "metricas.json": json.dumps(result.metrics, ensure_ascii=False, indent=2),
        "metricas.csv": records_to_csv([
            {"metrica": name, "valor": json.dumps(value, ensure_ascii=False)}
            for name, value in result.metrics.items()
        ]),
    }
    for name, content in files.items():
        (directory / name).write_text(content, encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    """Executa uma simulação e retorna um código de saída apropriado ao terminal."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        tasks = load_tasks(args.input)
        duration = hyperperiod(tasks) if args.hyperperiod else args.duration
        config = SimulationConfig(
            algorithm=args.algorithm,
            processors=args.processors,
            duration=duration,
            deadline_policy=args.deadline_policy,
        )
        result = SimulationEngine(tasks, config).run()
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(result_to_dict(result), ensure_ascii=False, indent=2), encoding="utf-8"
            )
        if args.export_dir:
            export_result(result, args.export_dir)
    except (ValueError, OSError, TypeError) as error:
        parser.exit(2, f"Erro: {error}\n")

    metrics = result.metrics
    compliance = metrics["deadline_compliance_percent"]
    compliance_text = "sem deadlines avaliados" if compliance is None else f"{compliance:.2f}%"
    print(f"Algoritmo: {args.algorithm.upper()} | Processadores: {args.processors} | Horizonte: {duration}")
    print(f"Instâncias ativadas: {metrics['activated_jobs']} | Concluídas: {metrics['completed_jobs']}")
    print(f"Deadlines perdidos: {metrics['missed_deadlines']} | Cumprimento: {compliance_text}")
    print(f"Utilização global: {100 * metrics['global_utilization']:.2f}%")
    print(f"Preempções: {metrics['preemptions']} | Migrações: {metrics['migrations']}")
    print(f"Eventos processados: {metrics['processed_events']} | Instantes visitados: {metrics['visited_instants']}")
    print("Relógio: " + " -> ".join(map(str, result.clock_times[:60])) + (" -> …" if len(result.clock_times) > 60 else ""))
    if args.output:
        print(f"Resultado salvo em: {args.output.resolve()}")
    if args.export_dir:
        print(f"Exportações salvas em: {args.export_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
