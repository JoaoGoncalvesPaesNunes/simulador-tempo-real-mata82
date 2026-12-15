"""Contratos públicos da fila de eventos futuros."""

import pytest

from simulator.event import Event, EventType
from simulator.event_queue import EventQueue


def test_chronological_order():
    queue = EventQueue()
    for time in (20, 2, 12, 7):
        queue.push(Event(time=time, event_type=EventType.RELEASE))
    observed = []
    while queue:
        observed.append(queue.peek_time())
        assert len(queue.pop_batch()) == 1
    assert observed == [2, 7, 12, 20]


def test_simultaneous_events_have_documented_order():
    queue = EventQueue()
    for kind in (EventType.END, EventType.RELEASE, EventType.DEADLINE, EventType.COMPLETION):
        queue.push(Event(time=7, event_type=kind))
    assert [event.event_type for event in queue.pop_batch()] == [
        EventType.COMPLETION, EventType.DEADLINE, EventType.RELEASE, EventType.END
    ]
    assert not queue


def test_equal_events_keep_insertion_order():
    queue = EventQueue()
    queue.push(Event(time=3, event_type=EventType.RELEASE, task_id="B"))
    queue.push(Event(time=3, event_type=EventType.RELEASE, task_id="A"))
    assert [event.task_id for event in queue.pop_batch()] == ["B", "A"]


def test_invalid_completion_is_removed_before_clock_advance():
    queue = EventQueue()
    queue.push(Event(time=5, event_type=EventType.COMPLETION, version=1))
    queue.push(Event(time=100, event_type=EventType.END))
    assert queue.discard_invalid(lambda event: event.event_type != EventType.COMPLETION) == 1
    assert queue.peek_time() == 100


def test_empty_peek_fails_explicitly():
    with pytest.raises(IndexError):
        EventQueue().peek_time()

