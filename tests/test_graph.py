import json
from pathlib import Path

from listing_check.checks import Finding, check_facts, check_money
from listing_check.cli import evaluate
from listing_check.graph import DEFAULT_WORKERS, check

DATA = Path(__file__).parent.parent / "data"
CLEAN = json.loads((DATA / "examples.json").read_text())[0]["advert"]


def test_clean_advert():
    assert check(CLEAN)["verdict"] == "no issues found"


def test_all_three_workers_report():
    report = check((DATA / "advert.txt").read_text())
    assert {f.worker for f in report["findings"]} == {"facts", "money", "wording"}


def test_planner_skips_money_when_there_is_no_price():
    def never(_):
        raise AssertionError("should not run")

    assert check("Flat to let", {"facts": check_facts, "money": never})["not_checked"] == []


def test_failed_worker_is_never_a_pass():
    def broken(_):
        raise TimeoutError

    report = check(CLEAN, {**DEFAULT_WORKERS, "wording": broken})
    assert report["verdict"] == "incomplete"
    assert report["not_checked"] == ["wording (TimeoutError)"]


def test_worker_is_tried_again():
    calls = []

    def flaky(_):
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError
        return []

    assert check(CLEAN, {"wording": flaky})["verdict"] == "no issues found"
    assert len(calls) == 2


def test_judge_drops_invented_quotes():
    report = check(CLEAN, {"wording": lambda _: [Finding("wording", "claim", "x", "sea views")]})
    assert report["findings"] == [] and len(report["rejected"]) == 1


def test_deposit_at_the_cap_is_allowed():
    assert check_money("£1,500 pcm. Deposit £1,730.") == []


def test_evaluation_shows_what_simple_rules_miss():
    result = evaluate(DATA / "examples.json", DEFAULT_WORKERS)
    assert result["missed"] == 2 and result["wrongly_reported"] == 1
