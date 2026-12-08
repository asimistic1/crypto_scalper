import logging

from core.log_redaction import RedactFilter, redact


def test_token_redacted_in_string():
    token = "7123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"
    assert token not in redact(f"failed with {token}")
    assert "[REDACTED_TOKEN]" in redact(f"failed with {token}")


def test_token_never_in_log_output(caplog):
    caplog.set_level(logging.INFO)
    log = logging.getLogger("test.redact")
    log.addFilter(RedactFilter())
    token = "7999888777:AAFakeTokenForTest_abcdefghijklmnopqrst"
    log.info("telegram error %s", token)
    assert token not in caplog.text
    assert "[REDACTED_TOKEN]" in caplog.text