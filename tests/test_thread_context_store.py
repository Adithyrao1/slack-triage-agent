from triage_agent.slack.thread_context_store import InMemoryThreadContextStore


def test_get_on_untracked_thread_returns_none():
    store = InMemoryThreadContextStore()
    assert store.get("thread-1") is None


def test_set_then_get_returns_stored_text():
    store = InMemoryThreadContextStore()
    store.set("thread-1", "original report")
    assert store.get("thread-1") == "original report"


def test_clear_removes_thread():
    store = InMemoryThreadContextStore()
    store.set("thread-1", "original report")
    store.clear("thread-1")
    assert store.get("thread-1") is None


def test_distinct_threads_are_independent():
    store = InMemoryThreadContextStore()
    store.set("thread-1", "report A")
    store.set("thread-2", "report B")
    assert store.get("thread-1") == "report A"
    assert store.get("thread-2") == "report B"

