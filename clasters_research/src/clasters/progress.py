"""Small dependency-free terminal progress display for portable CPCV runs."""
from __future__ import annotations

import os
import shutil
import sys
import time


def _duration(seconds: float | None) -> str:
    if seconds is None or seconds < 0 or not (seconds < float("inf")):
        return "--:--"
    value = int(round(seconds))
    hours, rest = divmod(value, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


class ProgressDisplay:
    """Render one live bar on a TTY and sparse percentage lines elsewhere.

    The runner's detailed fit/complete messages still go to ``run.log``.  Keeping
    them out of the live terminal makes the progress bar useful over SSH/tmux.
    """

    def __init__(self, stream=None, *, clock=time.monotonic):
        self.stream = stream or sys.stderr
        self.clock = clock
        self.is_tty = bool(getattr(self.stream, "isatty", lambda: False)()) \
            and os.environ.get("TERM", "") != "dumb"
        self.stage = ""
        self.current = 0
        self.total = 0
        self.detail = ""
        self.started = self.clock()
        self.started_at = 0
        self.last_plain_percent = -5
        self.line_open = False

    def _line(self) -> str:
        total = max(self.total, 1)
        fraction = min(max(self.current / total, 0.0), 1.0)
        elapsed = max(self.clock() - self.started, 0.0)
        delta = max(self.current - self.started_at, 0)
        rate = delta / elapsed if elapsed > 0 else 0.0
        eta = (self.total - self.current) / rate if rate > 0 else None
        if self.is_tty:
            columns = shutil.get_terminal_size((100, 20)).columns
            bar_width = max(12, min(34, columns - 67))
        else:
            columns = 0
            bar_width = 24
        filled = min(bar_width, int(fraction * bar_width))
        bar = "#" * filled + "-" * (bar_width - filled)
        detail = f" | {self.detail}" if self.detail else ""
        line = (f"{self.stage:<9} [{bar}] {self.current:>{len(str(self.total))}}/"
                f"{self.total} {fraction:6.1%} {rate:5.2f}/s ETA {_duration(eta)}{detail}")
        if self.is_tty and len(line) >= columns:
            line = line[:max(columns - 2, 1)] + "…"
        return line

    def update(self, stage: str, current: int, total: int, detail: str = "") -> None:
        if total <= 0 or current < 0 or current > total:
            raise ValueError("progress requires 0 <= current <= total and total > 0")
        if stage != self.stage:
            if self.line_open:
                self.stream.write("\n")
            self.stage = stage
            self.started = self.clock()
            self.started_at = current
            self.last_plain_percent = -5
            self.line_open = False
        self.current, self.total, self.detail = current, total, detail
        if self.is_tty:
            self.stream.write("\r\033[2K" + self._line())
            self.stream.flush()
            self.line_open = current < total
            if current == total:
                self.stream.write("\n")
                self.stream.flush()
        else:
            percent = int(current * 100 / total)
            if current in (0, total) or percent >= self.last_plain_percent + 5:
                self.stream.write(self._line() + "\n")
                self.stream.flush()
                self.last_plain_percent = percent

    def message(self, message: str) -> None:
        """Use fit messages as bar detail; print only actionable other messages."""
        if message.startswith("fit "):
            self.detail = message[4:].split(";", 1)[0]
            if self.is_tty and self.stage:
                self.stream.write("\r\033[2K" + self._line())
                self.stream.flush()
                self.line_open = True
            return
        if (message.startswith("complete ") or message.startswith("paths complete:")
                or message.startswith("historical wides ")
                or message.endswith("all atoms reused")):
            return
        if self.line_open:
            self.stream.write("\r\033[2K")
        self.stream.write(message + "\n")
        self.stream.flush()
        if self.line_open:
            self.stream.write(self._line())
            self.stream.flush()
