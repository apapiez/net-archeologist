# ADR 0002 — Qt workbench shell

Status: accepted for v0.1.0.

## Context

The initial desktop shell needs navigation and an exercise for background task cancellation before local discovery adapters are available.

## Decision

Use a PySide6 main window with a navigation list and stacked views. Keep sample data in a Python module independent of Qt. Replay synthetic progress on a QThread, deliver progress to the UI through Qt signals, and use interruption requests for cancellation. The replay checks for interruption every 50 ms and the window waits for the worker to exit on close.

## Consequences

The eight views are available offline. Offscreen tests exercise navigation, cancellation, replay completion, and worker shutdown. Live discovery and persistence will be added in later milestones.
