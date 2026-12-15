"""Estado de uma ativação individual de uma tarefa."""

from dataclasses import dataclass, field
from enum import Enum

from simulator.task import Task


class JobState(str, Enum):
    READY = "ready"
    RUNNING = "running"
    PREEMPTED = "preempted"
    COMPLETED = "completed"
    DROPPED = "dropped"


@dataclass
class Job:
    task: Task
    number: int
    release_time: int
    job_id: str = field(init=False)
    absolute_deadline: int = field(init=False)
    remaining_time: int = field(init=False)
    start_time: int | None = None
    completion_time: int | None = None
    state: JobState = JobState.READY
    processor_id: int | None = None
    preemptions: int = 0
    migrations: int = 0
    deadline_missed: bool = False
    executed_time: int = 0
    end_time: int | None = None
    last_processor_id: int | None = None
    execution_version: int = 0

    def __post_init__(self) -> None:
        self.job_id = f"{self.task.task_id}-J{self.number}"
        self.absolute_deadline = self.release_time + self.task.deadline
        self.remaining_time = self.task.wcet
