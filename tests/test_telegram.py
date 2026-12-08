from unittest.mock import MagicMock, patch

from core.log_redaction import redact
from core.telegram_client import send_message


def test_send_message_ok(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "7123456789:AAFakeToken_abcdefghijklmnop")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "12345")
    with patch("core.telegram_client.requests.post") as post:
        post.return_value = MagicMock(status_code=200)
        assert send_message("hello")
        post.assert_called_once()


def test_send_retries_on_failure(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "7123456789:AAFakeToken_abcdefghijklmnop")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "12345")
    with patch("core.telegram_client.requests.post") as post:
        bad = MagicMock(status_code=500, text="server error")
        ok = MagicMock(status_code=200, text='{"ok":true}')
        post.side_effect = [bad, ok]
        with patch("core.telegram_client.time.sleep"):
            assert send_message("retry")
        assert post.call_count == 2


def test_token_redacted_on_error_log():
    token = "7123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"
    msg = redact(f"error {token}")
    assert token not in msg