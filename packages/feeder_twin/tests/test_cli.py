import json

from feeder_twin.cli import main


def test_cli_demo_json(capsys):
    rc = main(["demo", "--season", "shoulder", "--hours", "4", "--seed", "2", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["season"] == "shoulder"
    assert len(payload["hours"]) == 4
    assert "min_v_pu" in payload


def test_cli_montecarlo_json(capsys):
    rc = main(["montecarlo", "--trials", "3", "--hours", "4", "--seed", "5", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["seed"] == 5
    assert payload["trials"] == 3
    assert "baseline" in payload and "twin" in payload
