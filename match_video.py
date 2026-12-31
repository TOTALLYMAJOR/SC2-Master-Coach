"""Local, explicitly requested two-view match cache. No caller-supplied paths."""
from hashlib import sha256
from contextlib import contextmanager, ExitStack
import atexit
import json
import os
from pathlib import Path
import shutil
import tempfile
from play_guard import CapturePaused, saving
from capture_checkpoint import InvalidProgress, MatchUnavailable, Partial, local as _local

FPS = 8
MAX_SECONDS = 3600
RESERVE = 2 * 1024**3
MAX_PAIR = 2 * 1024**2


def plan(analysis, pid, lesson):
    seconds = analysis["replay"].get("duration_seconds")
    if type(seconds) is not int or not 1 <= seconds <= MAX_SECONDS:
        return None
    rate = lesson["loops_per_second"]
    identity = ["paired-mjpeg-v1", analysis["source"]["digest_sha256"], str(pid), seconds, rate, FPS]
    return {"key": sha256(json.dumps(identity).encode()).hexdigest()[:32],
            "duration_seconds": seconds, "fps": FPS, "loops_per_second": rate}


def _drive():
    # Match the volume, not just the letter. A different USB stick must not
    # receive footage or be allowed to serve it as an existing match.
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        name = ctypes.create_unicode_buffer(128)
        if (kernel.GetDriveTypeW("D:\\") in (2, 3)
                and kernel.GetVolumeNameForVolumeMountPointW("D:\\", name, len(name))):
            return Path("D:/"), sha256(name.value.encode()).hexdigest()
    raise MatchUnavailable("Connect your D: drive to watch the full match.")


def folder(data_root, *, enroll=False):
    drive, identity = _drive()
    pin = data_root / "match-volume.txt"
    if not pin.exists() and enroll:
        with pin.open("x", encoding="ascii") as stream:
            stream.write(identity)
    if not pin.is_file() or pin.read_text(encoding="ascii") != identity:
        raise MatchUnavailable("Reconnect the original D: drive for full-match video.")
    root = _local(drive / "SC2 Master Coach")
    return _local(root / "Matches")


def check_space(root, frames=0):
    # One lossless 640x360 staging image per sample, replaced by JPEG pairs.
    if shutil.disk_usage(root).free < RESERVE + frames * 1024**2:
        raise MatchUnavailable("Free space on D: is too low. The short lesson is still available.")


def _read(path, limit):
    with _local(path).open("rb") as stream:
        content = stream.read(limit + 1)
    if not content or len(content) > limit:
        raise MatchUnavailable("The video cache is incomplete. Reconnect D: and try again.")
    return content


def frame(target, index, frames):
    if not 0 <= index < len(frames):
        raise MatchUnavailable("Frame outside this match.")
    offset, size, digest = frames[index]
    with _local(target / "views.mjpg").open("rb") as stream:
        stream.seek(offset)
        content = stream.read(size)
    if len(content) != size or sha256(content).hexdigest() != digest:
        raise MatchUnavailable("The saved frame changed.")
    return content


def _file_stamp(file):
    info = _local(file).stat()
    return [info.st_size, info.st_mtime_ns, info.st_ino]


def _check_movie(path, frames, result, stamp=None):
    end = 0
    for offset, size, _digest in frames:
        if offset != end or not 0 < size <= MAX_PAIR:
            raise MatchUnavailable("Incomplete frame index.")
        end += size
    if len(frames) != len(result["loops"]) or _local(path / "views.mjpg").stat().st_size != end:
        raise MatchUnavailable("The saved match on D: is incomplete.")
    movie = path / "views.mjpg"
    current = _file_stamp(movie)
    if current == stamp:
        frame(path, 0, frames)
        frame(path, len(frames) - 1, frames)
    else:
        # Check every pair once before publication, and again after any change
        # on disk. Serving a requested frame always rechecks its own digest.
        with movie.open("rb", buffering=4 << 20) as stream:
            for _, size, digest in frames:
                if sha256(stream.read(size)).hexdigest() != digest:
                    raise MatchUnavailable("A saved frame changed. Check the recording on D:.")
        if current != _file_stamp(movie):
            raise MatchUnavailable("The match changed during verification.")
    return current


def validate(result, spec, pid):
    loops = result.get("loops")
    last = result.get("game_duration_loops")
    end = result.get("result_loop", last)
    rate = spec["loops_per_second"]
    if not (result.get("actual_game_render") is True and not result.get("observer_only")
            and result.get("end_trimmed") is False and result.get("player_id") == int(pid)
            and result.get("fps") == FPS and result.get("loops_per_second") == rate
            and result.get("width") == 1280 and result.get("height") == 360
            and type(last) is int and abs(last / rate - spec["duration_seconds"]) <= 1
            and isinstance(loops, list) and 2 <= len(loops) <= MAX_SECONDS * FPS + 2
            and loops[0] == result.get("first_camera_loop", -1) + 1
            and loops[0] == result.get("head_trim_loops") and 0 < loops[0] < last
            and type(end) is int and end <= last and 0 <= end - loops[-1] <= 3
            and (loops[-1] == last or "result_loop" in result)
            and all(type(n) is int for n in loops)
            and all(0 < b - a <= 3 for a, b in zip(loops, loops[1:]))):
        raise MatchUnavailable("SC2 did not cover the recorded match in both views.")


# The process-level slot is only a fast status hint. The local progress index
# binds persistent streams to this player, plan and pinned volume.
_paused = {}


def can_resume(key):
    return any(paused_key == key for _, paused_key in _paused)


def _clear_paused():
    while _paused:
        _paused.popitem()[1]["files"].close()


atexit.register(_clear_paused)


@contextmanager
def _staging(root, key, store=None):
    identity = (root, key)
    job = _paused.pop(identity, None)
    if job and job.get("store") and job["store"].saved:
        job["files"].close()
        job = None  # Re-read the trusted progress record even in this process.
    if not job:
        if store:
            job = store.load()
        else:
            job = {"files": ExitStack()}
            directory = job["files"].enter_context(tempfile.TemporaryDirectory(
                dir=root, prefix="capture-", ignore_cleanup_errors=True))
            job["out"] = Path(directory) / "frames"
            job["out"].mkdir()
    store = job.get("store")
    try:
        yield _local(job["out"]), job
    except CapturePaused:
        if job.get("player") or job.get("observer"):
            _clear_paused()
            if store and "work" in job:
                store.save(job)
                job["files"].close()
            _paused[identity] = job
        raise
    except InvalidProgress:
        if store:
            store.check_drive()
            store.forget()
        raise
    else:
        if store:
            store.forget()
    finally:
        if identity not in _paused:
            job["files"].close()
            if store and not store.saved:
                store.clean()


def saved(data_root, spec, pid):
    """Read-only lookup. Never create staging, enroll a disk or touch a checkpoint."""
    key = spec["key"]
    receipt = data_root / ("match-" + key + ".sha256")
    if not receipt.is_file():
        return None
    target = _local(folder(data_root) / key)
    if target.exists():
        raw = _read(target / "match.json", 32 * 1024**2)
        if not receipt.is_file() or receipt.read_text("ascii") != sha256(raw).hexdigest():
            raise MatchUnavailable("Could not verify this saved match on D:.")
        metadata = json.loads(raw)
        result, frames = metadata["clip"], metadata["frames"]
        validate(result, spec, pid)
        _check_movie(target, frames, result, metadata.get("file_stamp"))
        return result, frames
    return None


def prepare(data_root, spec, pid, render, *, before_publish=None):
    """Commit only complete videos. A small local receipt authenticates removable data."""
    root = folder(data_root, enroll=True)
    root.mkdir(parents=True, exist_ok=True)
    key = spec["key"]
    target = _local(root / key)
    receipt = data_root / ("match-" + key + ".sha256")
    if target.exists():
        cached = saved(data_root, spec, pid)
        if not cached:
            raise MatchUnavailable("Could not verify this saved match on D:.")
        return cached

    def check_drive():
        if folder(data_root) != root:
            raise MatchUnavailable("The video drive changed.")

    store = Partial(data_root, root, spec, pid, check_drive)
    with _staging(root, key, store) as (out, checkpoint):
        remaining = max(0, (spec["duration_seconds"] + 1) * FPS + 2
                        - checkpoint.get("observer", 0))
        check_space(root, remaining)
        result = render(out, checkpoint)
        validate(result, spec, pid)
        frames = result.pop("frame_index")
        stamp = _check_movie(out, frames, result)
        raw = json.dumps({"clip": result, "frames": frames, "file_stamp": stamp}, allow_nan=False).encode()
        check_drive()
        if before_publish:
            before_publish()
        saving()
        metadata_path = _local(out / "match.json")
        if metadata_path.exists():
            metadata_path.unlink()  # A prior close between metadata and rename.
        with metadata_path.open("xb") as stream:
            stream.write(raw)
        receipt.write_text(sha256(raw).hexdigest(), "ascii")
        out.rename(target)
    return result, frames
