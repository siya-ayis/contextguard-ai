"""
test_context.py — Unit tests for SharedContext and InvalidatedReadError.
Plain assert-based; exits 0 on success, non-zero on any failure.
"""
from context import SharedContext, InvalidatedReadError, Status


def test_write_then_read():
    ctx = SharedContext()
    ctx.write("k", "hello", "agent_a")
    assert ctx.read("k", "agent_b") == "hello"
    actions = [e.action for e in ctx.audit.events]
    assert actions == ["write", "read"], f"Expected write+read in audit, got: {actions}"


def test_blocked_read_raises():
    ctx = SharedContext()
    ctx.write("k", "poisoned", "agent_a")
    ctx.invalidate("k", "test reason")
    raised = False
    try:
        ctx.read("k", "agent_b")
    except InvalidatedReadError:
        raised = True
    assert raised, "Expected InvalidatedReadError but nothing was raised"


def test_invalidate_sets_status_and_reason():
    ctx = SharedContext()
    ctx.write("k", "value", "agent_a")
    ctx.invalidate("k", "violated rule X")
    entry = ctx.get_entry("k")
    assert entry.status is Status.INVALIDATED
    assert entry.reason == "violated rule X"


def test_audit_events_order():
    ctx = SharedContext()
    ctx.write("k", "v", "agent_a")
    ctx.invalidate("k", "reason")
    try:
        ctx.read("k", "agent_b")
    except InvalidatedReadError:
        pass
    actions = [e.action for e in ctx.audit.events]
    assert actions == ["write", "invalidate", "blocked_read"], f"Got: {actions}"
    blocked = ctx.audit.events[2]
    assert blocked.extra.get("consumer") == "agent_b", (
        f"blocked_read event must record consumer, got extra={blocked.extra}"
    )


def test_provenance_stored():
    ctx = SharedContext()
    ctx.write("src", "source data", "agent_a")
    ctx.write("derived", "derived data", "agent_b", provenance=["src"])
    entry = ctx.get_entry("derived")
    assert entry.provenance == ["src"], f"Got: {entry.provenance}"


def test_version_increments_on_rewrite():
    ctx = SharedContext()
    ctx.write("k", "v1", "agent_a")
    ctx.invalidate("k", "bad")
    ctx.write("k", "v2", "agent_a")
    entry = ctx.get_entry("k")
    assert entry.version == 2, f"Expected version 2, got {entry.version}"
    assert entry.status is Status.VALID


if __name__ == "__main__":
    print("=== test_context.py ===")
    test_write_then_read()
    print("  PASS  test_write_then_read")
    test_blocked_read_raises()
    print("  PASS  test_blocked_read_raises")
    test_invalidate_sets_status_and_reason()
    print("  PASS  test_invalidate_sets_status_and_reason")
    test_audit_events_order()
    print("  PASS  test_audit_events_order")
    test_provenance_stored()
    print("  PASS  test_provenance_stored")
    test_version_increments_on_rewrite()
    print("  PASS  test_version_increments_on_rewrite")
    print("ALL PASSED")
