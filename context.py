"""
context.py — Typed, versioned shared context with a validity protocol.

This is the differentiator: every intermediate output has a status. Reading an
INVALIDATED entry is physically blocked. That is "propagation-by-invalidation".
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
import time
import uuid


class Status(str, Enum):
    VALID = "valid"
    INVALIDATED = "invalidated"


class InvalidatedReadError(Exception):
    """Raised when a downstream consumer tries to read an invalidated output."""


@dataclass
class Entry:
    key: str
    value: Any
    producer: str
    version: int = 1
    status: Status = Status.VALID
    reason: Optional[str] = None
    provenance: list[str] = field(default_factory=list)
    ts: float = field(default_factory=time.time)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])


@dataclass
class AuditEvent:
    action: str
    key: str
    version: int
    producer: str
    status: str
    reason: Optional[str]
    extra: dict


class AuditLog:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def record(self, action: str, entry: Entry, extra: Optional[dict] = None) -> None:
        self.events.append(AuditEvent(
            action=action, key=entry.key, version=entry.version,
            producer=entry.producer, status=entry.status.value,
            reason=entry.reason, extra=extra or {},
        ))

    def render(self) -> str:
        lines = []
        for e in self.events:
            line = f"[{e.action:>12}] {e.key} v{e.version} by {e.producer:<11} status={e.status}"
            if e.reason:
                line += f'  reason="{e.reason}"'
            if e.extra:
                line += f"  {e.extra}"
            lines.append(line)
        return "\n".join(lines)


class SharedContext:
    """Versioned key/value store where invalidated entries cannot be read."""

    def __init__(self, audit: Optional[AuditLog] = None) -> None:
        self._entries: dict[str, Entry] = {}
        self.audit = audit or AuditLog()

    def write(self, key: str, value: Any, producer: str,
              provenance: Optional[list[str]] = None) -> Entry:
        prev = self._entries.get(key)
        version = (prev.version + 1) if prev else 1
        entry = Entry(key=key, value=value, producer=producer,
                      version=version, provenance=provenance or [])
        self._entries[key] = entry
        self.audit.record("write", entry)
        return entry

    def read(self, key: str, consumer: str) -> Any:
        entry = self._entries.get(key)
        if entry is None:
            raise KeyError(f"No entry for '{key}'")
        if entry.status is Status.INVALIDATED:
            self.audit.record("blocked_read", entry, extra={"consumer": consumer})
            raise InvalidatedReadError(
                f"'{key}' (v{entry.version}) was invalidated: {entry.reason}. "
                f"Consumer '{consumer}' is blocked from reading it."
            )
        self.audit.record("read", entry, extra={"consumer": consumer})
        return entry.value

    def invalidate(self, key: str, reason: str) -> Entry:
        entry = self._entries.get(key)
        if entry is None:
            raise KeyError(f"No entry for '{key}'")
        entry.status = Status.INVALIDATED
        entry.reason = reason
        self.audit.record("invalidate", entry)
        return entry

    def get_entry(self, key: str) -> Optional[Entry]:
        return self._entries.get(key)
