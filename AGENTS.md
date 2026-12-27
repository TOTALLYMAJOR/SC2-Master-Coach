# SC2 Master Coach

## SC2 engineering checks

The [Domain Laws profile](.dev/domain-laws-profile.json) defines the local
contracts. Keep Flask and Waitress on loopback, keep offline connections local,
bound replay uploads, and preserve Strategic OS authority and evidence limits.
Python coaching remains advisory.

Run `python -I -B scripts/domain_laws.py` and
`python -I -B tests/test_domain_laws.py` with Python 3.10 or newer and Git
with `git hook run --to-stdin` support. Run
`python -m pytest -q tests/test_python_strategy_science_architecture.py tests/test_v111_python_shadow.py`
for behavioral evidence. Where present, run `python scripts/check_project_state.py`.

Review the tracked hooks and existing hook configuration before activating
`.githooks` for this checkout. Preserve existing guards. Pre-commit validates
the Git index. Pre-push checks each non-deletion ref tip. Use
`python -I -B scripts/domain_laws.py --staged` to diagnose the index or
`--revision` with the full outgoing SHA. These checks cover the named entry
points and contracts. They do not prove that arbitrary code is safe.

For main, require the GitHub Actions check `SC2 Domain Laws` and the
`SC2 control integrity` status once its base workflow is installed and proven.
A proposal changing guarded workflows, hooks, checker, profile, attributes or
tests requires separate owner review and requalification. Never use a passing
candidate to certify its own replacement controls. Local specialist matches
are diagnostic and need independent authorization. An unrecognized checkout
must stay blocked for protected operations.
