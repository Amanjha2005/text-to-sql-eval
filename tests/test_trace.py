"""The web app's traced prediction must give the same result as the
benchmark function (src.combined.predict_fewshot_retry)."""
import pytest

from src import combined


def install_stubs(monkeypatch, replies, failing):
    calls = {"generate": 0, "run": []}

    def fake_generate(prompt):
        reply = replies[calls["generate"]]
        calls["generate"] += 1
        return reply

    def fake_run(db, sql):
        calls["run"].append(sql)
        if sql in failing:
            raise RuntimeError(failing[sql])
        return [(1,)]

    monkeypatch.setattr(combined, "generate", fake_generate)
    monkeypatch.setattr(combined, "run_sql", fake_run)
    monkeypatch.setattr(combined, "get_schema", lambda db: "SCHEMA")
    monkeypatch.setattr(combined, "find_similar", lambda q: [(None, "ex q", "ex sql")])
    return calls


# clean_sql() adds a trailing ";", so the failing queries are written with one.
# Each scenario: (model replies, queries that fail, expected retries, expected final SQL)
SCENARIOS = {
    "works_first_time": (["SELECT 1"], {}, 0, "SELECT 1;"),
    "fixed_on_second_try": (["SELECT a", "SELECT 1"],
                            {"SELECT a;": "no such column: a"}, 1, "SELECT 1;"),
    "fixed_on_third_try": (["SELECT a", "SELECT b", "SELECT 1"],
                           {"SELECT a;": "no such column: a",
                            "SELECT b;": "no such column: b"}, 2, "SELECT 1;"),
    "never_fixed": (["SELECT a", "SELECT b", "SELECT c"],
                    {"SELECT a;": "e1", "SELECT b;": "e2", "SELECT c;": "e3"},
                    2, "SELECT c;"),
}


@pytest.mark.parametrize("name", SCENARIOS)
def test_trace_matches_benchmark_function(monkeypatch, name):
    replies, failing, expected_retries, expected_sql = SCENARIOS[name]
    install_stubs(monkeypatch, list(replies), failing)
    original_sql, original_retries = combined.predict_fewshot_retry("q", "db")
    install_stubs(monkeypatch, list(replies), failing)
    trace = combined.predict_fewshot_retry_trace("q", "db")
    assert (trace["sql"], trace["retries"]) == (original_sql, original_retries)
    # guard against a vacuous pass: the scenario must really exercise the retries
    assert original_retries == expected_retries
    assert original_sql == expected_sql


def test_trace_records_each_attempt_and_its_error(monkeypatch):
    install_stubs(monkeypatch, ["SELECT a", "SELECT 1"], {"SELECT a;": "no such column: a"})
    trace = combined.predict_fewshot_retry_trace("q", "db")
    assert trace["retries"] == 1
    assert trace["attempts"] == [
        {"sql": "SELECT a;", "error": "no such column: a"},
        {"sql": "SELECT 1;", "error": None},
    ]


def test_trace_gives_up_after_max_retries(monkeypatch):
    calls = install_stubs(monkeypatch, ["SELECT a", "SELECT b", "SELECT c"],
                          {"SELECT a;": "e1", "SELECT b;": "e2", "SELECT c;": "e3"})
    trace = combined.predict_fewshot_retry_trace("q", "db")
    assert trace["retries"] == 2
    assert calls["generate"] == 3  # first try + 2 retries, never more
    assert [a["error"] for a in trace["attempts"]] == ["e1", "e2", "e3"]
