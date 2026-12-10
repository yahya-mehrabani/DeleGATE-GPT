from datetime import datetime, timezone

from delegate.cli import _jsonable


def test_jsonable_recurses_into_tuple_of_event_dicts():
    value = {
        "events": ({"timestamp": datetime(2026, 12, 9, tzinfo=timezone.utc)},),
    }
    assert _jsonable(value) == {
        "events": [{"timestamp": "2026-12-09T00:00:00+00:00"}],
    }
