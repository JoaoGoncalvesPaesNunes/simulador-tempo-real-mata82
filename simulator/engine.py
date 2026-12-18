"""Motor global preemptivo que avança exclusivamente entre eventos válidos."""

from dataclasses import dataclass, field

from schedulers import get_scheduler
from simulator.event import Event, EventRecord, EventType
from simulator.event_queue import EventQueue
from simulator.job import Job, JobState
from simulator.processor import Processor, Segment
from simulator.task import Task, require_integer
from simulator.validation import MAX_JOBS, estimate_jobs, validate_task_set


@dataclass(frozen=True)
class SimulationConfig:
    algorithm: str = "edf"
    processors: int = 1
    duration: int = 40
    deadline_policy: str = "continue"

    def __post_init__(self) -> None:
        scheduler = get_scheduler(self.algorithm)
        object.__setattr__(self, "algorithm", scheduler.name)
        object.__setattr__(self, "processors", require_integer("Processadores", self.processors))
        object.__setattr__(self, "duration", require_integer("Horizonte", self.duration))
        if self.processors > 64:
            raise ValueError("O limite é de 64 processadores.")
        if self.deadline_policy not in ("continue", "drop"):
            raise ValueError("Política de deadline inválida. Use continue ou drop.")


@dataclass
class SimulationResult:
    tasks: list[Task]
    config: SimulationConfig
    jobs: list[Job]
    segments: list[Segment]
    events: list[EventRecord]
    clock_times: list[int]
    metrics: dict = field(default_factory=dict)


class SimulationEngine:
    """Cada execução usa uma fila compartilhada e CPUs de capacidade unitária."""

    def __init__(self, tasks: list[Task], config: SimulationConfig | None = None) -> None:
        self.tasks = list(tasks)
        validate_task_set(self.tasks)
        self.config = config or SimulationConfig()
        if estimate_jobs(self.tasks, self.config.duration) > MAX_JOBS:
            raise ValueError(
                f"O cenário excede {MAX_JOBS:,} instâncias. Reduza o horizonte ou aumente os períodos."
            )
        self.scheduler = get_scheduler(self.config.algorithm)
        self.queue = EventQueue()
        self.processors = [Processor(i + 1) for i in range(self.config.processors)]
        self._tasks_by_id = {task.task_id: task for task in self.tasks}
        self._jobs_by_id: dict[str, Job] = {}
        self._active: dict[str, Job] = {}
        self._jobs: list[Job] = []
        self._segments: list[Segment] = []
        self._records: list[EventRecord] = []
        self._clock_times = [0]
        self._idle_announced: set[int] = set()
        self._time = 0
        self._processed_events = 0
        self._has_run = False

    def run(self) -> SimulationResult:
        """Retira um lote por instante; nunca percorre unidades intermediárias."""
        if self._has_run:
            raise RuntimeError("Crie um novo motor para cada execução.")
        self._has_run = True

        # EVENTOS DISCRETOS: agende o fim e a primeira liberação de cada tarefa.
        self.queue.push(Event(self.config.duration, EventType.END))
        for task in sorted(self.tasks, key=lambda task: task.task_id):
            if task.offset < self.config.duration:
                self.queue.push(Event(task.offset, EventType.RELEASE, task_id=task.task_id))
        if self.queue.peek_time() > 0:
            # O início é uma fronteira observada mesmo quando a primeira liberação é futura.
            self._reschedule()

        # EVENTOS DISCRETOS: avance ao menor instante válido da fila.
        # Cada visita fica em clock_times, que a interface usa na reprodução.
        while self.queue:
            # Conclusões canceladas por preempção são removidas antes de escolher o salto.
            self.queue.discard_invalid(self._is_valid)
            if not self.queue:
                break
            # _advance_to desconta todo o intervalo e atualiza o relógio de uma vez.
            self._advance_to(self.queue.peek_time())

            # Processe juntos os eventos simultâneos antes de escolher novas execuções.
            batch = self.queue.pop_batch()
            ended = False
            for event in batch:
                if not self._is_valid(event):
                    continue
                self._processed_events += 1
                if event.event_type == EventType.COMPLETION:
                    self._complete(event)
                elif event.event_type == EventType.DEADLINE:
                    self._check_deadline(event)
                elif event.event_type == EventType.RELEASE:
                    self._release(event)
                else:
                    self._record("Encerramento", "Horizonte de simulação alcançado.", category="future")
                    ended = True
            if ended:
                break
            self._reschedule()

        for processor in self.processors:
            self._close_segment(processor)
        for job in self._active.values():
            job.end_time = self._time

        result = SimulationResult(
            self.tasks, self.config, self._jobs, self._segments,
            self._records, self._clock_times,
        )
        from simulator.metrics import calculate_metrics

        result.metrics = calculate_metrics(result, self._processed_events)
        return result

    def _advance_to(self, next_time: int) -> None:
        """Consome delta em cada CPU ocupada e salta diretamente ao próximo evento."""
        delta = next_time - self._time
        if delta < 0:
            raise RuntimeError("A fila tentou fazer o relógio retroceder.")
        for processor in self.processors:
            if processor.job_id is not None:
                job = self._jobs_by_id[processor.job_id]
                if delta > job.remaining_time:
                    raise RuntimeError("Execução ultrapassou o tempo restante da instância.")
                job.remaining_time -= delta
                job.executed_time += delta
        self._time = next_time
        if self._clock_times[-1] != next_time:
            self._clock_times.append(next_time)

    def _is_valid(self, event: Event) -> bool:
        if event.event_type != EventType.COMPLETION:
            return True
        job = self._jobs_by_id.get(event.job_id)
        return (
            job is not None and job.state == JobState.RUNNING
            and job.execution_version == event.version
            and job.processor_id == event.processor_id
        )

    def _release(self, event: Event) -> None:
        task = self._tasks_by_id[event.task_id]
        number = (self._time - task.offset) // task.period + 1
        job = Job(task, number, self._time)
        self._jobs.append(job)
        self._jobs_by_id[job.job_id] = job
        self._active[job.job_id] = job
        self._record("Ativação", "Instância liberada na fila de prontas.", job, category="future")
        next_release = self._time + task.period
        if next_release < self.config.duration:
            self.queue.push(Event(next_release, EventType.RELEASE, task_id=task.task_id))
        if job.absolute_deadline <= self.config.duration:
            self.queue.push(Event(
                job.absolute_deadline, EventType.DEADLINE,
                job_id=job.job_id, task_id=task.task_id,
            ))

    def _complete(self, event: Event) -> None:
        job = self._jobs_by_id[event.job_id]
        if job.remaining_time != 0:
            raise RuntimeError("Conclusão recebida antes de consumir todo o WCET.")
        cpu_id = job.processor_id
        self._detach(job)
        job.state = JobState.COMPLETED
        job.completion_time = self._time
        job.end_time = self._time
        self._active.pop(job.job_id)
        self._record("Conclusão", "Execução da instância concluída.", job, cpu_id, "future")

    def _check_deadline(self, event: Event) -> None:
        job = self._jobs_by_id[event.job_id]
        self._record(
            "Verificação de deadline", "Deadline absoluto alcançado.",
            job, job.processor_id, category="future",
        )
        if job.state == JobState.COMPLETED:
            return
        job.deadline_missed = True
        self._record("Perda de deadline", "Instância não concluída no prazo.", job, job.processor_id)
        if self.config.deadline_policy == "drop":
            cpu_id = job.processor_id
            if cpu_id is not None:
                self._detach(job)
            job.execution_version += 1
            job.state = JobState.DROPPED
            job.end_time = self._time
            self._active.pop(job.job_id)
            self._record("Descarte", "Instância descartada conforme a política configurada.", job, cpu_id)

    def _detach(self, job: Job) -> None:
        processor = self.processors[job.processor_id - 1]
        self._close_segment(processor)
        processor.job_id = None
        processor.segment_start = self._time
        job.processor_id = None

    def _reschedule(self) -> None:
        selected = self.scheduler.select(self._active.values(), self.config.processors)
        selected_ids = {job.job_id for job in selected}
        # Quem continua selecionado mantém sua CPU e seu evento de conclusão.
        for processor in self.processors:
            if processor.job_id is not None and processor.job_id not in selected_ids:
                job = self._jobs_by_id[processor.job_id]
                cpu_id = processor.processor_id
                self._detach(job)
                job.state = JobState.PREEMPTED
                job.execution_version += 1
                job.preemptions += 1
                self._record("Preempção", "Instância interrompida por uma de maior prioridade.", job, cpu_id)

        free = {p.processor_id: p for p in self.processors if p.job_id is None}
        pending = [job for job in selected if job.processor_id is None]
        # Reserva afinidade antes de preencher outras CPUs, evitando migrações gratuitas.
        for job in pending:
            if job.last_processor_id in free:
                self._dispatch(job, free.pop(job.last_processor_id))
        for job in pending:
            if job.processor_id is None:
                self._dispatch(job, free.pop(min(free)))
        for processor in self.processors:
            if processor.job_id is None and processor.processor_id not in self._idle_announced:
                self._record("Processador ocioso", "Processador aguarda uma instância pronta.", processor_id=processor.processor_id)
                self._idle_announced.add(processor.processor_id)

    def _dispatch(self, job: Job, processor: Processor) -> None:
        self._close_segment(processor)  # Fecha a ociosidade, se tiver duração positiva.
        if job.last_processor_id is not None and job.last_processor_id != processor.processor_id:
            job.migrations += 1
            self._record(
                "Migração", f"Instância migrou da CPU {job.last_processor_id} para a CPU {processor.processor_id}.",
                job, processor.processor_id,
            )
        first_run = job.start_time is None
        if first_run:
            job.start_time = self._time
        job.state = JobState.RUNNING
        job.processor_id = processor.processor_id
        job.last_processor_id = processor.processor_id
        job.execution_version += 1
        processor.job_id = job.job_id
        processor.segment_start = self._time
        self._idle_announced.discard(processor.processor_id)
        self._record(
            "Início da execução" if first_run else "Retomada da execução",
            "Instância despachada para execução.", job, processor.processor_id,
        )
        completion_time = self._time + job.remaining_time
        if completion_time <= self.config.duration:
            self.queue.push(Event(
                completion_time, EventType.COMPLETION, job.job_id,
                job.task.task_id, processor.processor_id, job.execution_version,
            ))

    def _close_segment(self, processor: Processor) -> None:
        if processor.segment_start >= self._time:
            return
        job = self._jobs_by_id.get(processor.job_id)
        self._segments.append(Segment(
            processor.processor_id, processor.segment_start, self._time,
            job.task.task_id if job else None,
            job.job_id if job else None,
            job.absolute_deadline if job else None,
        ))
        processor.segment_start = self._time

    def _record(
        self, event_type: str, description: str, job: Job | None = None,
        processor_id: int | None = None, category: str = "occurrence",
    ) -> None:
        self._records.append(EventRecord(
            len(self._records) + 1, self._time, event_type,
            job.task.task_id if job else None, job.job_id if job else None,
            processor_id, description, category,
        ))
