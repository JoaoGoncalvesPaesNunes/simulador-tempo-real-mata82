"""Entradas/saídas e execução real da CLI em processo separado."""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from simulator.io import load_tasks, result_to_dict, tasks_from_csv, tasks_from_json, tasks_to_csv, tasks_to_json
from simulator.task import Task

ROOT = Path(__file__).resolve().parents[1]


def test_json_and_csv_round_trip():
    tasks = [Task("T1", 1, 4, 3, 2), Task("T2", 2, 6, 6)]
    assert tasks_from_json(tasks_to_json(tasks)) == tasks
    assert tasks_from_csv(tasks_to_csv(tasks)) == tasks


def test_json_accepts_bare_list_and_object():
    row = {"task_id": "A", "wcet": 1, "period": 4, "deadline": 4, "offset": 0}
    assert tasks_from_json(json.dumps([row])) == tasks_from_json(json.dumps({"tasks": [row]}))


@pytest.mark.parametrize("source", ["{", "{}", "[]", '{"tasks": [{"task_id": "A"}]}'])
def test_invalid_json_rejected(source):
    with pytest.raises((ValueError, TypeError)):
        tasks_from_json(source)


def test_fractional_csv_time_rejected():
    with pytest.raises((ValueError, TypeError)):
        tasks_from_csv("task_id,wcet,period,deadline,offset\nA,1.5,4,4,0\n")


def test_portuguese_csv_aliases_bom_and_semicolon():
    source = "\ufeffTarefa;WCET;Período;Deadline;Offset\nA;1;4;3;2\n"
    assert tasks_from_csv(source) == [Task("A", 1, 4, 3, 2)]


def test_import_rejects_duplicate_identifiers():
    source = "task_id,wcet,period,deadline,offset\nA,1,4,4,0\nA,1,8,8,0\n"
    with pytest.raises(ValueError):
        tasks_from_csv(source)


def test_import_rejects_unknown_task_column():
    source = "task_id,wcet,period,deadline,offset,unknown\nA,1,4,4,0,10\n"
    with pytest.raises(ValueError):
        tasks_from_csv(source)


def test_result_can_be_serialized_as_json(simulate):
    result = simulate([Task("A", 1, 4, 4)], duration=5)
    payload = result_to_dict(result)
    encoded = json.dumps(payload, ensure_ascii=False)
    assert "A-J1" in encoded
    assert len(payload["jobs"]) == 2


def test_cli_exports_actual_results(tmp_path):
    output = tmp_path / "resultado.json"
    export_dir = tmp_path / "dados"
    completed = subprocess.run([
        sys.executable, "main.py", "--input", "examples/tarefas_basicas.json", "--algorithm", "rm",
        "--duration", "12", "--output", str(output), "--export-dir", str(export_dir),
    ], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert completed.returncode == 0, completed.stderr
    assert "Deadlines perdidos: 0" in completed.stdout
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["metrics"]["completed_jobs"] == 6
    assert (export_dir / "eventos.csv").is_file()
    assert (export_dir / "segmentos.csv").is_file()
    assert (export_dir / "metricas.csv").is_file()
    assert len(load_tasks(export_dir / "tarefas.json")) == 3


def test_cli_rejects_invalid_arguments():
    completed = subprocess.run([
        sys.executable, "main.py", "--input", "examples/tarefas_basicas.json", "--processors", "0"
    ], cwd=ROOT, capture_output=True, text=True)
    assert completed.returncode == 2
    assert "Erro:" in completed.stderr


def test_cli_help_lists_only_rm_and_edf():
    completed = subprocess.run([
        sys.executable, "main.py", "--help",
    ], cwd=ROOT, capture_output=True, text=True)
    assert completed.returncode == 0, completed.stderr
    assert "--algorithm {rm,edf}" in completed.stdout


def test_cli_hyperperiod_option(tmp_path):
    output = tmp_path / "resultado.json"
    completed = subprocess.run([
        sys.executable, "main.py", "--input", "examples/tarefas.csv", "--hyperperiod", "--output", str(output)
    ], cwd=ROOT, capture_output=True, text=True)
    assert completed.returncode == 0, completed.stderr
    assert json.loads(output.read_text(encoding="utf-8"))["config"]["duration"] == 12
