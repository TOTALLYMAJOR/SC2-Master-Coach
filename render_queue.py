"""One local SC2 engine, a bounded queue, and only explicit replay/player identities."""
from __future__ import annotations

from collections import OrderedDict
import json
from pathlib import Path
import re
from secrets import token_hex
from threading import Event, Lock, Thread

import play_guard
from capture_checkpoint import atomic_json

LIMIT = 24
_FIELDS = {
    "case_id": "[a-f0-9]{12,64}", "key": "[a-f0-9]{32}", "kind": "lesson|match",
    "player_pid": "[1-9][0-9]{0,2}", "id": "[a-f0-9]{32}",
}


class QueueError(RuntimeError):
    pass


def _checked(item):
    if not (isinstance(item, dict) and set(item) == set(_FIELDS)
            and all(isinstance(item[k], str) and re.fullmatch(pattern, item[k])
                    for k, pattern in _FIELDS.items())):
        raise QueueError("Invalid local recording request.")
    return item


class RenderQueue:
    """The on-disk list is only intent. Each attempt revalidates the actual case."""
    def __init__(self, root: Path, run, wait=play_guard.wait_for_clear):
        self.path = root / "video-requests.json"
        self.run = run
        self.wait = wait
        self.lock = Lock()
        self.thread = None
        self.jobs = OrderedDict()
        self.status = OrderedDict()
        self.stops = {}
        self.restored = set()
        if self.path.exists():
            try:
                with self.path.open("rb") as stream:
                    raw = stream.read(16385)
                if len(raw) > 16384:
                    raise ValueError
                doc = json.loads(raw)
                rows = doc["pending"]
                if doc["version"] != 1 or not isinstance(rows, list) or len(rows) > LIMIT:
                    raise ValueError
                for item in rows:
                    item = _checked(item)
                    if item["id"] in self.jobs or self._existing(item):
                        raise ValueError
                    self._add(item)
                    self.restored.add(item["id"])
            except (KeyError, ValueError, TypeError, QueueError, RecursionError) as exc:
                raise QueueError("The saved video queue is unreadable. No recording was started.") from exc

    def _save(self):
        atomic_json(self.path, {"version": 1, "pending": list(self.jobs.values())})

    def _add(self, item):
        key = item["id"]
        self.jobs[key] = item
        self.stops[key] = Event()
        self.status[key] = dict(item, phase="queued")

    def _existing(self, item):
        return next((key for key, row in self.jobs.items()
                     if all(row[k] == item[k] for k in _FIELDS if k != "id")), None)

    def _start(self):
        if self.jobs and self.thread is None:
            self.thread = Thread(target=self._work, daemon=True, name="SC2 video requests")
            self.thread.start()

    def resume(self):
        with self.lock:
            self._start()

    def submit(self, kind, case_id, pid, key):
        item = _checked(dict(kind=kind, case_id=case_id, player_pid=pid, key=key, id=token_hex(16)))
        with self.lock:
            job = self._existing(item)
            if not job:
                if len(self.jobs) >= LIMIT:
                    raise QueueError("The local video queue is full. Wait for a lesson or stop a request.")
                job = item["id"]
                self._add(item)
                try:
                    self._save()
                except OSError:
                    self.jobs.pop(job)
                    self.stops.pop(job)
                    self.status.pop(job)
                    raise
            self._start()
            return self.status[job].copy()

    def snapshot(self, job=None):
        with self.lock:
            if job:
                return self.status.get(job, {}).copy()
            return [status.copy() for status in self.status.values()]

    def cancel(self, job):
        with self.lock:
            if job not in self.jobs or self.status[job]["phase"] == "saving":
                return False
            item = self.jobs.pop(job)
            try:
                self._save()
            except OSError:
                self.jobs[job] = item
                raise
            self.stops.pop(job).set()
            self.restored.discard(job)
            self.status[job] = dict(item, phase="cancelled", reason="Preparation stopped.")
            return True

    def _work(self):
        while True:
            with self.lock:
                if not self.jobs:
                    self.thread = None
                    return
                job, item = next(iter(self.jobs.items()))
                cancel = self.stops[job]
                restored = job in self.restored
            result = self._attempt(item, cancel, restored)
            with self.lock:
                if job in self.jobs:
                    self.jobs.pop(job)
                    self.stops.pop(job)
                    self.restored.discard(job)
                    self.status[job] = dict(item, **result)
                    try:
                        self._save()
                    except OSError:
                        try:
                            self._save()  # one transient file lock before stopping the worker
                        except OSError:
                            for pending in [job, *self.jobs]:
                                self.status[pending].update(phase="failed", reason="Could not save the queue. Check local storage and reopen Coach.")
                            self.jobs.clear()
                            self.stops.clear()
                            self.restored.clear()
                            self.thread = None
                            return
                while len(self.status) > LIMIT * 3:
                    oldest = next(k for k in self.status if k not in self.jobs)
                    self.status.pop(oldest)

    def _attempt(self, item, cancel, restored):
        def report(phase, **values):
            with self.lock:
                if cancel.is_set():
                    raise play_guard.CapturePaused("Preparation stopped.")
                self.status[item["id"]] = dict(item, phase=phase, **values)

        def paused(reason):
            report("paused", reason=reason)

        try:
            waiting = restored
            last_stop, repeats = None, 0
            while not cancel.is_set():
                if waiting:
                    if not self.wait(cancel, paused) or cancel.is_set():
                        break
                report("starting")
                try:
                    with play_guard.recording(cancel, report):
                        self.run(item, report)
                    return {"phase": "ready"}
                except play_guard.CapturePaused as exc:
                    # Never spin up repeated windows if the renderer itself
                    # cannot stay on the second screen.
                    state = self.snapshot(item["id"])
                    stop = (str(exc), state.get("phase"), state.get("completed"))
                    repeats = repeats + 1 if stop == last_stop else 1
                    if repeats >= 4:
                        raise QueueError("Recording kept stopping. Check display 2 and retry.") from exc
                    last_stop, waiting = stop, True
                    paused(str(exc))
        except QueueError as exc:
            return {"phase": "failed", "reason": str(exc)}
        except Exception:
            return {"phase": "failed", "reason": "Local capture stopped. Check your replay and storage."}
        return {"phase": "cancelled", "reason": "Preparation stopped."}
