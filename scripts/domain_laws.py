"""Check the SC2 launchers and coaching boundaries without importing candidate code."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ".dev/domain-laws-profile.json"
MANIFEST = "python_strategy_science/acceptance_manifest.json"
SHADOW = "static/v111-python-shadow.js"
INVARIANTS = "python_strategy_science/invariants.py"
LAWS = ("SC2/LOOPBACK", "SC2/OFFLINE", "SC2/REPLAY", "SC2/AUTHORITY", "SC2/EVIDENCE")
HOOKS = (".githooks/pre-commit", ".githooks/pre-push", ".githooks/run-laws")
CONTROLS = (
    PROFILE, *HOOKS, ".gitattributes", "scripts/domain_laws.py", "tests/test_domain_laws.py",
    ".github/workflows/domain-laws.yml", ".github/workflows/control-integrity.yml",
)
FILES = (*CONTROLS, "app.py", "desktop_app.py", MANIFEST, SHADOW, INVARIANTS)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


def read_snapshot(tree=None):
    if tree is None:
        paths = {name: ROOT / name for name in FILES}
        for name, path in paths.items():
            if path.resolve(strict=True) != path or not path.is_file():
                raise ValueError(f"invalid local file {name}")
        return {name: path.read_bytes() for name, path in paths.items()}

    files = {}
    for row in git("ls-tree", "-z", tree, "--", *FILES).split(b"\0"):
        if not row:
            continue
        meta, path = row.split(b"\t", 1)
        name = path.decode()
        mode, kind, oid = meta.split()
        expected = b"100755" if name in HOOKS else b"100644"
        if kind != b"blob" or mode != expected or name not in FILES:
            raise ValueError(f"invalid mode or target for {name}")
        files[name] = git("cat-file", "blob", oid.decode())
    if files.keys() != set(FILES):
        raise ValueError(f"missing files {sorted(set(FILES) - files.keys())}")
    return files


def calls(tree, name):
    return [node for node in ast.walk(tree)
            if isinstance(node, ast.Call) and ast.unparse(node.func) == name]


def keywords(call):
    return {kw.arg: ast.unparse(kw.value) for kw in call.keywords}


def loopback(app, desktop):
    runs = calls(app, "app.run")
    servers = calls(desktop, "create_server")
    if len(runs) != 1 or len(servers) != 1:
        return False
    flask, server = keywords(runs[0]), keywords(servers[0])
    if runs[0].args or flask.get("host") != "'127.0.0.1'" or flask.get("debug") != "False":
        return False
    if (None in flask or set(server) - {"host", "port", "threads", "sockets"}
            or len(servers[0].args) != 1 or ast.unparse(servers[0].args[0]) != "app"):
        return False
    binds = [node for node in ast.walk(desktop) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and node.func.attr == "bind"]
    for bind in binds:
        if len(bind.args) != 1 or not isinstance(bind.args[0], ast.Tuple):
            return False
        pair = bind.args[0].elts
        if len(pair) != 2 or ast.unparse(pair[0]) != "'127.0.0.1'":
            return False
    if "sockets" in server:
        return ("host" not in server and server["sockets"] == "[listener]"
                and len(binds) == 1 and ast.unparse(binds[0].func) == "listener.bind"
                and binds[0].lineno < servers[0].lineno)
    return server.get("host") == "'127.0.0.1'"


def validate(files):
    errors = []
    profile = json.loads(files[PROFILE])
    if (profile.get("repository") != "TOTALLYMAJOR/SC2-Master-Coach"
            or profile.get("schema") != 1 or tuple(profile["laws"]) != LAWS):
        errors.append("SC2/PROFILE unexpected repository or laws")
    app = ast.parse(files["app.py"])
    if not loopback(app, ast.parse(files["desktop_app.py"])):
        errors.append("SC2/LOOPBACK review Flask and desktop listeners")

    def assignments(name):
        return [n.value for n in ast.walk(app) if isinstance(n, ast.Assign)
                and any(ast.unparse(t) == name for t in n.targets)]

    policies = assignments("response.headers['Content-Security-Policy']")
    offline = assignments("app.config['OFFLINE_ONLY']")
    if (len(offline) != 1 or ast.unparse(offline[0]) != "True" or len(policies) != 1
            or not isinstance(policies[0], ast.Constant)
            or [p.split() for p in policies[0].value.split(";")
                if p.strip().lower().startswith("connect-src")] != [["connect-src", "'self'"]]):
        errors.append("SC2/OFFLINE require offline mode and self-only browser connections")

    limits = assignments("MAX_REPLAY_BYTES")
    request_caps = assignments("app.config['MAX_CONTENT_LENGTH']")
    guards = [n for n in ast.walk(app) if isinstance(n, ast.If)
              and ast.unparse(n.test) == "path.stat().st_size > MAX_REPLAY_BYTES"
              and isinstance(n.body[0], ast.Return) and isinstance(n.body[0].value, ast.Tuple)
              and ast.unparse(n.body[0].value.elts[-1]) == "413"]
    saves = calls(app, "upload.save")
    analyzes = [call for call in calls(app, "_analyze_replay_path") if ast.unparse(call) == "_analyze_replay_path(path)"]
    if (len(limits) != 1 or ast.unparse(limits[0]) not in {"40 * 1024 * 1024", "41943040"}
            or len(request_caps) != 1 or ast.unparse(request_caps[0]) != "MAX_REPLAY_BYTES"
            or len(guards) != 1 or len(saves) != 1 or len(analyzes) != 1
            or not saves[0].lineno < guards[0].lineno < analyzes[0].lineno):
        errors.append("SC2/REPLAY require 40 MiB cap and rejection of oversized files")

    manifest = json.loads(files[MANIFEST])
    shadow = files[SHADOW].decode("utf-8")
    if (manifest.get("state_authority") != "strategic_os"
            or "may_influence_live_surface" not in shadow
            or re.search(r"\bE\s*(?:\??\.\s*|\[\s*['\x22])(?:reportEvidence|selectVariant|configure)\b", shadow)):
        errors.append("SC2/AUTHORITY keep Python shadow read-only and Strategic OS authoritative")
    validation = [n for n in ast.parse(files[INVARIANTS]).body if isinstance(n, ast.FunctionDef)
                  and n.name == "validate_advisory_output"]
    if (manifest.get("live_contract") != dict(max_questions=1, max_actions=1, max_reasons=1,
                                             max_future_windows=3, permanent_live_panels=0)
            or len(validation) != 1
            or not any(ast.unparse(n) == "missing = sorted(referenced - set(evidence_index))"
                       for n in validation[0].body)
            or not any(isinstance(n, ast.If) and ast.unparse(n.test) == "missing"
                       and isinstance(n.body[0], ast.Raise) and calls(n.body[0], "ContractViolation")
                       for n in validation[0].body)):
        errors.append("SC2/EVIDENCE require unknown-evidence rejection and live decision limits")
    return errors


def control_objects(response):
    """Read only GitHub tree metadata. Never interpret the proposed code."""
    if response.get("truncated") is not False:
        raise ValueError("incomplete GitHub tree")
    objects = {}
    for item in response["tree"]:
        name = item["path"]
        if name not in CONTROLS and not name.startswith((".githooks/", ".github/workflows/")):
            continue
        if name in objects or item["type"] != "blob" or item["mode"] not in {"100755", "100644"}:
            raise ValueError("invalid control object")
        objects[name] = (item["mode"], item["sha"])
    if not set(CONTROLS).issubset(objects):
        raise ValueError("missing required controls")
    return objects


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true")
    mode.add_argument("--revision", help="full commit or tag object ID")
    mode.add_argument("--compare-controls", nargs=2, type=Path, metavar=("BASE", "HEAD"))
    args = parser.parse_args()
    if args.compare_controls:
        base, proposed = (control_objects(json.loads(p.read_bytes())) for p in args.compare_controls)
        if proposed != base:
            raise ValueError("proposed controls differ from the protected base")
        print("SC2 control objects match the protected base")
        return 0
    tree = None
    if args.staged:
        tree = git("write-tree").decode().strip()
    elif args.revision:
        if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", args.revision):
            raise ValueError("expected a full object ID")
        tree = git("rev-parse", "--verify", args.revision + "^{commit}").decode().strip()
    files = read_snapshot(tree)
    if tree:
        # After initial enrollment the working copy cannot ratify its own controls.
        if (subprocess.run(["git", "--no-replace-objects", "rev-parse", "--quiet", "--verify", "HEAD"],
                           cwd=ROOT, stdout=subprocess.DEVNULL).returncode == 0
                and git("ls-tree", "HEAD", "--", PROFILE)
                and git("ls-tree", "-z", "HEAD", "--", *CONTROLS)
                != git("ls-tree", "-z", tree, "--", *CONTROLS)):
            raise ValueError("control differs from enrolled HEAD")
        for name in CONTROLS:
            path = ROOT / name
            if path.resolve(strict=True) != path or files[name] != path.read_bytes():
                raise ValueError(f"control differs from checkout: {name}")
    errors = validate(files)
    if errors:
        print(*errors, sep="\n", file=sys.stderr)
        return 1
    print("SC2 contracts passed", tree or "working files", *LAWS)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError, SyntaxError, ValueError, KeyError,
            TypeError, AttributeError, IndexError) as error:
        sys.exit(f"SC2 check unavailable: {error}")
