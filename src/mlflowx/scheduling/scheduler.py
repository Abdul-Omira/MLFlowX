from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass
class Scheduler:
    """Very simple in-process scheduler for periodic jobs.

    Not production-grade; designed for unit tests and simple demos.
    """

    interval_sec: float
    fn: Callable[[], None]
    _timer: Optional[threading.Timer] = None
    _running: bool = False

    def _tick(self):
        if not self._running:
            return
        try:
            try:
                self.fn()
            except Exception:
                # Swallow exceptions to avoid noisy thread errors in tests
                pass
        finally:
            self._timer = threading.Timer(self.interval_sec, self._tick)
            self._timer.daemon = True
            self._timer.start()

    def start(self):
        if self._running:
            return
        self._running = True
        self._timer = threading.Timer(0, self._tick)
        self._timer.daemon = True
        self._timer.start()

    def stop(self):
        self._running = False
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
