"""Offline tests of the same program and hooks used by contributors."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import domain_laws as laws


class Contracts(unittest.TestCase):
    def setUp(self):
        self.files = laws.read_snapshot()
        self.assertEqual(laws.validate(self.files), [])

    def reject(self, path, original, replacement, code):
        self.assertIn(original, self.files[path])
        changed = self.files[path].replace(original, replacement)
        errors = laws.validate({**self.files, path: changed})
        self.assertTrue(any(error.startswith(code) for error in errors), errors)

    def test_listeners(self):
        for name in ("app.py", "desktop_app.py"):
            self.reject(name, b"127.0.0.1", b"0.0.0.0", "SC2/LOOPBACK")
        self.reject("app.py", b"debug=False", b"debug=True", "SC2/LOOPBACK")

    def test_offline(self):
        self.reject("app.py", b'["OFFLINE_ONLY"] = True', b'["OFFLINE_ONLY"] = False', "SC2/OFFLINE")
        self.reject("app.py", b"connect-src 'self'", b"connect-src *", "SC2/OFFLINE")

    def test_replay(self):
        self.reject("app.py", b"40 * 1024 * 1024", b"400 * 1024 * 1024", "SC2/REPLAY")
        self.reject("app.py", b"path.stat().st_size >", b"path.stat().st_size <", "SC2/REPLAY")

    def test_authority_and_evidence(self):
        self.reject(laws.MANIFEST, b"strategic_os", b"python", "SC2/AUTHORITY")
        self.reject(laws.SHADOW, b"may_influence_live_surface", b"E.reportEvidence()", "SC2/AUTHORITY")
        self.reject(laws.INVARIANTS, b"if missing:", b"if False:", "SC2/EVIDENCE")
        self.reject(laws.PROFILE, b"SC2/EVIDENCE", b"SC2/OTHER", "SC2/PROFILE")

    def test_base_comparison_rejects_tampering_and_incomplete_trees(self):
        tree = [dict(path=p, type="blob", mode="100755" if p in laws.HOOKS else "100644",
                     sha="a" * 40) for p in laws.CONTROLS]
        snapshot = dict(tree=tree, truncated=False)
        original = laws.control_objects(snapshot)
        self.assertEqual(original, laws.control_objects(dict(snapshot, tree=tree[::-1])))
        with self.assertRaises(ValueError):
            laws.control_objects(dict(snapshot, truncated=True))
        with self.assertRaises(ValueError):
            laws.control_objects(dict(snapshot, tree=tree[1:]))
        with self.assertRaises(ValueError):
            laws.control_objects(dict(snapshot, tree=tree + [tree[0]]))
        for field, value in (("sha", "b" * 40), ("mode", "100755")):
            altered = [dict(tree[0], **{field: value}), *tree[1:]]
            self.assertNotEqual(original, laws.control_objects(dict(snapshot, tree=altered)))


class HookTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        # CI and callers may provide Git environment variables for a different index.
        self.env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        # The Windows sandbox and Git may see different owners for the new directory.
        self.env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="safe.directory",
                        GIT_CONFIG_VALUE_0=self.repo.resolve().as_posix())
        for name in laws.FILES:
            dest = self.repo / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(laws.ROOT / name, dest)
            if name in laws.HOOKS:
                dest.chmod(0o755)
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "core.hooksPath", ".githooks")
        self.git("add", "--", *laws.FILES)
        self.git("update-index", "--chmod=+x", "--", *laws.HOOKS)

    def run_cmd(self, *args, stdin="", reject=None):
        result = subprocess.run(args, env=self.env, cwd=self.repo, input=stdin,
                                capture_output=True, text=True, timeout=40)
        if reject:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(reject, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def git(self, *args, **kwargs):
        return self.run_cmd("git", *args, **kwargs)

    def test_pre_commit_uses_index_and_pre_push_uses_each_tip(self):
        launcher = self.repo / "app.py"
        valid = launcher.read_bytes()
        self.git("hook", "run", "pre-commit")
        good = self.git("write-tree")
        launcher.write_bytes(valid.replace(b"debug=False", b"debug=True"))
        self.git("add", "app.py")
        bad = self.git("write-tree")
        launcher.write_bytes(valid)
        self.git("hook", "run", "pre-commit", reject="SC2/LOOPBACK")
        self.git("add", "app.py")
        self.git("hook", "run", "pre-commit")
        self.assertEqual(self.git("write-tree"), good)

        # Synthetic objects only, no repository ref or remote is updated.
        def make_commit(tree):
            return self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                            "commit-tree", tree, "-m", "test snapshot")

        good_id, bad_id = make_commit(good), make_commit(bad)
        push_input = self.repo / "refs.txt"
        def push(oids, **kwargs):
            lines = [f"refs/heads/t{i} {oid} refs/heads/t{i} {'0' * 40}\n"
                     for i, oid in enumerate(oids)]
            push_input.write_text("".join(lines), encoding="ascii", newline="\n")
            self.git("hook", "run", "--to-stdin=refs.txt", "pre-push", **kwargs)

        push([good_id, bad_id], reject="SC2/LOOPBACK")
        push([good_id])

    def test_missing_or_changed_controls_rejected(self):
        path = self.repo / laws.PROFILE
        original = path.read_bytes()
        path.write_bytes(original + b" ")
        self.git("hook", "run", "pre-commit", reject="control differs")
        path.write_bytes(original)
        self.git("rm", "-q", "--cached", "--", laws.PROFILE)
        self.git("hook", "run", "pre-commit", reject="missing files")

    def test_wrong_mode_rejected(self):
        self.git("update-index", "--chmod=-x", "--", laws.HOOKS[0])
        self.git("hook", "run", "pre-commit", reject="invalid mode")


if __name__ == "__main__":
    unittest.main(verbosity=2)
