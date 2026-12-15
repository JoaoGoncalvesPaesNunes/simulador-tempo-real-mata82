"""Métricas calculadas sobre jobs, segmentos e saltos reais do relógio."""

from statistics import mean
from typing import TYPE_CHECKING

from simulator.job import JobState
from simulator.validation import total_utilization

if TYPE_CHECKING:
    from simulator.engine import SimulationResult


def calculate_metrics(result: "SimulationResult", processed_events: int | None = None) -> dict:
    jobs = result.jobs
    horizon = result.config.duration
    completed = [job for job in jobs if job.completion_time is not None]
    evaluated = [job for job in jobs if job.absolute_deadline <= horizon]
    on_time_evaluated = sum(
        job.completion_time is not None and job.completion_time <= job.absolute_deadline
        for job in evaluated
    )
    responses = [job.completion_time - job.release_time for job in completed]
    waiting = [
        (job.end_time if job.end_time is not None else horizon) - job.release_time - job.executed_time
        for job in jobs
    ]
    occupied = {i + 1: 0 for i in range(result.config.processors)}
    for segment in result.segments:
        if segment.job_id is not None:
            occupied[segment.processor_id] += segment.duration
    jumps = [end - start for start, end in zip(result.clock_times, result.clock_times[1:])]
    return {
        "activated_jobs": len(jobs),
        "completed_jobs": len(completed),
        "on_time_jobs": sum(job.completion_time <= job.absolute_deadline for job in completed),
        "missed_deadlines": sum(job.deadline_missed for job in jobs),
        "evaluated_deadlines": len(evaluated),
        "deadline_compliance_percent": 100 * on_time_evaluated / len(evaluated) if evaluated else None,
        "future_deadline_jobs": sum(job.absolute_deadline > horizon for job in jobs),
        "incomplete_jobs": sum(job.state not in (JobState.COMPLETED, JobState.DROPPED) for job in jobs),
        "dropped_jobs": sum(job.state == JobState.DROPPED for job in jobs),
        "average_response_time": mean(responses) if responses else None,
        "max_response_time": max(responses) if responses else None,
        "average_waiting_time": mean(waiting) if waiting else None,
        "preemptions": sum(job.preemptions for job in jobs),
        "migrations": sum(job.migrations for job in jobs),
        "idle_time_by_processor": {cpu: horizon - busy for cpu, busy in occupied.items()},
        "utilization_by_processor": {cpu: busy / horizon for cpu, busy in occupied.items()},
        "global_utilization": sum(occupied.values()) / (len(occupied) * horizon),
        "processed_events": processed_events if processed_events is not None else sum(event.category == "future" for event in result.events),
        "visited_instants": len(result.clock_times),
        "clock_advances": len(jumps),
        "average_clock_jump": mean(jumps) if jumps else 0,
        "max_clock_jump": max(jumps, default=0),
        "unit_step_instants": horizon + 1,
        "instant_reduction_percent": 100 * (1 - len(result.clock_times) / (horizon + 1)),
        "theoretical_utilization": float(total_utilization(result.tasks)),
    }
