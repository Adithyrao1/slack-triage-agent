import boto3
from moto import mock_aws

from triage_agent.slack.idempotency import DynamoDbIdempotencyStore, InMemoryIdempotencyStore


def test_marks_and_detects_duplicate():
    store = InMemoryIdempotencyStore()
    assert not store.already_processed("evt-1")
    store.mark_processed("evt-1")
    assert store.already_processed("evt-1")


def test_distinct_events_are_independent():
    store = InMemoryIdempotencyStore()
    store.mark_processed("evt-1")
    assert not store.already_processed("evt-2")


def _create_table(name: str) -> None:
    boto3.client("dynamodb").create_table(
        TableName=name,
        KeySchema=[{"AttributeName": "event_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "event_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )


@mock_aws
def test_dynamodb_store_marks_and_detects_duplicate():
    _create_table("test-idempotency")
    store = DynamoDbIdempotencyStore("test-idempotency")
    assert not store.already_processed("evt-1")
    store.mark_processed("evt-1")
    assert store.already_processed("evt-1")


@mock_aws
def test_dynamodb_store_distinct_events_are_independent():
    _create_table("test-idempotency")
    store = DynamoDbIdempotencyStore("test-idempotency")
    store.mark_processed("evt-1")
    assert not store.already_processed("evt-2")
