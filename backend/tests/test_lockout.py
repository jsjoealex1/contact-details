"""Unit tests for in-memory lockout."""
import pytest
from app.core.lockout import (
    record_failure,
    is_locked,
    reset_on_success,
    LOCKOUT_THRESHOLD,
)


@pytest.fixture(autouse=True)
def reset_lockout_state():
    import app.core.lockout as m
    m._lockout_store.clear()
    yield
    m._lockout_store.clear()


def test_not_locked_initially():
    locked, retry = is_locked("a@b.co", "+447700900000")
    assert locked is False
    assert retry == 0


def test_record_failure_increments():
    c1 = record_failure("a@b.co", "+447700900000")
    assert c1 == 1
    c2 = record_failure("a@b.co", "+447700900000")
    assert c2 == 2


def test_lockout_after_threshold():
    for _ in range(LOCKOUT_THRESHOLD):
        record_failure("x@y.co", "+441234567890")
    locked, retry = is_locked("x@y.co", "+441234567890")
    assert locked is True
    assert retry > 0


def test_reset_on_success_clears():
    record_failure("a@b.co", "+447700900000")
    record_failure("a@b.co", "+447700900000")
    reset_on_success("a@b.co", "+447700900000")
    locked, _ = is_locked("a@b.co", "+447700900000")
    assert locked is False
