# Agent instructions

- Python 3.12+, PySide6, src layout. Keep core models, parsers and inference independent of Qt.
- Read-only infrastructure interaction. Explicit operator approval and scope for active scans; no automatic elevation, credential guessing or device configuration changes.
- Offline-first; no telemetry or external LLM calls by default. Never commit real scans, credentials, internal hostnames or production topology. Synthetic fixtures only.
- Store timestamped evidence and provenance. Distinguish observed reachability, inferred topology and physically confirmed links. Preserve conflicts and stale observations.
- Use subprocess argv lists, shell=False, validated targets, timeouts, bounded output and cancellation. Run blocking tasks off the Qt UI thread.
- SQLite with versioned migrations; local data outside repository. Never log secrets.
- Test parsers and inference with mocked commands and synthetic fixtures. No live scans in CI. Target Windows and macOS.
- Small feature branches and PRs; update docs and record architecture decisions. Report tests actually run.
