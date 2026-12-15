"""Auxiliares de testes: expectativas são independentes da implementação do motor."""

import pytest

from simulator.engine import SimulationConfig, SimulationEngine


@pytest.fixture
def simulate():
    def run(tasks, *, algorithm="rm", processors=1, duration=20, deadline_policy="continue"):
        return SimulationEngine(tasks, SimulationConfig(
            algorithm=algorithm, processors=processors, duration=duration, deadline_policy=deadline_policy
        )).run()
    return run


def running_segments(result):
    """Ignora segmentos ociosos e ordena pela CPU e pelo início."""
    return sorted(
        (segment.processor_id, segment.start, segment.end, segment.job_id)
        for segment in result.segments if segment.job_id is not None
    )


def assert_schedule_invariants(result):
    """Confere conservação do trabalho, exclusão mútua e cobertura do horizonte."""
    jobs = {job.job_id: job for job in result.jobs}
    for processor_id in range(1, result.config.processors + 1):
        segments = sorted(
            (segment for segment in result.segments if segment.processor_id == processor_id),
            key=lambda segment: segment.start,
        )
        assert segments[0].start == 0
        assert segments[-1].end == result.config.duration
        for left, right in zip(segments, segments[1:]):
            assert left.end == right.start
        for segment in segments:
            assert segment.start < segment.end
            if segment.job_id is not None:
                assert segment.start >= jobs[segment.job_id].release_time
    for job in result.jobs:
        segments = sorted(
            (segment for segment in result.segments if segment.job_id == job.job_id),
            key=lambda segment: segment.start,
        )
        for left, right in zip(segments, segments[1:]):
            assert left.end <= right.start, f"{job.job_id} executou em duas CPUs simultaneamente"
        executed = sum(segment.end - segment.start for segment in segments)
        assert executed == job.executed_time
        assert 0 <= executed <= job.task.wcet
        assert job.remaining_time == job.task.wcet - executed

