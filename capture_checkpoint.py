"""Restartable SC2 capture. Trust the local index, never loose USB frames."""
from __future__ import annotations

from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from secrets import token_hex
import stat
import tempfile


class MatchUnavailable(Exception):
    pass


class InvalidProgress(MatchUnavailable):
    """Only a confirmed invalid record permits dropping the local progress index."""


def local(path):
    if path.is_symlink() or path.resolve() != path or getattr(path, "is_junction", lambda: False)():
        raise MatchUnavailable("The match folder must be local to D:.")
    return path


def atomic_json(path, data):
    """Replace the small local index only after all referenced bytes are flushed."""
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf8", delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(data, stream, allow_nan=False, separators=(",", ":"))
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def _require(ok):
    if not ok:
        raise InvalidProgress("The saved progress changed. Reopen Full match to start a fresh recording.")


def _stream(files, path, size, *, resume):
    # Never follow a reparse point, overwrite a hard link, or append to a
    # different file from the one opened. Only recorded bytes are reusable.
    local(path)
    if resume:
        before = path.stat()
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size >= size)
    stream = files.enter_context(path.open("r+b" if resume else "x+b", buffering=4 << 20))
    if resume:
        after = os.fstat(stream.fileno())
        _require(after.st_nlink == 1 and os.path.samestat(before, after))
    return stream


def _index_end(index):
    end = 0
    for offset, size, digest in index:
        _require(type(offset) is int and offset == end and type(size) is int and 0 < size <= 2**21
                 and re.fullmatch(r"[a-f0-9]{64}", digest))
        end += size
    return end


class Partial:
    # No file names, Python objects or instructions are accepted from the video drive.
    fields = ("identity", "player", "observer", "frames", "player_index", "endings",
              "cursor", "tracking", "cues")
    interval = 96

    def __init__(self, data_root, root, spec, pid, check_drive):
        self.path = data_root / ("match-" + spec["key"] + ".progress.json")
        self.binding = [2, spec, str(pid)]
        self.check_drive = check_drive
        self.root = root
        self.token = token_hex(16)
        self.saved = False

    def load(self):
        job = {"files": ExitStack(), "store": self}
        if self.path.exists():
            try:
                with local(self.path).open("rb") as stream:
                    raw = stream.read(32 * 1024**2 + 1)
                _require(len(raw) <= 32 * 1024**2)
                doc = json.loads(raw)
                _require(doc["binding"] == self.binding and re.fullmatch("[a-f0-9]{32}", doc["token"]))
                self.token = doc["token"]
                state = doc["state"]
                job.update({name: state[name] for name in self.fields if name in state})
                job["identity"] = tuple(job["identity"])
                if "tracking" in state:
                    units, focus = state["tracking"]
                    job["tracking"] = ({int(tag): tuple(unit) for tag, unit in units.items()}, focus)
                player, observer = job.get("player", 0), job.get("observer", 0)
                _require(type(player) is int and type(observer) is int and 0 <= observer <= player <= 28802
                         and len(job["player_index"]) == player and len(job["frames"]) == observer
                         and len(job["endings"]) <= 1 and (not observer or job["endings"]))
                _require(job.get("cursor", 0) == _index_end(job["player_index"][:observer]))
                self.saved = True
            except (TypeError, KeyError, ValueError, RecursionError, AttributeError, MatchUnavailable) as exc:
                self.forget()
                raise MatchUnavailable("Cannot verify the saved progress. Select Full match again to restart.") from exc
        self.directory = local(self.root / ("capture-" + self.token))
        job["out"] = local(self.directory / "frames")
        if not self.saved:
            self.directory.mkdir()
            job["out"].mkdir()
        return job

    def streams(self, job):
        """Reopen only after player, replay, settings, volume and play state checks."""
        self.check_drive()
        local(self.directory)
        local(job["out"])
        index = job.setdefault("player_index", [])
        pending = _index_end(index)
        total = _index_end(job["frames"])
        try:
            work = _stream(job["files"], self.directory / "player.dat", pending, resume=self.saved)
            movie = _stream(job["files"], job["out"] / "views.mjpg", total, resume=self.saved)
        except FileNotFoundError as exc:
            self.check_drive()
            raise InvalidProgress("Missing progress files. Reopen Full match to restart.") from exc
        for _, size, digest in job["frames"]:
            _require(sha256(movie.read(size)).hexdigest() == digest)
        # The player stream is verified sample by sample before decoding.
        # Excess bytes from an interrupted write were never committed.
        work.seek(pending)
        work.truncate()
        movie.seek(total)
        movie.truncate()
        return work, movie

    def save(self, job):
        if "work" not in job or job["work"].closed:
            return
        self.check_drive()
        for name in ("work", "movie"):
            stream = job[name]
            stream.flush()
            os.fsync(stream.fileno())
        state = {name: job[name] for name in self.fields if name in job}
        atomic_json(self.path, {"binding": self.binding, "token": self.token, "state": state})
        self.saved = True

    def forget(self):
        self.path.unlink(missing_ok=True)
        self.saved = False

    def clean(self):
        """Only remove known scratch files. Never recursively remove a removable folder."""
        try:
            self.check_drive()
            folder = local(self.directory)
            out = local(folder / "frames")
            for path in (folder / "player.dat", out / "views.mjpg", out / "match.json"):
                local(path).unlink(missing_ok=True)
            if out.exists():
                out.rmdir()
            folder.rmdir()
        except (OSError, MatchUnavailable):
            pass  # D: may have been disconnected. Don't touch its replacement.
