import pytest

from core import alerts as A


@pytest.fixture()
def alerts_db(tmp_path):
    A.set_alerts_path(tmp_path / "alerts.db")
    return tmp_path


def test_atomic_trigger_single_winner(alerts_db):
    aid = A.create_alert("BTCUSDT", "cross_above", 100.0)
    assert A.atomic_trigger(aid, 101.0, "msg1")
    assert not A.atomic_trigger(aid, 102.0, "msg2")
    assert A.active_count() == 0


def test_alert_evaluate(alerts_db):
    aid = A.create_alert("BTCUSDT", "cross_above", 100.0)
    assert aid > 0
    assert not A.evaluate_alerts("BTCUSDT", 99.0)
    fired = A.evaluate_alerts("BTCUSDT", 101.0)
    assert fired
    assert A.active_count() == 0


def test_mark_triggered_idempotent(alerts_db):
    aid = A.create_alert("BTCUSDT", "cross_above", 50.0)
    A.mark_triggered(aid, 51.0)
    assert A.active_count() == 0
    A.mark_triggered(aid, 52.0)


def test_alerts_for_chart(alerts_db):
    A.create_alert("BTCUSDT", "cross_below", 90.0)
    payload = A.alerts_for_chart("BTCUSDT")
    assert payload and payload[0]["type"] == "cross_below"


def test_alert_limit(alerts_db):
    for i in range(A.MAX_ALERTS):
        A.create_alert("ETHUSDT", "cross_below", float(i + 1))
    with pytest.raises(ValueError):
        A.create_alert("ETHUSDT", "cross_below", 999.0)