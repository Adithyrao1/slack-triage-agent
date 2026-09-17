import boto3
from moto import mock_aws

from triage_agent.slack.thread_context_store import DynamoDbThreadContextStore, InMemoryThreadContextStore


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


def _create_table(name: str) -> None:
    boto3.client("dynamodb").create_table(
        TableName=name,
        KeySchema=[{"AttributeName": "thread_ts", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "thread_ts", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )


@mock_aws
def test_dynamodb_store_get_on_untracked_thread_returns_none():
    _create_table("test-thread-context")
    store = DynamoDbThreadContextStore("test-thread-context")
    assert store.get("thread-1") is None


@mock_aws
def test_dynamodb_store_set_then_get_returns_stored_text():
    _create_table("test-thread-context")
    store = DynamoDbThreadContextStore("test-thread-context")
    store.set("thread-1", "original report")
    assert store.get("thread-1") == "original report"


@mock_aws
def test_dynamodb_store_clear_removes_thread():
    _create_table("test-thread-context")
    store = DynamoDbThreadContextStore("test-thread-context")
    store.set("thread-1", "original report")
    store.clear("thread-1")
    assert store.get("thread-1") is None
