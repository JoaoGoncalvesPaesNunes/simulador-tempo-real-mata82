"""Eventos futuros e ocorrências registradas são entidades diferentes."""

from dataclasses import dataclass
from enum import Enum


class EventType(str, Enum):
    RELEASE = "release"
    COMPLETION = "completion"
    DEADLINE = "deadline"
    END = "end"


# Conclusão antes do deadline garante que terminar exatamente em D é pontual.
EVENT_PRIORITY = {
    EventType.COMPLETION: 0,
    EventType.DEADLINE: 1,
    EventType.RELEASE: 2,
    EventType.END: 3,
}


@dataclass(frozen=True)
class Event:
    time: int
    event_type: EventType
    job_id: str | None = None
    task_id: str | None = None
    processor_id: int | None = None
    version: int = 0


@dataclass(frozen=True)
class EventRecord:
    sequence: int
    time: int
    event_type: str
    task_id: str | None
    job_id: str | None
    processor_id: int | None
    description: str
    category: str
