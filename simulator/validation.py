"""Validações compartilhadas e testes teóricos sob hipóteses explícitas."""

from math import lcm
from fractions import Fraction

from simulator.task import Task

MAX_TASKS = 200
MAX_JOBS = 50_000


def validate_task_set(tasks: list[Task]) -> None:
    if not tasks:
        raise ValueError("Cadastre ao menos uma tarefa.")
    if len(tasks) > MAX_TASKS:
        raise ValueError(f"O limite é de {MAX_TASKS} tarefas por simulação.")
    if any(not isinstance(task, Task) for task in tasks):
        raise ValueError("Cada item do conjunto deve ser uma Task válida.")
    identifiers = [task.task_id for task in tasks]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Os identificadores das tarefas devem ser únicos.")


def hyperperiod(tasks: list[Task]) -> int:
    """MMC exato dos períodos, sem percorrer unidades de tempo."""
    validate_task_set(tasks)
    return lcm(*(task.period for task in tasks))


def estimate_jobs(tasks: list[Task], duration: int) -> int:
    return sum(
        (duration - 1 - task.offset) // task.period + 1
        for task in tasks if task.offset < duration
    )


def total_utilization(tasks: list[Task]) -> Fraction:
    """Soma racional exata; arredondamento não pode decidir uma garantia teórica."""
    return sum((Fraction(task.wcet, task.period) for task in tasks), Fraction())


def theoretical_analysis(tasks: list[Task], processors: int = 1) -> dict:
    validate_task_set(tasks)
    exact_utilization = total_utilization(tasks)
    utilization = float(exact_utilization)
    bound = len(tasks) * (2 ** (1 / len(tasks)) - 1)
    applicable = (
        processors == 1
        and all(task.deadline == task.period and task.offset == 0 for task in tasks)
    )
    reason = (
        "Aplicável: uma CPU, tarefas independentes, preemptivas, síncronas, "
        "sem bloqueios e deadlines implícitos (D = T)."
        if applicable else
        "Não aplicável nesta análise conservadora: exige uma CPU, D = T e offsets zero. "
        "Os testes uniprocessados não se transferem ao escalonamento global."
    )
    return {
        "utilization": utilization,
        "rm_bound": bound,
        "applicable": applicable,
        "reason": reason,
        # U <= n*(2**(1/n)-1) equivale a (1+U/n)**n <= 2.
        # Esta forma evita aproximar a raiz na decisão (o limite exibido é float).
        "rm_sufficient": (1 + exact_utilization / len(tasks)) ** len(tasks) <= 2 if applicable else None,
        "edf_feasible": exact_utilization <= 1 if applicable else None,
    }
