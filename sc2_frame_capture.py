from __future__ import annotations

from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from threading import Lock
from typing import Any, Callable
import json
import os
import re
import play_guard

# Current s2clientprotocol wheels contain legacy generated descriptors. A patched
# protobuf runtime remains compatible through its documented pure-Python path.
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")

_CAPTURE_LOCK = Lock()
_SC2_RUNTIME_DLLS = ("icuuc52.dll", "icuin52.dll", "icudt52.dll")
MAX_CAPTURE_GAME_LOOP = 645_120  # Eight hours at 22.4 loops per second.


class CaptureUnavailable(RuntimeError):
    """Raised when a real SC2 engine frame cannot be produced locally."""


MAP_MESSAGE = "SC2 map unavailable locally. Explore the replay data or retry after restoring the map in SC2."


class MissingReplayMap(CaptureUnavailable):
    """An engine-reported map error. Keep machine paths out of the response."""


class MissingReplayBuild(CaptureUnavailable):
    """Only expose a numeric build identifier in player-facing failure messages."""

    def __init__(self, build, message):
        super().__init__(message)
        self.build = int(build)
        self.help_text = (
            f"This replay needs SC2 build {self.build}, which is missing on this PC. "
            "The replay timeline and report are still available."
        )


@dataclass(frozen=True)
class CaptureRequest:
    replay_path: Path
    output_dir: Path
    second: float
    player_id: int
    camera_x: float | None = None
    camera_y: float | None = None
    width: int = 1280
    height: int = 720
    moment_key: str = "moment"
    game_loop: int | None = None
    expected_digest: str | None = None


def _safe_name(value: str) -> str:
    text = re.sub(r"[^A-Za-z0-9._-]+", "-", value or "moment").strip("-.")
    return (text or "moment")[:80]


def _installed_builds(data_dir: str | Path) -> list[int]:
    versions_dir = Path(data_dir) / "Versions"
    if not versions_dir.is_dir():
        return []
    builds: list[int] = []
    for path in versions_dir.iterdir():
        match = re.fullmatch(r"Base(\d+)", path.name)
        if match and path.is_dir():
            builds.append(int(match.group(1)))
    return sorted(set(builds))


def _find_windows_runtime_dirs(data_dir: str | Path) -> tuple[list[Path], list[str]]:
    """Locate SC2's bundled Windows ICU runtime without copying DLLs.

    Normal Battle.net installs place these libraries in Support64. Some custom
    installs can move supporting files, so search the install root only when
    the standard locations do not contain the full ICU trio.
    """
    root = Path(data_dir).expanduser().resolve()
    targets = {name.lower() for name in _SC2_RUNTIME_DLLS}
    found: dict[str, Path] = {}

    for directory in (root / "Support64", root / "Support", root):
        if not directory.is_dir():
            continue
        for name in _SC2_RUNTIME_DLLS:
            candidate = directory / name
            if candidate.is_file():
                found[name.lower()] = directory
        if targets.issubset(found):
            break

    if not targets.issubset(found) and root.is_dir():
        # A Battle.net installation is finite and shallow enough for this
        # fallback. Stop immediately once every required runtime is found.
        for directory, dirnames, filenames in os.walk(root):
            # Version directories contain huge game payloads but not the shared
            # Support64 ICU runtime; avoiding them keeps first capture fast.
            dirnames[:] = [d for d in dirnames if d.lower() not in {"versions", "maps", "mods"}]
            lower_files = {name.lower(): name for name in filenames}
            for target in targets - set(found):
                if target in lower_files:
                    found[target] = Path(directory)
            if targets.issubset(found):
                break

    runtime_dirs: list[Path] = []
    for name in _SC2_RUNTIME_DLLS:
        directory = found.get(name.lower())
        if directory and directory not in runtime_dirs:
            runtime_dirs.append(directory)
    missing = [name for name in _SC2_RUNTIME_DLLS if name.lower() not in found]
    return runtime_dirs, missing


def _configure_windows_runtime(run_config: Any, *, strict: bool = True) -> dict[str, Any]:
    """Give the child SC2 process the same shared-library context Battle.net uses."""
    if os.name != "nt":
        return {"configured": False, "platform": os.name, "runtime_dirs": [], "missing": []}

    runtime_dirs, missing = _find_windows_runtime_dirs(run_config.data_dir)
    if missing:
        detail = (
            "StarCraft II's Support64 runtime is incomplete. Missing: "
            + ", ".join(missing)
            + ". Open Battle.net → StarCraft II → Settings → Scan and Repair, launch the game once, then retry. "
            "Do not download replacement DLLs from third-party DLL sites."
        )
        if strict:
            raise CaptureUnavailable(detail)
        return {
            "configured": False,
            "runtime_dirs": [str(p) for p in runtime_dirs],
            "missing": missing,
            "reason": detail,
        }

    # The SC2 executable lives under Versions/BaseXXXXX, while its shared ICU
    # libraries live under Support64. PySC2 normally uses Support64 as cwd, but
    # an embedded desktop launch should not rely on inherited DLL search state.
    # Set both cwd and PATH explicitly for the child process.
    preferred = next((p for p in runtime_dirs if p.name.lower() == "support64"), runtime_dirs[0])
    run_config.cwd = str(preferred)
    env = dict(os.environ)
    if getattr(run_config, "env", None):
        env.update(run_config.env)
    existing_path = env.get("PATH", "")
    runtime_path = os.pathsep.join(str(p) for p in runtime_dirs)
    env["PATH"] = runtime_path + (os.pathsep + existing_path if existing_path else "")
    run_config.env = env
    return {
        "configured": True,
        "runtime_dirs": [str(p) for p in runtime_dirs],
        "cwd": str(preferred),
        "missing": [],
    }


def _runtime_replay_version(replay_version: Any):
    """Make an exact local-build version PySC2 accepts for new SC2 patches."""
    from pysc2.run_configs import lib as run_configs_lib

    build_version = int(getattr(replay_version, "build_version", 0) or 0)
    data_version = getattr(replay_version, "data_version", None)
    game_version = str(getattr(replay_version, "game_version", "") or "")
    if not build_version:
        raise CaptureUnavailable("The replay does not expose a usable SC2 BaseBuild.")
    if not data_version:
        raise CaptureUnavailable(
            "The replay does not expose a DataVersion, so its exact local SC2 binary cannot be selected safely."
        )
    return run_configs_lib.Version(
        game_version=game_version or f"build-{build_version}",
        build_version=build_version,
        data_version=str(data_version),
        binary="local-install",
    )


def _select_replay_run_config(replay_data: bytes):
    from pysc2 import run_configs
    from pysc2.lib import replay as replay_lib

    default_config = run_configs.get()
    replay_version = replay_lib.get_replay_version(replay_data)
    replay_build = int(getattr(replay_version, "build_version", 0) or 0)
    installed = _installed_builds(default_config.data_dir)
    exact_dir = Path(default_config.data_dir) / "Versions" / f"Base{replay_build:05d}"

    if replay_build and exact_dir.is_dir() and getattr(replay_version, "data_version", None):
        exact_version = _runtime_replay_version(replay_version)
        return run_configs.get(version=exact_version), replay_version, "exact-base-build"

    latest_build = int(getattr(default_config.version, "build_version", 0) or 0)
    if replay_build and replay_build == latest_build:
        return default_config, replay_version, "latest-alias"

    available = ", ".join(str(x) for x in installed[-8:]) or "none detected"
    raise MissingReplayBuild(replay_build,
        f"Replay {getattr(replay_version, 'game_version', 'unknown')} requires "
        f"SC2 Base{replay_build:05d}, but that local binary was not found. "
        f"Installed Base builds: {available}. Launch Battle.net, update StarCraft II, "
        "and open the game once so the matching replay binary is installed."
    )


def capture_status() -> dict[str, Any]:
    status = {
        "available": False,
        "renderer": "StarCraft II API RGB renderer",
        "requires_local_sc2": True,
        "reason": None,
        "sc2_path": os.environ.get("SC2PATH"),
        "installed_builds": [],
        "latest_build": None,
        "runtime": None,
    }
    try:
        from absl import flags
        from pysc2 import run_configs

        if not flags.FLAGS.is_parsed():
            flags.FLAGS(["sc2-master-coach"])
        run_config = run_configs.get()
        data_dir = Path(getattr(run_config, "data_dir", ""))
        status["sc2_path"] = str(data_dir) if str(data_dir) else status["sc2_path"]
        if not data_dir.is_dir():
            status["reason"] = (
                "StarCraft II was not detected. Install/run SC2 once, or set SC2PATH "
                "to the StarCraft II installation directory."
            )
            return status
        versions = data_dir / "Versions"
        if not versions.is_dir():
            status["reason"] = "The StarCraft II Versions directory was not found."
            return status
        installed = _installed_builds(data_dir)
        status["installed_builds"] = installed
        status["latest_build"] = installed[-1] if installed else None
        if not installed:
            status["reason"] = "No local StarCraft II Base build directories were found."
            return status
        if os.name == "nt":
            runtime = _configure_windows_runtime(run_config, strict=False)
            status["runtime"] = runtime
            if runtime.get("missing"):
                status["reason"] = runtime.get("reason")
                return status
        status["available"] = True
        return status
    except ImportError as exc:
        status["reason"] = f"RGB replay renderer dependency is unavailable: {exc}"
        return status
    except Exception as exc:
        status["reason"] = f"SC2 renderer readiness check failed: {type(exc).__name__}: {exc}"
        return status


def _save_rgb_image(image_data: Any, target: Path) -> dict[str, Any]:
    from PIL import Image

    width, height = image_data.size.x, image_data.size.y
    if (image_data.bits_per_pixel != 24 or width <= 0 or height <= 0
            or len(image_data.data) != width * height * 3):
        raise CaptureUnavailable("SC2 did not return a usable RGB frame.")
    target.parent.mkdir(parents=True, exist_ok=True)
    Image.frombytes("RGB", (width, height), image_data.data, "raw", "BGR").save(
        target, format="PNG", optimize=True)
    return {
        "filename": target.name,
        "width": width,
        "height": height,
    }


def _camera_action(x: float, y: float, distance: float = 0.0):
    from s2clientprotocol import common_pb2 as sc_common
    from s2clientprotocol import sc2api_pb2 as sc_pb

    return sc_pb.ObserverAction(
        camera_move=sc_pb.ActionObserverCameraMove(
            world_pos=sc_common.Point2D(x=float(x), y=float(y)),
            distance=float(distance),
        )
    )


def _step_to_loop(controller: Any, target_loop: int) -> int:
    first = controller.observe()
    current = int(first.observation.game_loop)
    while current < target_loop:
        count = min(2240, target_loop - current)
        controller.step(max(1, count))
        obs = controller.observe()
        current = int(obs.observation.game_loop)
        if obs.player_result:
            break
    return current


@dataclass(frozen=True)
class _ReplaySession:
    controller: Any
    info: Any
    replay_data: bytes
    replay_version: Any
    version_resolution: dict
    runtime_context: dict | None
    map_data_error: str | None
    restart_as_observer: Callable[[], None]


@contextmanager
def _replay_controller(req: CaptureRequest, *, clip=False, observer=False, render=True):
    from absl import flags
    from s2clientprotocol import sc2api_pb2 as sc_pb

    if not flags.FLAGS.is_parsed():
        flags.FLAGS(["sc2-master-coach"])

    replay_path = req.replay_path.expanduser().resolve()
    if not replay_path.is_file():
        raise CaptureUnavailable("The stored replay file is missing.")

    from pysc2 import run_configs

    base_run_config = run_configs.get()
    replay_data = base_run_config.replay_data(str(replay_path))
    if req.expected_digest and sha256(replay_data).hexdigest() != req.expected_digest:
        raise CaptureUnavailable("The selected replay changed before recording.")
    run_config, replay_version, version_resolution = _select_replay_run_config(replay_data)
    runtime_context = _configure_windows_runtime(run_config) if os.name == "nt" else None

    interface = sc_pb.InterfaceOptions(
        raw=True,
        score=True,
        show_cloaked=not clip,
        show_burrowed_shadows=not clip,
        show_placeholders=not clip,
    )
    interface.raw_affects_selection = True
    if render:
        interface.render.resolution.x = int(req.width)
        interface.render.resolution.y = int(req.height)
        interface.render.minimap_resolution.x = 320
        interface.render.minimap_resolution.y = 180

    size = max(640, req.width), max(480, req.height)
    with play_guard.render_engine(run_config, size, render) as controller:
        try:
            info = controller.replay_info(replay_data)
        except Exception as exc:
            if "failed to open the map archive" in str(exc).lower():
                raise MissingReplayMap(MAP_MESSAGE) from exc
            raise
        map_data = None
        map_data_error = None
        if info.local_map_path:
            try:
                try:
                    map_data = run_config.map_data(info.local_map_path, len(info.player_info))
                except TypeError:
                    map_data = run_config.map_data(info.local_map_path)
            except Exception as exc:
                map_data_error = f"{type(exc).__name__}: {exc}"
                map_data = None

        start = sc_pb.RequestStartReplay(
            replay_data=replay_data,
            map_data=map_data,
            options=interface,
            observed_player_id=0 if observer else int(req.player_id),
            disable_fog=observer,
            realtime=False,
        )
        controller.start_replay(start)

        def restart_as_observer():
            # StartReplay accepts an active replay. Reload it at loop zero in
            # the same engine, with a separate perspective and fog settings.
            if base_run_config.replay_data(str(replay_path)) != replay_data:
                raise CaptureUnavailable("Replay changed between capture passes.")
            if controller.replay_info(replay_data).game_duration_loops != info.game_duration_loops:
                raise CaptureUnavailable("Replay duration changed between capture passes.")
            second = sc_pb.RequestStartReplay()
            second.CopyFrom(start)
            second.observed_player_id = 0
            second.disable_fog = True
            controller.start_replay(second)

        yield _ReplaySession(controller, info, replay_data, replay_version, version_resolution,
                             runtime_context, map_data_error, restart_as_observer)


def _camera_track(replay_data: bytes, player_id: int, enemies=None, losses=None) -> list[tuple[int, float, float]]:
    """Resolve user slots through sc2reader. Event.pid alone can refer to a teammate."""
    from io import BytesIO
    import math
    import sc2reader

    replay = sc2reader.load_replay(BytesIO(replay_data), load_level=4, load_map=False)
    if enemies is not None:
        teams = {p.pid: p.team.number for p in replay.players if p.team}
        if player_id in teams:
            enemies.update(pid for pid, team in teams.items() if team != teams[player_id])
        if losses is not None:
            for event in replay.tracker_events:
                if event.name != "UnitDiedEvent":
                    continue
                owner = getattr(getattr(event, "unit", None), "owner", None)
                killer = getattr(getattr(event, "killing_player", None), "pid", None)
                if getattr(owner, "pid", None) == player_id and killer in enemies:
                    if not getattr(event.unit, "hallucinated", False):
                        losses.append((event.frame, event.x, event.y, killer, event.unit.id,
                                       event.unit.name))
    track = []
    for event in replay.game_events:
        if (event.name != "CameraEvent"
                or getattr(getattr(event, "player", None), "pid", None) != player_id):
            continue
        # sc2reader uses (0, 0) when an update contains zoom only.
        if (event.x or event.y) and math.isfinite(event.x) and math.isfinite(event.y):
            track.append((event.frame, event.x, event.y))
    if not track:
        raise CaptureUnavailable("No recorded camera centers for this player.")
    return track


def _clip_image(req, controller, target, observer, enemies, units, snapshots=None, *, terminal=None):
    from PIL import Image

    response = controller.observe(disable_fog=observer)
    obs = response.observation
    if terminal is not None and getattr(response, "player_result", None):
        terminal.append(int(obs.game_loop))
    if obs.game_loop != target:
        raise CaptureUnavailable("Replay views did not reach the same requested game loop.")
    if not obs.render_data.HasField("map"):
        raise CaptureUnavailable("The local replay renderer returned no RGB image.")
    plane = obs.render_data.map
    if snapshots is not None:
        snapshots[target] = obs.raw_data, controller.game_info().start_raw.pathing_grid
    if (plane.bits_per_pixel != 24 or (plane.size.x, plane.size.y) != (req.width, req.height)
            or len(plane.data) != req.width * req.height * 3):
        raise CaptureUnavailable("The replay renderer returned an invalid RGB image.")
    for unit in obs.raw_data.units:
        if unit.owner in enemies and unit.tag and unit.display_type == 1:
            units[unit.tag] = (unit.pos.x, unit.pos.y, unit.owner, unit.unit_type)
    return Image.frombytes("RGB", (req.width, req.height), plane.data, "raw", "BGR")


def _project_enemy(x, y, cx, cy):
    # Approximate the default 16:9 camera perspective.
    depth = 24 * max(.6, 1 + .022 * (y - cy))
    return .5 + (x - cx) / depth, .5 - (y - cy) * .85 * 16 / (9 * depth)


def _decision_windows(samples, sightings, losses, rate):
    """Review the first personal loss. Lead times are coaching estimates, not pathfinding."""
    if not losses or not samples:
        return []
    loss, lx, ly, killer = min(losses)[:4]
    if not samples[0][0] < loss <= samples[-1][0]:
        return []
    windows = []
    for action, lead in (("Scout", 6), ("Reposition", 3), ("Retreat", 1)):
        frames = {}
        for loop, cx, cy in samples:
            if not lead * rate <= loss - loop < (lead + 1) * rate:
                continue
            candidates = []
            for x, y, owner, _ in sightings.get(loop, {}).values():
                distance = (x - lx)**2 + (y - ly)**2
                if owner != killer or distance > 12**2:
                    continue
                px, py = _project_enemy(x, y, cx, cy)
                if .05 < px < .95 and .09 < py < .91:
                    candidates.append((distance, px, py))
            if candidates:
                _, px, py = min(candidates)
                frames[str(loop)] = {"x": round(px, 4), "y": round(py, 4)}
        if frames:
            windows.append(dict(action=action, loop=int(next(reversed(frames))),
                                loss_loop=loss, frames=frames))
    return windows


def _frame_cue(player, observer, cx, cy, visible, units, previous, focus=None):
    """Mark an approximate area, only where replay telemetry supports the comparison."""
    from PIL import ImageChops

    width, height = player.size
    scale = width / 24
    best = None
    for tag, (x, y, owner, kind) in units.items():
        nx, ny = _project_enemy(x, y, cx, cy)
        px, py = width * nx, height * ny
        if not (.05 * width < px < .95 * width and .09 * height < py < .91 * height):
            continue
        old = previous.get(tag)
        moving = bool(old and old[2:] == (owner, kind)
                      and .01 < (x - old[0]) ** 2 + (y - old[1]) ** 2 < 4)
        hidden = tag not in visible
        if hidden:
            # Require a local visual difference too. A changed pixel alone can be an effect.
            r = max(2, round(scale))
            box = (round(px)-r, round(py)-r, round(px)+r, round(py)+r)
            diff = ImageChops.difference(player.crop(box), observer.crop(box)).convert("L")
            if sum(diff.histogram()[32:]) < r * r * .12:
                continue
        score = (hidden, tag == focus, moving, -((px-width/2)**2 + (py-height/2)**2))
        if best is None or score > best[0]:
            best = score, tag, kind, px, py, hidden, moving
    if best is None:
        return None, None
    from pysc2.lib.units import get_unit_type
    _, tag, kind, px, py, hidden, moving = best
    unit_type = get_unit_type(kind)
    return tag, dict(x=round(px/width, 4), y=round(py/height, 4),
                     hidden=hidden, moving=moving, unit=unit_type.name if unit_type else "unit")


def _scouting_question(cue):
    if cue["hidden"]:
        if "Burrowed" in cue["unit"]:
            return "Where could you bring detection before committing to this fight?"
        if cue["moving"]:
            return "Where could a scout have spotted this movement before it reached your team?"
        return "What could you safely send to check this area before committing?"
    if cue["moving"]:
        return "Did you see the movement in time to warn your allies or pull back?"
    return "What does this sighting tell you about whether to commit or wait for support?"


def _ground_paths(grid, start, limit):
    """Bounded eight-way travel on SC2 pathing cells, without cutting corners."""
    from heapq import heappop, heappush

    if not grid(*start):
        return {}
    paths = {start: (0., None)}
    queue = [(0., start)]
    while queue:
        distance, cell = heappop(queue)
        if distance > paths[cell][0]:
            continue
        x, y = cell
        for dx, dy in ((1,0), (-1,0), (0,1), (0,-1), (1,1), (1,-1), (-1,1), (-1,-1)):
            neighbor = x + dx, y + dy
            cost = distance + (2**.5 if dx and dy else 1)
            if cost > limit or (neighbor in paths and cost >= paths[neighbor][0]):
                continue
            if not grid(*neighbor) or (dx and dy and not (grid(x+dx, y) and grid(x, y+dy))):
                continue
            paths[neighbor] = cost, cell
            heappush(queue, (cost, neighbor))
    return paths


def _walkable(grid):
    width, height = grid.size.x, grid.size.y
    bits = grid.bits_per_pixel
    data = grid.data
    if bits not in (1, 8) or len(data) * 8 < width * height * bits:
        return lambda x, y: False

    def walk(x, y):
        if not (0 <= x < width and 0 <= y < height):
            return False
        i = y * width + x
        return bool(data[i // 8] & (128 >> (i % 8))) if bits == 1 else bool(data[i])
    return walk


def _savings(raw, grid, types, losses, loop, rate, pid, camera, response):
    """Independent timing ceilings for recorded losses. No simulated kills or win odds."""
    import math

    totals = {k: dict(units={}, minerals=0, gas=0, unknown=0)
              for k in ("observed", "escape", "own", "ally")}
    costs = {kind.name: kind for kind in types.values()}
    available = {(u.tag & 0xffffffff, types[u.unit_type].name): u for u in raw.units
                 if u.owner == pid and u.display_type == 1 and u.unit_type in types
                 and not u.is_hallucination and u.build_progress >= 1}

    def count(key, name):
        total = totals[key]
        total["units"][name] = total["units"].get(name, 0) + 1
        kind = costs.get(name)
        if kind is None:
            total["unknown"] += 1
        else:
            total["minerals"] += kind.mineral_cost
            total["gas"] += kind.vespene_cost

    first = min(losses)
    seen = set()
    matched = 0
    for loss in sorted(losses):
        death, x, y, killer, tag, name = loss
        if (tag in seen or death <= loop or death - first[0] > 10 * rate
                or math.hypot(x - first[1], y - first[2]) > 12):
            continue
        seen.add(tag)
        count("observed", name)
        unit = available.get((tag, name))
        if unit is None:
            continue
        matched += 1
        seconds = (death - loop) / rate
        if costs[name].movement_speed > 0 and not unit.is_flying:
            candidate = response if loss == first else _spatial_response(
                raw, grid, types, loss, loop, rate, pid, camera)
            route = (candidate or {}).get("escape")
            if route and not route.get("exposed") and route["eta"] + .5 <= seconds:
                count("escape", name)
        # A single reinforcement is sent to the original position, not to
        # every victim separately. Only credit the same local attack.
        if killer == first[3] and math.hypot(x - first[1], y - first[2]) <= 6:
            for key in ("own", "ally"):
                support = response.get(key)
                if support and support["eta"] + 1.5 <= seconds:
                    count(key, name)
    totals["matched"] = matched
    return totals


def _spatial_response(raw, grid, types, loss, loop, rate, pid, camera):
    """Estimate travel from this player observation only. Never infer a safe route."""
    import math

    units = [u for u in raw.units if u.display_type == 1 and u.unit_type in types]
    # The SC2 protocol adds a high word to the tracker's index/recycle id.
    target = next((u for u in units if u.owner == pid and (u.tag & 0xffffffff) == loss[4]), None)
    if (target is None or target.is_flying or loop >= loss[0]
            or (len(loss) > 5 and types[target.unit_type].name != loss[5])):
        return None
    origin = (target.pos.x, target.pos.y)
    start = tuple(map(int, origin))
    paths = _ground_paths(_walkable(grid), start, 32)
    if not paths:
        return None
    budget = (loss[0] - loop) / rate
    result = {"unit": types[target.unit_type].name, "seconds": round(budget, 2)}
    # SC2 data speeds use simulation seconds (16 loops), unlike the playback clock.
    def travel(unit, distance):
        return distance * 16 / (types[unit.unit_type].movement_speed * rate)

    def center(cell):
        return cell[0] + .5, cell[1] + .5

    threats = [(u.pos.x, u.pos.y) for u in units if u.alliance == 4
               and math.dist(origin, (u.pos.x, u.pos.y)) <= 12]
    if threats and types[target.unit_type].movement_speed and not target.is_burrowed:
        def clearance(point):
            return min(math.dist(point, enemy) for enemy in threats)

        # Require four tiles of additional separation, with no nearer pass en route.
        baseline = clearance(origin)
        routes = sorted((distance, cell) for cell, (distance, _) in paths.items()
                        if distance <= 10 and clearance(center(cell)) >= baseline + 4)
        for distance, cell in routes:
            points = []
            while cell != start:
                points.append(center(cell))
                cell = paths[cell][1]
            if any(clearance(p) < baseline for p in points):
                continue
            points.append(origin)
            points.reverse()
            distance = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
            eta = travel(target, distance)
            projected = [_project_enemy(x, y, *camera) for x, y in points]
            # A route can fit the clock yet end inside a visible attacker's range.
            exposed = any(
                weapon.type in (1, 3)
                and math.dist(points[-1], (enemy.pos.x, enemy.pos.y))
                <= weapon.range + target.radius + enemy.radius
                for enemy in units if enemy.alliance == 4 and not enemy.is_hallucination
                for weapon in types[enemy.unit_type].weapons
            )
            result["escape"] = dict(distance=round(distance, 1), eta=round(eta, 2),
                                    fits=eta <= budget, exposed=exposed, points=projected, world=points)
            break

    for u in units:
        kind = types[u.unit_type]
        if (u.alliance not in (1, 2) or u.tag == target.tag or u.build_progress < 1
                or u.is_hallucination or u.is_burrowed or not kind.movement_speed
                or kind.name in ("Probe", "SCV", "Drone", "Interceptor", "MULE")):
            continue
        # Some air units attack via abilities or interceptors and lack a weapon entry.
        if not (any(w.type in (1, 3) for w in kind.weapons)
                or kind.name in ("Battlecruiser", "Carrier", "VoidRay")):
            continue
        pos = (u.pos.x, u.pos.y)
        if u.is_flying:
            distance = math.dist(origin, pos)
        else:
            cell = tuple(map(int, pos))
            if cell not in paths:
                continue
            distance = paths[cell][0]
        eta = travel(u, distance)
        key = "ally" if u.alliance == 2 else "own"
        if key not in result or eta < result[key]["eta"]:
            result[key] = dict(unit=kind.name, eta=round(eta, 2), fits=eta <= budget,
                               mode="air" if u.is_flying else "ground", tag=u.tag)
    return result


@dataclass
class _Combatant:
    unit: Any
    kind: Any
    pos: tuple
    hp: float
    shield: float
    cooldown: float
    target: int
    flying: bool

    def hit(self, damage):
        if self.shield > 0:
            damage = max(.5, damage - self.unit.shield_upgrade_level)
            absorbed = min(self.shield, damage)
            self.shield -= absorbed
            damage -= absorbed
        if damage > 0:
            armor = self.kind.armor + self.unit.armor_upgrade_level
            self.hp = max(0., self.hp - max(.5, damage - armor))


def _skirmish(units, types, walk, focus, rate, route=(), support=None, duration=6,
              focus_fire=False):
    """Resolve one local branch in game loops, applying each volley simultaneously."""
    from math import dist, ceil

    team = focus.owner
    actors = {u.tag: _Combatant(u, types[u.unit_type], (u.pos.x, u.pos.y), u.health,
                                 u.shield, u.weapon_cooldown, u.engaged_target_tag, u.is_flying)
              for u in units}
    subject = actors[focus.tag]
    destination = subject.pos
    waypoints = list(route[1:])
    ground_locust = next((k for k in types.values() if k.name == "LocustMP"), None)
    shots = pursuits = 0
    death_time = None
    for tick in range(ceil(duration * rate)):
        active = [a for a in actors.values() if a.hp > 0]
        if support and tick >= (support[1] + .5) * rate:
            u = support[0]
            actors[u.tag] = _Combatant(u, types[u.unit_type], destination, u.health,
                                        u.shield, 0, 0, u.is_flying)
            active.append(actors[u.tag])
            support = None
        for a in active:
            if (a.kind.name == "LocustMPFlying" and ground_locust and tick >= rate * .75
                    and walk(int(a.pos[0]), int(a.pos[1]))):
                a.kind, a.flying = ground_locust, False

        moves, hits = [], []
        for a in active:
            u = a.unit
            fleeing = a is subject and waypoints and tick >= rate * .5
            if fleeing:
                goal = waypoints[0]
            else:
                if a.kind.name == "PhotonCannon" and not u.is_powered:
                    continue
                # Keep an observed target while legal. Reacquire nearest on death.
                candidates = []
                for b in active:
                    if (u.alliance == 4) == (b.unit.alliance == 4):
                        continue
                    weapon = next((w for w in a.kind.weapons
                                   if w.type in (3, 2 if b.flying else 1) and w.damage > 0), None)
                    approaching = a.kind.name == "LocustMPFlying" and not b.flying
                    if not weapon and not approaching:
                        continue
                    gap = dist(a.pos, b.pos) - u.radius - b.unit.radius
                    if u.alliance != 4 and (not weapon or gap > weapon.range):
                        continue
                    preferred = focus.tag if focus_fire and u.alliance == 4 else a.target
                    candidates.append((b.unit.tag != preferred, gap, b.unit.tag, b, weapon))
                if not candidates:
                    continue
                _, gap, a.target, victim, weapon = min(candidates)
                if weapon and gap <= weapon.range:
                    if tick >= a.cooldown:
                        bonus = sum(d.bonus for d in weapon.damage_bonus
                                    if d.attribute in victim.kind.attributes)
                        for _ in range(weapon.attacks):
                            hits.append((victim, weapon.damage + bonus))
                            shots += 1
                        a.cooldown = tick + max(1, round(weapon.speed * 16))
                    continue
                goal = victim.pos
            distance = dist(a.pos, goal)
            if not distance or u.is_burrowed:
                continue
            fraction = min(1, a.kind.movement_speed / (16 * distance))
            pos = tuple(v + (g-v)*fraction for v, g in zip(a.pos, goal))
            if not a.flying and not all(walk(int(x), int(y)) for x in (a.pos[0], pos[0])
                                        for y in (a.pos[1], pos[1])):
                continue
            moves.append((a, pos))
            if fleeing and fraction == 1:
                waypoints.pop(0)
            elif u.alliance == 4 and fraction > 0:
                pursuits += 1
        for a, pos in moves:
            a.pos = pos
        for victim, damage in hits:
            victim.hit(damage)
        if subject.hp <= 0 and death_time is None:
            death_time = round(tick / rate, 2)
    lost = [a for a in actors.values() if a.unit.owner == team and a.hp <= 0]
    return dict(hp=round(subject.hp, 1), shield=round(subject.shield, 1), death_time=death_time,
                shots=shots, pursuit_steps=pursuits, losses=len(lost),
                minerals=sum(a.kind.mineral_cost for a in lost),
                gas=sum(a.kind.vespene_cost for a in lost))


def _battle(raw, grid, types, loss, rate, pid, response):
    from math import hypot

    units = [u for u in raw.units if u.display_type == 1 and u.unit_type in types
             and u.alliance in (1, 2, 4) and u.health > 0 and not u.is_hallucination
             and u.build_progress >= 1]
    focus = next((u for u in units if u.owner == pid and (u.tag & 0xffffffff) == loss[4]
                  and types[u.unit_type].name == loss[5]), None)
    if not focus:
        return None
    nearby = sorted(units, key=lambda u: hypot(u.pos.x-focus.pos.x, u.pos.y-focus.pos.y))
    nearby = [u for u in nearby if hypot(u.pos.x-focus.pos.x, u.pos.y-focus.pos.y) <= 12]
    if len(nearby) > 48:
        return {"unavailable": "Too many nearby units for a bounded simulation."}
    enemies = [types[u.unit_type] for u in nearby if u.alliance == 4]
    landing = any(k.name == "LocustMPFlying" for k in enemies)
    if not landing and not any(w.type in (1, 3) for k in enemies for w in k.weapons):
        return {"unavailable": "No visible direct ground attack to model at this frame."}
    args = nearby, types, _walkable(grid), focus, rate
    results = {"hold": _skirmish(*args), "focused": _skirmish(*args, focus_fire=True)}
    if response.get("escape"):
        results["escape"] = _skirmish(*args, route=response["escape"]["world"])
        results["focusedEscape"] = _skirmish(*args, route=response["escape"]["world"],
                                              focus_fire=True)
    for key in ("own", "ally"):
        option = response.get(key)
        if not option or option["eta"] + .5 >= 6:
            continue
        reinforcement = next((u for u in units if u.tag == option["tag"]), None)
        if (reinforcement and reinforcement not in nearby
                and any(w.type in (1, 3) for w in types[reinforcement.unit_type].weapons)):
            results[key] = _skirmish(*args, support=(reinforcement, option["eta"]))
    return dict(branches=results, landing=landing, participants=len(nearby))


def _render_pass(controller, samples, observer, req, staging, enemies, sightings, cues,
                 loss=None, rate=22.4, *, progress=None, movie=None, frames=None, terminal=None,
                 checkpoint=None):
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo

    previous = {}
    focus = None
    snapshots = {}
    phase = "observer" if observer else "player"
    resume = (checkpoint or {}).get(phase, 0)
    if observer and resume:
        previous, focus = checkpoint["tracking"]
    if progress is not None:
        progress(phase, resume, len(samples))
    current = int(controller.observe().observation.game_loop)
    for index, (target, x, y) in enumerate(samples):
        if index < resume:
            continue
        if current >= target:
            raise CaptureUnavailable("Replay advanced beyond the requested camera sample.")
        while current < target - 1:
            count = min(112, target - 1 - current)
            controller.step(count)
            current += count
            if terminal is not None and getattr(getattr(controller, "status", None), "name", "") == "ended":
                # A result between sample times has no next camera action.
                final = controller.observe(disable_fog=observer)
                if not final.player_result or not index:
                    raise CaptureUnavailable("Replay ended without a confirmed result.")
                terminal.append(int(final.observation.game_loop))
                return snapshots
        controller.observer_act(_camera_action(x, y))
        controller.step(1)
        units = {}
        remaining = (loss[0] - target) / rate if loss else 0
        save = 1 <= remaining < 2 or 3 <= remaining < 4 or 6 <= remaining < 7
        view = _clip_image(req, controller, target, observer, enemies, units,
                           snapshots if save else None, **({"terminal": terminal} if terminal is not None else {}))
        frame = staging / f"{target}.png" if movie is None else None
        if observer:
            pair = Image.new("RGB", (req.width * 2, req.height))
            if movie is not None:
                length = int.from_bytes(staging.read(4), "little")
                if not 0 < length <= req.width * req.height * 4 + 65536:
                    if checkpoint is not None and "store" in checkpoint:
                        from capture_checkpoint import InvalidProgress
                        raise InvalidProgress("Invalid saved frame. Reopen Full match to restart.")
                    raise CaptureUnavailable("Invalid temporary frame.")
                data = staging.read(length)
                if checkpoint is not None and "player_index" in checkpoint:
                    offset, size, digest = checkpoint["player_index"][index]
                    if (offset + size != staging.tell() or size != length + 4 or len(data) != length
                            or sha256(data).hexdigest() != digest):
                        from capture_checkpoint import InvalidProgress
                        raise InvalidProgress("A saved player frame changed. Select Full match to restart.")
                frame = BytesIO(data)
            with Image.open(frame) as player:
                pair.paste(player, (0, 0))
                visible = (set(json.loads(player.info["visible_tags"])) if sightings is None
                           else sightings.pop(target))
                focus, cue = _frame_cue(player, view, x, y, visible, units, previous, focus)
                if cue:
                    cue["question"] = _scouting_question(cue)
                    cues[str(target)] = cue
            previous = units
            pair.paste(view, (req.width, 0))
            if movie is None:
                pair.save(req.output_dir / f"{index:06d}.jpg", format="JPEG", quality=86)
            else:
                image = BytesIO()
                pair.save(image, format="JPEG", quality=86)
                raw = image.getvalue()
                frames.append((movie.tell(), len(raw), sha256(raw).hexdigest()))
                movie.write(raw)
        elif movie is not None:
            # One sequential, buffered stream avoids thousands of small USB writes.
            info = PngInfo()
            info.add_text("visible_tags", json.dumps(list(units)))
            image = BytesIO()
            view.save(image, format="PNG", compress_level=1, pnginfo=info)
            raw = image.getvalue()
            if checkpoint is not None and "player_index" in checkpoint:
                checkpoint["player_index"].append((staging.tell(), len(raw) + 4, sha256(raw).hexdigest()))
            staging.write(len(raw).to_bytes(4, "little"))
            staging.write(raw)
        else:
            sightings[target] = units
            view.save(frame, compress_level=1)
        current = target
        if checkpoint is not None:
            checkpoint[phase] = index+1
            if observer:
                checkpoint["tracking"] = (previous, focus)
                checkpoint["cursor"] = staging.tell()
            store = checkpoint.get("store")
            if store and not terminal and index + 1 < len(samples) and (index == 0 or (index + 1) % store.interval == 0):
                store.save(checkpoint)
        if progress is not None:
            progress(phase, index + 1, len(samples))
        if terminal:
            break
    return snapshots


def _camera_samples(track, first, last, rate, fps):
    """Sample the recorded camera at fixed cadence, including the exact final loop."""
    if last <= first:
        raise CaptureUnavailable("No recorded player camera in the requested replay interval.")
    loops = [first]
    while loops[-1] < last:
        loops.append(min(last, first + round(len(loops) * rate / fps)))
    samples = []
    cursor = 0
    for target in loops:
        while cursor + 1 < len(track) and track[cursor + 1][0] < target:
            cursor += 1
        _, x, y = track[cursor]
        samples.append((target, x, y))
    return loops, samples


def capture_full_match(req: CaptureRequest, *, duration_seconds: int, fps: int,
                       loops_per_second: float,
                       progress: Callable[[str, int, int], None], checkpoint=None) -> dict[str, Any]:
    """Render both synchronized perspectives in the caller's private staging directory."""
    from tempfile import TemporaryFile

    if (type(duration_seconds) is not int or not 1 <= duration_seconds <= 3600
            or type(fps) is not int or fps not in (4, 8)
            or type(loops_per_second) not in (int, float) or not fps <= loops_per_second <= 32
            or type(req.player_id) is not int or req.player_id <= 0
            or type(req.width) is not int or not 1 <= req.width <= 1920
            or type(req.height) is not int or not 1 <= req.height <= 1080
            or not callable(progress)):
        raise CaptureUnavailable("Invalid full-match capture settings.")
    req.output_dir.mkdir(parents=True, exist_ok=True)
    with _CAPTURE_LOCK, ExitStack() as local:
        if checkpoint is None:
            checkpoint = {"files": local}
        frames = checkpoint.setdefault("frames", [])
        with _replay_controller(req, clip=True, observer=False) as runtime:
            # The imported duration is rounded to seconds. Only SC2 knows the
            # final game loop, which may be between regular frame samples.
            last = runtime.info.game_duration_loops
            if type(last) is not int or not 0 < last <= 3600 * loops_per_second:
                raise CaptureUnavailable("Full-match capture requires a replay of at most one hour.")
            enemies, cues = set(), checkpoint.setdefault("cues", {})
            track = _camera_track(runtime.replay_data, req.player_id, enemies)
            camera_loop = track[0][0]
            first = camera_loop + 1
            loops, samples = _camera_samples(track, first, last, loops_per_second, fps)
            identity = (sha256(runtime.replay_data).hexdigest(), req.player_id, fps, loops_per_second,
                        req.width, req.height, first, last)
            if checkpoint.setdefault("identity", identity) != identity:
                if "store" in checkpoint:
                    from capture_checkpoint import InvalidProgress
                    raise InvalidProgress("The paused replay or settings changed.")
                raise CaptureUnavailable("The paused replay or settings changed.")
            store = checkpoint.get("store")
            if store:
                checkpoint["work"], checkpoint["movie"] = store.streams(checkpoint)
            elif "work" not in checkpoint:
                stack = checkpoint["files"]
                checkpoint["work"] = stack.enter_context(TemporaryFile(dir=req.output_dir, buffering=8 << 20))
                checkpoint["movie"] = stack.enter_context((req.output_dir / "views.mjpg").open("xb", buffering=8 << 20))
            work, movie = checkpoint["work"], checkpoint["movie"]
            endings = checkpoint.setdefault("endings", [])
            for observer in (False, True):
                if not observer and endings:
                    continue
                if observer:
                    work.seek(checkpoint.get("cursor", 0))
                    runtime.restart_as_observer()
                terminal = []
                _render_pass(runtime.controller, samples, observer, req, work,
                             enemies, None, cues, progress=progress, movie=movie, frames=frames,
                             terminal=terminal, checkpoint=checkpoint)
                endings.append(terminal[0] if terminal else last)
                if store and not observer:
                    store.save(checkpoint)
            movie.close()
            work.close()
            # SC2 can report a winner before the archive's trailing loops.
            # Require both perspectives to reach that same result within a frame.
            loops = loops[:len(frames)]
            if (endings[0] != endings[1] or not loops or endings[0] > last
                    or not 0 <= endings[0] - loops[-1] < loops_per_second / fps + 1):
                raise CaptureUnavailable("The two cameras did not reach the same game result.")
    return {
        "loops": loops, "fps": fps, "loops_per_second": loops_per_second, "cues": cues,
        "warnings": [], "game_duration_loops": last, "result_loop": endings[0], "frame_index": frames,
        "width": req.width * 2, "height": req.height, "player_id": req.player_id,
        "camera": "Recorded player camera centers. Original HUD, pitch and zoom are not reproduced.",
        "first_camera_loop": camera_loop, "head_trim_loops": first,
        "start_trimmed": first > 0, "end_trimmed": False, "actual_game_render": True,
    }


def capture_replay_clip(req: CaptureRequest, *, start_loop: int, end_loop: int,
                        fps: int = 8, loops_per_second: float = 22.4) -> dict[str, Any]:
    """Render two independent passes into a caller-owned staging directory, including both endpoints."""
    if (type(start_loop) is not int or type(end_loop) is not int
            or not 0 <= start_loop < end_loop <= MAX_CAPTURE_GAME_LOOP
            or type(req.player_id) is not int or req.player_id <= 0
            or type(fps) is not int or not 1 <= fps <= loops_per_second <= 32
            or not 1 <= req.width <= 1920 or not 1 <= req.height <= 1080):
        raise CaptureUnavailable("Invalid replay clip settings.")
    from tempfile import TemporaryDirectory

    req.output_dir.mkdir(parents=True, exist_ok=True)
    with _CAPTURE_LOCK, TemporaryDirectory(dir=req.output_dir) as work:
        with _replay_controller(req, clip=True, observer=False) as runtime:
            controller, info, replay_data = runtime.controller, runtime.info, runtime.replay_data
            enemies, sightings, cues = set(), {}, {}
            losses = []
            track = _camera_track(replay_data, req.player_id, enemies, losses)
            # An event at loop N takes effect in the player observation at N+1.
            first = max(start_loop, track[0][0] + 1)
            last = min(end_loop, info.game_duration_loops)
            loops, samples = _camera_samples(track, first, last, loops_per_second, fps)
            in_clip = [row for row in losses if first <= row[0] <= last]
            loss = min(in_clip, default=None)
            snapshots = _render_pass(controller, samples, False, req, Path(work), enemies,
                                     sightings, cues, loss, loops_per_second)
            warnings = _decision_windows(samples, sightings, in_clip, loops_per_second)
            if warnings and snapshots:
                types = {u.unit_id: u for u in controller.data_raw().units}
                cameras = {t: (x, y) for t, x, y in samples}
                for warning in warnings:
                    t = warning["loop"]
                    raw, grid = snapshots[t]
                    warning["response"] = _spatial_response(
                        raw, grid, types, loss, t, loops_per_second, req.player_id, cameras[t])
                    if warning["response"]:
                        warning["response"]["savings"] = _savings(
                            raw, grid, types, in_clip, t, loops_per_second, req.player_id,
                            cameras[t], warning["response"])
                        response = warning["response"]
                        response["battle"] = _battle(raw, grid, types, loss, loops_per_second,
                                                     req.player_id, response)
                        response.get("escape", {}).pop("world", None)
                        for key in ("own", "ally"):
                            response.get(key, {}).pop("tag", None)
            runtime.restart_as_observer()
            _render_pass(controller, samples, True, req, Path(work), enemies, sightings, cues)
    return {
        "loops": loops, "fps": fps, "loops_per_second": loops_per_second, "cues": cues,
        "warnings": warnings,
        "width": req.width * 2, "height": req.height, "player_id": req.player_id,
        "camera": "Recorded player camera centers. Original HUD, pitch and zoom are not reproduced.",
        "start_trimmed": first > start_loop, "end_trimmed": last < end_loop,
        "actual_game_render": True,
    }


def _capture_locked(req: CaptureRequest) -> dict[str, Any]:
    safe_key = _safe_name(req.moment_key)
    stem = f"{safe_key}-{int(round(req.second * 10)):06d}-p{int(req.player_id)}"
    if req.game_loop is not None:
        stem = f"{stem}-g{req.game_loop}"
    stem += "-bgr1"  # Earlier still caches had red and blue reversed.
    player_path = req.output_dir / f"{stem}-player-pov.png"
    truth_path = req.output_dir / f"{stem}-observer-truth.png"
    player_minimap_path = req.output_dir / f"{stem}-player-minimap.png"
    truth_minimap_path = req.output_dir / f"{stem}-truth-minimap.png"
    metadata_path = req.output_dir / f"{stem}.json"

    if player_path.is_file() and truth_path.is_file() and metadata_path.is_file():
        return json.loads(metadata_path.read_text(encoding="utf-8"))

    with _replay_controller(req) as runtime:
        controller, info = runtime.controller, runtime.info
        replay_version, version_resolution = runtime.replay_version, runtime.version_resolution
        runtime_context, map_data_error = runtime.runtime_context, runtime.map_data_error
        loops_per_second = 22.4
        if getattr(info, "game_duration_seconds", 0) and getattr(info, "game_duration_loops", 0):
            loops_per_second = float(info.game_duration_loops) / float(info.game_duration_seconds)
        target_loop = (
            req.game_loop
            if req.game_loop is not None
            else max(0, int(round(float(req.second) * loops_per_second)))
        )
        reached_loop = _step_to_loop(controller, target_loop)
        if req.game_loop is not None and reached_loop != target_loop:
            raise CaptureUnavailable("The requested game loop could not be reached in this replay.")

        if req.camera_x is not None and req.camera_y is not None:
            controller.observer_act(_camera_action(req.camera_x, req.camera_y))
            controller.step(1)

        player_obs = controller.observe(disable_fog=False)
        truth_obs = controller.observe(disable_fog=True)

        player_render = player_obs.observation.render_data
        truth_render = truth_obs.observation.render_data
        if not player_render.HasField("map") or not truth_render.HasField("map"):
            raise CaptureUnavailable(
                "SC2 started the replay but did not return RGB render_data. "
                "Check graphics support and the local game installation."
            )

        req.output_dir.mkdir(parents=True, exist_ok=True)
        player_meta = _save_rgb_image(player_render.map, player_path)
        truth_meta = _save_rgb_image(truth_render.map, truth_path)
        player_minimap_meta = None
        truth_minimap_meta = None
        if player_render.HasField("minimap"):
            player_minimap_meta = _save_rgb_image(player_render.minimap, player_minimap_path)
        if truth_render.HasField("minimap"):
            truth_minimap_meta = _save_rgb_image(truth_render.minimap, truth_minimap_path)

    result = {
        "renderer": "StarCraft II API RGB renderer",
        "actual_game_render": True,
        "requested_second": round(float(req.second), 3),
        "target_game_loop": target_loop,
        "reached_game_loop": reached_loop,
        "loops_per_second": round(loops_per_second, 4),
        "player_id": int(req.player_id),
        "replay_version": {
            "game_version": getattr(replay_version, "game_version", None),
            "build_version": getattr(replay_version, "build_version", None),
            "data_version": getattr(replay_version, "data_version", None),
            "resolution": version_resolution,
        },
        "runtime_context": runtime_context,
        "map_data_warning": map_data_error,
        "camera": {
            "x": req.camera_x,
            "y": req.camera_y,
            "source": "recorded replay camera" if req.camera_x is not None and req.camera_y is not None else "SC2 default camera",
        },
        "frames": {
            "player": player_meta,
            "truth": truth_meta,
            "player_minimap": player_minimap_meta,
            "truth_minimap": truth_minimap_meta,
        },
        "evidence_boundary": (
            "Frames are rendered by the local StarCraft II engine from the replay. "
            "Player POV keeps fog enabled; Observer Truth requests fog disabled. "
            "The render resolution is chosen by SC2 Master Coach and may not exactly match "
            "the player's original monitor resolution or UI scale."
        ),
    }
    metadata_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def capture_replay_views(req: CaptureRequest) -> dict[str, Any]:
    with _CAPTURE_LOCK:
        try:
            return _capture_locked(req)
        except (CaptureUnavailable, play_guard.CapturePaused):
            raise
        except ImportError as exc:
            raise CaptureUnavailable(f"Replay rendering dependency is unavailable: {exc}") from exc
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            if (
                "SC2" in message
                or "StarCraft" in message
                or "binary" in message.lower()
                or "Unknown game version" in message
                or "BaseBuild" in message
                or "icuuc52.dll" in message.lower()
            ):
                raise CaptureUnavailable(message) from exc
            raise RuntimeError(message) from exc


def capture_gap_clip(req: CaptureRequest, *, start_loop: int, end_loop: int,
                     loops_per_second: float) -> dict[str, Any]:
    """One observer pass following the selected player's recorded camera."""
    if (type(start_loop) is not int or type(end_loop) is not int
            or not 0 <= start_loop < end_loop <= MAX_CAPTURE_GAME_LOOP
            or type(req.player_id) is not int or req.player_id <= 0
            or loops_per_second != 22.4 or end_loop - start_loop > 1152
            or not 1 <= req.width <= 1920 or not 1 <= req.height <= 1080):
        raise CaptureUnavailable("Invalid comparison window.")
    fps = 4
    with _CAPTURE_LOCK, _replay_controller(req, clip=True, observer=True) as runtime:
        controller, info, replay_data = runtime.controller, runtime.info, runtime.replay_data
        track = _camera_track(replay_data, req.player_id)
        first = max(start_loop, track[0][0] + 1)
        last = min(end_loop, info.game_duration_loops)
        current = controller.observe().observation.game_loop
        if first <= current or first >= last:
            raise CaptureUnavailable("No camera coverage.")
        loops, cursor = [], 0
        while current < last:
            target = min(first + round(len(loops) * loops_per_second / fps), last)
            while cursor + 1 < len(track) and track[cursor + 1][0] < target:
                cursor += 1
            if current < target - 1:
                controller.step(target - current - 1)
            controller.observer_act(_camera_action(*track[cursor][1:]))
            controller.step(1)
            image = _clip_image(req, controller, target, True, set(), {})
            image.save(req.output_dir / f"{len(loops):06}.jpg", quality=90)
            loops.append(target)
            current = target
    return dict(loops=loops, fps=fps, loops_per_second=loops_per_second, cues={}, warnings=[],
                width=req.width, height=req.height, player_id=req.player_id, observer_only=True,
                camera="Observer view at recorded camera centers. Fog removed. HUD and zoom may differ.",
                start_trimmed=first > start_loop, end_trimmed=last < end_loop, actual_game_render=True)
