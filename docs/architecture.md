# Architecture

## Layers
- `core`: typed device, interface, observation, relationship and snapshot models; no Qt dependency.
- `discovery`: OS adapters for interfaces, routes, neighbours and DNS; optional Nmap subprocess with XML parser.
- `integrations`: manual FDB/LLDP imports first, later authenticated read-only SNMP and vendor adapters.
- `topology`: evidence correlation, graph projection, ambiguity and confidence.
- `diagnostics`: deterministic rules and suggested next tests.
- `storage`: SQLite repository, schema migrations and snapshots.
- `ui`: PySide6 views, controllers, worker threads, cancellation and progress.

```mermaid
flowchart TD
 UI[PySide6 UI] --> C[Controller]
 C --> D[Discovery adapters]
 C --> I[Switch imports]
 D --> E[Evidence store]
 I --> E
 E --> S[(SQLite)]
 E --> T[Topology engine]
 E --> R[Diagnostic rules]
 T --> UI
 R --> UI
 S --> P[Reports and snapshots]
```

## MVP flow
Select authorised scope → inspect local configuration → explicitly start discovery → normalise observations → correlate inventory → import switch forwarding table → inspect port paths → save baseline. Never silently scan other subnets. Show sources and timestamps alongside findings.

## Technology
Python 3.12+, PySide6, pytest, ruff, standard library SQLite and subprocess; psutil for local interfaces. Consider NetworkX for graph algorithms only as needed. Nmap optional external dependency. SNMP and PDF exports deferred. Windows/macOS first; Linux best effort.

## Safety
No automatic privilege escalation, device writes or credential guessing. Explicit target confirmation, cancellation, timeouts and bounded scan scope. Local storage by default; redact exports and keep real network data out of Git.

## Application shell

The `net_archeologist.ui` package provides the PySide6 workbench. The `net_archeologist.demo` module holds Qt-independent synthetic data. Discovery replays progress on a cancellable worker. See [ADR 0002](decisions/0002-qt-workbench-shell.md) and the [installation and launch steps](../README.md#run-the-workbench).

## Local interface inventory

Discovery reads local interface addresses and operational state through psutil on a worker thread after the operator requests it. See [ADR 0003](decisions/0003-local-interface-inventory.md).

## Local route inventory

Discovery reads active IPv4 and IPv6 routing tables after the operator selects **Read local routes**. See [ADR 0004](decisions/0004-local-route-inventory.md).
