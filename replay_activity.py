"""Optional, read-only action counts for the selected replay player."""

from hashlib import sha256
from io import BytesIO
import bz2
import zlib


# UpdateTarget events adjust an existing order. Camera and command-manager
# events are also excluded, even when sc2reader makes them command subclasses.
_ACTIONS = {
    "BasicCommandEvent", "TargetPointCommandEvent", "TargetUnitCommandEvent",
    "DataCommandEvent", "SelectionEvent", "GetControlGroupEvent",
    "AddToControlGroupEvent", "SetControlGroupEvent", "DeleteControlGroupEvent",
}
_HEADER_LIMIT = 64 * 1024
_MAX_ACTIONS = 100_000


def read_replay_member(archive, name: str, limit: int) -> bytes:
    """Bound packed and expanded data. Only SC2's single-unit form is supported."""
    import mpyq

    entry = archive.get_hash_table_entry(name)
    if entry is None:
        return b""
    block = archive.block_table[entry.block_table_index]
    single = mpyq.MPQ_FILE_EXISTS | mpyq.MPQ_FILE_SINGLE_UNIT
    if (block.flags not in (single, single | mpyq.MPQ_FILE_COMPRESS)
            or not 0 < block.archived_size <= block.size <= limit):
        raise ValueError("Unsupported replay member.")
    archive.file.seek(archive.header["offset"] + block.offset)
    data = b"".join(archive.file.read(min(left, _HEADER_LIMIT))
                    for left in range(block.archived_size, 0, -_HEADER_LIMIT))
    if len(data) != block.archived_size:
        raise ValueError("Truncated replay member.")
    if block.archived_size < block.size:
        if not block.flags & mpyq.MPQ_FILE_COMPRESS or data[0] not in (2, 16):
            raise ValueError("Unsupported replay compression.")
        decoder = bz2.BZ2Decompressor() if data[0] == 16 else zlib.decompressobj()
        data = decoder.decompress(data[1:], block.size + 1)
        if not decoder.eof or decoder.unused_data or len(data) != block.size:
            raise ValueError("Invalid replay member size.")
    return data


def _parse(data):
    from sc2reader.resources import Replay

    class ReplayStream(BytesIO):
        def read(self, size=-1):
            # sc2reader hashes the already size-checked bytes with read().
            # mpyq's header and directory reads specify a length.
            if size > _HEADER_LIMIT:
                raise ValueError("Oversized replay directory.")
            return super().read(size)

    class ActivityReplay(Replay):
        # Preserve sc2reader's player/event resolution. Replace its generic MPQ
        # decompressor, which accepts an unbounded output size.
        def _read_data(self, data_file, reader):
            limit = (4 * 1024 * 1024 if data_file in ("replay.game.events", "replay.tracker.events")
                     else 512 * 1024)
            raw = read_replay_member(self.archive, data_file, limit)
            if raw:
                self.raw_data[data_file] = reader(raw, self)

    return ActivityReplay(ReplayStream(data), load_level=4, load_map=False, debug=False)


def replay_activity(data: bytes | None, analysis: dict, pid: str, moment: dict | None) -> dict | None:
    """Return exact simulation loops only. Missing or ambiguous evidence stays unknown."""
    if not data or not isinstance(pid, str) or not pid or not moment:
        return None
    source = analysis.get("source") or {}
    digest = source.get("digest_sha256")
    if (source.get("evidence_class") != "observed_replay"
            or pid not in analysis.get("analysis_by_player", {})
            or sha256(data).hexdigest() != digest):
        return None
    roster = [p for p in analysis.get("players", []) if isinstance(p, dict) and str(p.get("pid")) == pid]
    if len(roster) != 1 or type(roster[0].get("pid")) is not int or roster[0]["pid"] <= 0:
        return None
    player_id = roster[0]["pid"]
    meta = analysis.get("replay") or {}
    rate, start, stop = (moment.get(k) for k in ("loops_per_second", "start_loop", "end_loop"))
    if (rate not in (16, 22.4) or type(start) is not int or type(stop) is not int
            or type(meta.get("duration_seconds")) is not int or not 0 < meta["duration_seconds"] <= 28800):
        return None
    try:
        replay = _parse(data)
    except Exception:
        # Unsupported or incomplete optional streams cannot prevent review.
        return None
    frames = replay.frames
    if (replay.plugin_failures or type(frames) is not int or not 0 <= start < stop <= frames
            or type(replay.build) is not int or replay.build != meta.get("build")
            or rate != (22.4 if replay.build >= 34784 else 16)
            or replay.game_length.seconds != meta.get("duration_seconds")
            or int(frames / rate) != meta.get("duration_seconds")
            or meta.get("tracker_duration_seconds", frames // 16) != frames // 16):
        return None

    players = [p for p in replay.players if p.pid == player_id]
    if len(players) != 1:
        return None
    player = players[0]
    uid = getattr(player, "uid", None)
    if (type(player.pid) is not int or type(uid) is not int or uid < 0
            or any(p is not player and getattr(p, "uid", None) == uid for p in replay.players)
            or not player.is_human or player.is_observer or player.play_race != roster[0].get("race")):
        return None
    # Modern game events use a client ID, while tracker events use player IDs.
    setup = [e for e in replay.tracker_events if e.name == "PlayerSetupEvent"
             and (e.pid == player_id or e.uid == uid)]
    if (len(setup) != 1 or type(setup[0].pid) is not int or type(setup[0].uid) is not int
            or setup[0].pid != player_id or setup[0].uid != uid or setup[0].frame != 0):
        return None

    actions, end = [], frames
    for event in replay.game_events:
        if event.name == "HijackReplayGameEvent":
            return None
        if event.name not in _ACTIONS and event.name != "PlayerLeaveEvent":
            continue
        actor = getattr(event, "player", None)
        if event.pid != uid and getattr(actor, "pid", None) != player_id:
            continue
        frame = event.frame
        if (actor is not player or type(event.pid) is not int or event.pid != uid
                or type(frame) is not int or not 0 <= frame <= end
                or type(event.second) is not int or event.second != frame // 16
                or (actions and frame < actions[-1])):
            return None
        if event.name == "PlayerLeaveEvent":
            end = frame
        elif len(actions) >= _MAX_ACTIONS:
            return None
        else:
            actions.append(frame)
    if not actions:
        return None
    return {"player_id": pid, "digest_sha256": digest, "loops_per_second": rate,
            "end_loop": end, "action_loops": actions}
