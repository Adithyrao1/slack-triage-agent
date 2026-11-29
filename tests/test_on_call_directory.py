import json

from triage_agent.slack.on_call_directory import JsonFileOnCallDirectory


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

