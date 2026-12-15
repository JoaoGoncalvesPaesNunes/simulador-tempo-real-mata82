"""Fila heapq com desempate estável e invalidação preguiçosa."""

import heapq
from itertools import count
from typing import Callable

from simulator.event import EVENT_PRIORITY, Event


class EventQueue:
    def __init__(self) -> None:
        self._heap: list[tuple[int, int, int, Event]] = []
        self._sequence = count()

    def push(self, event: Event) -> None:
        heapq.heappush(
            self._heap,
            (event.time, EVENT_PRIORITY[event.event_type], next(self._sequence), event),
        )

    def peek_time(self) -> int:
        return self._heap[0][0]

    def pop_batch(self) -> list[Event]:
        """Retira todo o próximo instante na ordem conclusão/deadline/liberação/fim."""
        instant = self.peek_time()
        events = []
        while self._heap and self._heap[0][0] == instant:
            events.append(heapq.heappop(self._heap)[3])
        return events

    def discard_invalid(self, is_valid: Callable[[Event], bool]) -> int:
        """Elimina cabeças obsoletas antes de consultar o próximo instante válido."""
        removed = 0
        while self._heap and not is_valid(self._heap[0][3]):
            heapq.heappop(self._heap)
            removed += 1
        return removed

    def __bool__(self) -> bool:
        return bool(self._heap)

    def __len__(self) -> int:
        return len(self._heap)
