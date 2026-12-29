import json
import re

_cache = {}


def _words(text):
    return set(re.findall(r"[a-z]+", text.lower()))


def load_examples(dev_path, per_db=4):
    """Example questions per database, taken from the Spider dev file.
    Near-duplicate paraphrases are skipped. Returns {} if the file is missing."""
    key = str(dev_path)
    if key in _cache:
        return _cache[key]
    try:
        with open(dev_path, encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = []
    result = {}
    for ex in data:
        questions = result.setdefault(ex["db_id"], [])
        if len(questions) >= per_db:
            continue
        words = _words(ex["question"])
        similar = any(
            len(words & _words(q)) / (len(words | _words(q)) or 1) > 0.6
            for q in questions
        )
        if not similar:
            questions.append(ex["question"].strip())
    _cache[key] = result
    return result
