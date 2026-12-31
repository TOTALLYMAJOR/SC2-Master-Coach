"""Make or rehearse a manual backup while SC2 Master Coach is closed."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import re
import shutil
import stat
from tempfile import TemporaryDirectory


ROOTS = ("replays", "application")
MANIFEST = "backup-manifest.json"


def _kind(path):
    metadata = path.lstat()
    if getattr(metadata, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("Backup cannot read a reparse point or link.")
    if stat.S_ISDIR(metadata.st_mode):
        return "directory"
    if stat.S_ISREG(metadata.st_mode):
        return "file"
    raise ValueError("Backup accepts only regular files and directories.")


def _inventory(root):
    if _kind(root) != "directory":
        raise ValueError("Each source must be a directory.")
    entries = {}
    for child in sorted(root.iterdir()):
        if _kind(child) == "directory":
            entries[f"{child.name}/"] = None
            entries.update({f"{child.name}/{name}": value for name, value in _inventory(child).items()})
        else:
            with child.open("rb") as stream:
                entries[child.name] = file_digest(stream, "sha256").hexdigest()
    return entries


def _source(path):
    path = Path(path).absolute()
    if path.drive.startswith("\\\\"):
        raise ValueError("Backup requires local folders.")
    for part in (*reversed(path.parents), path):
        if _kind(part) != "directory":
            raise ValueError("Backup paths must use direct directories.")
    return path.resolve(strict=True)


def _copy_tree(source, target):
    target.mkdir()
    for child in source.iterdir():
        if _kind(child) == "directory":
            _copy_tree(child, target / child.name)
        else:
            shutil.copyfile(child, target / child.name, follow_symlinks=False)


def _copy(sources, destination, expected=None):
    destination = Path(destination).absolute()
    destination = _source(destination.parent) / destination.name
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Choose a new destination folder.")
    for source in sources.values():
        if destination.is_relative_to(source) or source.is_relative_to(destination):
            raise ValueError("Choose a destination outside the source folders.")

    inventory = {label: _inventory(path) for label, path in sources.items()}
    manifest = {"version": 1, "roots": inventory}
    if expected is not None and manifest != expected:
        raise ValueError("Backup contents do not match the manifest.")

    with TemporaryDirectory(prefix=".sc2-backup-", dir=destination.parent) as scratch:
        staged = Path(scratch) / "snapshot"
        staged.mkdir()
        for label, source in sources.items():
            _copy_tree(source, staged / label)
        for label, source in sources.items():
            if _inventory(staged / label) != inventory[label] or _inventory(source) != inventory[label]:
                raise ValueError("Source changed during the copy. Close the app and retry.")
        (staged / MANIFEST).write_text(json.dumps(manifest, sort_keys=True) + "\n", encoding="utf-8")
        if destination.exists() or destination.is_symlink():
            raise FileExistsError("Choose a new destination folder.")
        staged.rename(destination)
    return destination


def create_backup(replays, application, destination):
    sources = {"replays": _source(replays), "application": _source(application)}
    replay_root, application_root = sources.values()
    if replay_root.is_relative_to(application_root) or application_root.is_relative_to(replay_root):
        raise ValueError("Replay and application roots must be separate.")
    return _copy(sources, destination)


def _read_backup(backup):
    backup = _source(backup)
    manifest = backup / MANIFEST
    if _kind(manifest) != "file" or {entry.name for entry in backup.iterdir()} != {*ROOTS, MANIFEST}:
        raise ValueError("The backup layout is invalid.")
    expected = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(expected, dict):
        raise ValueError("The backup manifest is invalid.")
    return backup, expected


def rehearse_restore(backup, destination):
    backup, expected = _read_backup(backup)
    if Path(destination).resolve().is_relative_to(backup):
        raise ValueError("Restore outside the backup folder.")
    return _copy({label: _source(backup / label) for label in ROOTS}, destination, expected)


def delete_replay_case(replays, case_id, backup):
    if not re.fullmatch(r"[a-f0-9]{16}", case_id):
        raise ValueError("Use the exact 16-character case ID shown on the replay report.")
    workspace = _source(replays)
    backup, manifest = _read_backup(backup)
    if backup.is_relative_to(workspace) or workspace.is_relative_to(backup):
        raise ValueError("The backup and active workspace must be separate.")

    roots = manifest.get("roots")
    indexed = roots.get("replays") if isinstance(roots, dict) else None
    if manifest.get("version") != 1 or not isinstance(indexed, dict):
        raise ValueError("The backup manifest is invalid.")
    prefix = f"{case_id}/"
    expected = {name[len(prefix):]: digest for name, digest in indexed.items() if name.startswith(prefix) and name != prefix}
    replay_digest = expected.get("replay.SC2Replay")
    if not isinstance(replay_digest, str) or not replay_digest.startswith(case_id):
        raise ValueError("The backup does not contain this content-addressed replay.")
    if _inventory(_source(backup / "replays" / case_id)) != expected:
        raise ValueError("The backed-up case does not match its manifest.")

    active = workspace / case_id
    pending = workspace / f".delete-{case_id}"
    if pending.exists() or pending.is_symlink():
        remaining = _inventory(pending)
        if any(name not in expected or expected[name] != digest for name, digest in remaining.items()):
            raise ValueError("Pending removal contains data outside the verified case.")
    else:
        if _inventory(active) != expected:
            raise ValueError("The active case changed. Make a fresh backup before deleting it.")
        active.rename(pending)
    shutil.rmtree(pending)
    return active.exists()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operations = parser.add_subparsers(dest="operation", required=True)
    create = operations.add_parser("create")
    create.add_argument("replays")
    create.add_argument("application")
    create.add_argument("destination")
    restore = operations.add_parser("rehearse-restore")
    restore.add_argument("backup")
    restore.add_argument("destination")
    delete = operations.add_parser("delete-case")
    delete.add_argument("replays")
    delete.add_argument("case_id")
    delete.add_argument("backup")
    args = parser.parse_args()
    try:
        if args.operation == "create":
            create_backup(args.replays, args.application, args.destination)
        elif args.operation == "rehearse-restore":
            rehearse_restore(args.backup, args.destination)
        else:
            active_remains = delete_replay_case(args.replays, args.case_id, args.backup)
    except OSError as error:
        parser.exit(1, f"Backup operation failed ({type(error).__name__}). Check folder access and choose a new destination.\n")
    except ValueError as error:
        parser.exit(1, f"Backup operation failed. {error}\n")
    if args.operation == "delete-case":
        print("Pending removal finished. The re-imported case remains active." if active_remains
              else "The verified library copy was removed. The backup was retained.")
    else:
        print("Verified snapshot written to the requested folder.")


if __name__ == "__main__":
    main()
