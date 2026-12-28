from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "windows-release.yml"


def test_v113_dev_ci_builds_without_publishing_and_marks_only_after_artifacts():
    text = WORKFLOW.read_text(encoding="utf-8")
    build, writes = text.split("\n  mark-validated:\n")
    marker, publish = writes.split("\n  publish-windows:\n")

    assert "- v1.13-dev" in build
    assert "- name: Upload Windows artifacts" in build
    assert "contents: write" not in build
    assert "git push" not in build
    assert "needs: build-windows" in marker
    assert "if: github.event_name == 'push' && github.ref == 'refs/heads/v1.13-dev' && !github.event.deleted\n" in marker
    assert 'git push origin "HEAD:refs/heads/v1.13-ci-green" --force' in marker

    assert "needs: build-windows" in publish
    assert "if: github.event_name == 'push' && startsWith(github.ref, 'refs/tags/v') && !github.event.deleted\n" in publish
    assert "name: SC2-Master-Coach-Windows" in publish
    assert text.count("gh release ") == 1
    assert 'gh release create "$GITHUB_REF_NAME" --verify-tag' in publish
    assert "--clobber" not in text
    assert "--draft" in publish
    assert "Publish or refresh current version from main" not in text
    assert "gh release upload" not in text


def test_next_release_versions_are_consistent():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    installer = (ROOT / "installer" / "sc2-master-coach.nsi").read_text(encoding="utf-8")
    assert 'CURRENT_VERSION = "1.14.0"' in app
    assert '!define VERSION "1.14.0"' in installer
    assert 'VIProductVersion "1.14.0.0"' in installer
