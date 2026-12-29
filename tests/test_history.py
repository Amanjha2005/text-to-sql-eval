from app import history


def test_newest_first_and_ids_increase():
    a = history.add("db", "q1", "SELECT 1", "generated", None, 1)
    b = history.add("db", "q2", "SELECT 2", "edited", None, 1)
    items = history.list_items()
    assert [i["question"] for i in items] == ["q2", "q1"]
    assert b["id"] > a["id"]


def test_keeps_only_the_latest_items():
    for n in range(history.MAX_ITEMS + 10):
        history.add("db", f"q{n}", "SELECT 1", "generated", None, 1)
    items = history.list_items()
    assert len(items) == history.MAX_ITEMS
    assert items[0]["question"] == f"q{history.MAX_ITEMS + 9}"


def test_clear():
    history.add("db", "q", "SELECT 1", "generated", None, 1)
    history.clear()
    assert history.list_items() == []
