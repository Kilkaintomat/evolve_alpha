"""Public write API for agents and calculation plugins."""
from __future__ import annotations

from .store import Store, now


class Cancelled(Exception):
    """Raised at a cooperative checkpoint when cancellation is requested."""


class RunWriter:
    def __init__(self, root, run_id):
        self.store = Store(root)
        self.run_id = run_id
        self.store.get_run(run_id)

    @classmethod
    def create(cls, root, name, config=None, *, run_id=None):
        store = Store(root)
        run = store.create_run(name, config, run_id=run_id)
        return cls(root, run["id"])

    def __enter__(self):
        return self

    def __exit__(self, kind, value, tb):
        if kind is None:
            cancelled = self.store.get_run(self.run_id)["cancel_requested"]
            self.store.update_run(self.run_id, status="cancelled" if cancelled else "completed", finished_at=now())
        else:
            status = "cancelled" if issubclass(kind, (Cancelled, KeyboardInterrupt)) else "failed"
            self.store.update_run(self.run_id, status=status, error=str(value), finished_at=now())
        return False

    def check_cancelled(self):
        if self.store.get_run(self.run_id)["cancel_requested"]:
            raise Cancelled("Cancellation requested")

    def entity(self, entity_id, label=None, kind="alpha", metadata=None):
        self.check_cancelled()
        return self.store.add_entity(self.run_id, entity_id, label, kind, metadata)

    def append(self, entity_id, rows):
        self.check_cancelled()
        self.store.append(self.run_id, entity_id, rows)

    def progress(self, current, total=None, message=""):
        self.check_cancelled()
        if isinstance(current, bool) or not isinstance(current, int) or current < 0:
            raise ValueError("Progress current must be a nonnegative integer")
        if total is not None and (isinstance(total, bool) or not isinstance(total, int) or total < current):
            raise ValueError("Progress total must be an integer >= current")
        self.store.update_run(self.run_id, progress={"current": current, "total": total, "message": str(message)}, heartbeat_at=now())

    def log(self, message):
        self.store.log(self.run_id, message)
