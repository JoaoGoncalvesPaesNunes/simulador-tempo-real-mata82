"""Oráculo independente: passos unitários SOMENTE no teste, nunca no motor.

Compara o motor orientado a eventos a um modelo pequeno e deliberadamente
simples. A referência visita cada inteiro para verificar cenários aleatórios
reprodutíveis; os testes manuais nos outros módulos fornecem exemplos didáticos.
"""

import random

import pytest

from simulator.engine import SimulationConfig, SimulationEngine
from simulator.task import Task


def reference_schedule(tasks, algorithm, processors, horizon, policy):
    """Modelo sem heap, eventos de conclusão, versões ou alocação de CPUs."""
    jobs = {}
    selected_by_time = []
    for time in range(horizon + 1):
        for job in jobs.values():
            if job["remaining"] == 0 and job["completed"] is None:
                job["completed"] = time
            if job["deadline"] == time and job["completed"] is None:
                job["missed"] = True
                job["dropped"] = policy == "drop"
        if time == horizon:
            break
        for task in tasks:
            if time >= task.offset and (time - task.offset) % task.period == 0:
                number = (time - task.offset) // task.period + 1
                jobs[f"{task.task_id}-J{number}"] = {
                    "task": task, "number": number, "release": time,
                    "deadline": time + task.deadline, "remaining": task.wcet,
                    "completed": None, "missed": False, "dropped": False,
                }

        def rank(item):
            _, job = item
            priority = {
                "rm": job["task"].period,
                "dm": job["task"].deadline,
                "edf": job["deadline"],
            }[algorithm]
            return priority, job["release"], job["task"].task_id, job["number"]

        ready = [(key, job) for key, job in jobs.items()
                 if job["remaining"] > 0 and not job["dropped"]]
        selected = sorted(ready, key=rank)[:processors]
        selected_by_time.append({key for key, _ in selected})
        for _, job in selected:
            job["remaining"] -= 1
    return jobs, selected_by_time


@pytest.mark.parametrize("algorithm", ["rm", "edf", "dm"])
@pytest.mark.parametrize("policy", ["continue", "drop"])
def test_event_engine_matches_independent_reference(algorithm, policy):
    randomizer = random.Random(8242)
    for _ in range(30):
        tasks = [Task(f"T{index}", randomizer.randint(1, 7), randomizer.randint(1, 12),
                      randomizer.randint(1, 15), randomizer.randint(0, 8))
                 for index in range(randomizer.randint(1, 5))]
        horizon = randomizer.randint(3, 30)
        processors = randomizer.randint(1, 4)
        expected_jobs, expected_selection = reference_schedule(
            tasks, algorithm, processors, horizon, policy,
        )
        result = SimulationEngine(tasks, SimulationConfig(algorithm, processors, horizon, policy)).run()
        for time, expected in enumerate(expected_selection):
            actual = {segment.job_id for segment in result.segments
                      if segment.job_id is not None and segment.start <= time < segment.end}
            assert actual == expected, (tasks, algorithm, policy, time)
        assert {job.job_id for job in result.jobs} == set(expected_jobs)
        for job in result.jobs:
            expected = expected_jobs[job.job_id]
            assert job.completion_time == expected["completed"]
            assert job.deadline_missed == expected["missed"]
            assert job.remaining_time == expected["remaining"]
