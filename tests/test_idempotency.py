from triage_agent.slack.idempotency import InMemoryIdempotencyStore


def test_marks_and_detects_duplicate():
    store = InMemoryIdempotencyStore()
    assert not store.already_processed("evt-1")
    store.mark_processed("evt-1")
    assert store.already_processed("evt-1")


def test_distinct_events_are_independent():
    store = InMemoryIdempotencyStore()
    store.mark_processed("evt-1")
    assert not store.already_processed("evt-2")

