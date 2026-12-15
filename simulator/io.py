"""Importação validada e exportação sem depender de Pandas ou Streamlit."""

import csv
import io
import json
import re
from dataclasses import asdict, is_dataclass
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Iterable

from simulator.task import Task
from simulator.validation import validate_task_set

if TYPE_CHECKING:
    from simulator.engine import SimulationResult

MAX_INPUT_BYTES = 5 * 1024 * 1024
ALIASES = {
    "task_id": "task_id", "tarefa": "task_id", "nome": "task_id", "id": "task_id",
    "wcet": "wcet", "c": "wcet", "execucao": "wcet", "execução": "wcet",
    "period": "period", "período": "period", "periodo": "period", "t": "period",
    "deadline": "deadline", "d": "deadline",
    "offset": "offset", "o": "offset",
}


def _check_size(text: str) -> None:
    if len(text.encode("utf-8")) > MAX_INPUT_BYTES:
        raise ValueError("O arquivo de entrada deve ter no máximo 5 MiB.")


def _normalize_record(record: dict, *, csv_input: bool = False) -> Task:
    if not isinstance(record, dict):
        raise ValueError("Cada tarefa deve ser um objeto com os parâmetros da tarefa.")
    normalized = {}
    for key, value in record.items():
        name = ALIASES.get(str(key).strip().lower())
        if name is None:
            raise ValueError(f"Coluna de tarefa desconhecida: {key}.")
        if name in normalized:
            raise ValueError(f"Parâmetro duplicado: {name}.")
        normalized[name] = value
    missing = {"task_id", "wcet", "period", "deadline"} - normalized.keys()
    if missing:
        raise ValueError(f"Parâmetros ausentes: {', '.join(sorted(missing))}.")
    normalized.setdefault("offset", 0)
    if csv_input:
        for name in ("wcet", "period", "deadline", "offset"):
            value = normalized[name]
            if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
                normalized[name] = int(value)
            elif name == "offset" and value in (None, ""):
                normalized[name] = 0
            elif not isinstance(value, int):
                raise ValueError(f"{name} deve conter um número inteiro no CSV.")
    return Task(**normalized)


def tasks_from_json(text: str) -> list[Task]:
    _check_size(text)
    try:
        data = json.loads(text.lstrip("\ufeff"))
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError(f"JSON inválido: {error}") from error
    if isinstance(data, dict):
        data = data.get("tasks")
    if not isinstance(data, list):
        raise ValueError("O JSON deve conter uma lista de tarefas ou um objeto com a chave tasks.")
    tasks = [_normalize_record(record) for record in data]
    validate_task_set(tasks)
    return tasks


def tasks_from_csv(text: str) -> list[Task]:
    _check_size(text)
    # Tanto vírgula quanto ponto e vírgula são comuns no Excel brasileiro.
    content = text.lstrip("\ufeff")
    delimiter = ";" if ";" in content.partition("\n")[0] else ","
    try:
        reader = csv.DictReader(io.StringIO(content, newline=""), delimiter=delimiter, strict=True)
        headers = [ALIASES.get(name.strip().lower(), name.strip().lower())
                   for name in (reader.fieldnames or [])]
        if len(set(headers)) != len(headers):
            raise ValueError("O CSV contém colunas duplicadas para o mesmo parâmetro.")
        tasks = [_normalize_record(record, csv_input=True) for record in reader]
    except csv.Error as error:
        raise ValueError(f"CSV inválido: {error}") from error
    validate_task_set(tasks)
    return tasks


def load_tasks(path: str | Path) -> list[Task]:
    path = Path(path)
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError("O arquivo de entrada deve ter no máximo 5 MiB.")
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        return tasks_from_json(text)
    if path.suffix.lower() == ".csv":
        return tasks_from_csv(text)
    raise ValueError("Formato não suportado. Utilize arquivos .json ou .csv.")


def tasks_to_json(tasks: list[Task]) -> str:
    return json.dumps({"tasks": [asdict(task) for task in tasks]}, ensure_ascii=False, indent=2)


def tasks_to_csv(tasks: list[Task]) -> str:
    return records_to_csv([asdict(task) for task in tasks])


def _json_value(value):
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return _json_value(asdict(value))
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def result_to_dict(result: "SimulationResult") -> dict:
    jobs = []
    for job in result.jobs:
        row = asdict(job)
        row.pop("task")
        jobs.append({"task_id": job.task.task_id, **_json_value(row)})
    return {
        "tasks": _json_value(result.tasks),
        "config": _json_value(result.config),
        "jobs": jobs,
        "segments": _json_value(result.segments),
        "events": _json_value(result.events),
        "clock_times": list(result.clock_times),
        "metrics": _json_value(result.metrics),
    }


def records_to_csv(records: Iterable) -> str:
    rows = [_json_value(row) for row in records]
    if not rows:
        return ""
    fields = list(dict.fromkeys(key for row in rows for key in row))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({
            key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
            for key, value in row.items()
        })
    return output.getvalue()
