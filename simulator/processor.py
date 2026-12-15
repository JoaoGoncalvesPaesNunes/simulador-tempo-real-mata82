"""Processador idêntico e segmentos de execução ou ociosidade [início,fim)."""

from dataclasses import dataclass


@dataclass
class Processor:
    processor_id: int
    job_id: str | None = None
    segment_start: int = 0


@dataclass(frozen=True)
class Segment:
    processor_id: int
    start: int
    end: int
    task_id: str | None = None
    job_id: str | None = None
    absolute_deadline: int | None = None

    @property
    def duration(self) -> int:
        return self.end - self.start
