import pytest

from app import examples, history


@pytest.fixture(autouse=True)
def clean_app_state():
    history.clear()
    examples._cache.clear()
    yield
    history.clear()
    examples._cache.clear()
