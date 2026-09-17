import json

import boto3
from moto import mock_aws

from triage_agent.slack.on_call_directory import DynamoDbOnCallDirectory, JsonFileOnCallDirectory


def test_json_file_directory_returns_user_mention(tmp_path):
    path = tmp_path / "on_call.json"
    path.write_text(json.dumps({"database": "U123"}), encoding="utf-8")
    directory = JsonFileOnCallDirectory(str(path))
    assert directory.mention_for("database") == "<@U123>"


def test_json_file_directory_returns_usergroup_mention_for_s_prefixed_id(tmp_path):
    path = tmp_path / "on_call.json"
    path.write_text(json.dumps({"security": "S456"}), encoding="utf-8")
    directory = JsonFileOnCallDirectory(str(path))
    assert directory.mention_for("security") == "<!subteam^S456>"


def test_json_file_directory_returns_none_for_unlisted_category(tmp_path):
    path = tmp_path / "on_call.json"
    path.write_text(json.dumps({"database": "U123"}), encoding="utf-8")
    directory = JsonFileOnCallDirectory(str(path))
    assert directory.mention_for("networking") is None


def _create_table(name: str) -> None:
    boto3.client("dynamodb").create_table(
        TableName=name,
        KeySchema=[{"AttributeName": "category", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "category", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )


@mock_aws
def test_dynamodb_directory_returns_user_mention():
    _create_table("test-on-call")
    boto3.resource("dynamodb").Table("test-on-call").put_item(Item={"category": "database", "slack_id": "U123"})
    directory = DynamoDbOnCallDirectory("test-on-call")
    assert directory.mention_for("database") == "<@U123>"


@mock_aws
def test_dynamodb_directory_returns_none_for_unlisted_category():
    _create_table("test-on-call")
    directory = DynamoDbOnCallDirectory("test-on-call")
    assert directory.mention_for("networking") is None
