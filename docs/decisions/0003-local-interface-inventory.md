# ADR 0003 — Local interface inventory

Status: accepted for v0.1.0.

## Context

Discovery needs a view of the local computer's adapters, including adapters with no IP address and adapters that the OS reports as down.

## Decision

Use psutil's local interface address and statistics APIs on macOS and Windows. Combine both tables by interface name to retain entries reported by either call. Preserve IPv6 zone identifiers, derive prefixes from contiguous masks, and display missing state or prefixes as unknown. Keep the collector independent of Qt and collect only when the operator selects **Read local interfaces**.

## Consequences

Collection runs on a worker thread and the inventory stays in memory with its UTC collection time. The address and state calls are separate OS reads, so adapters that change during collection may appear in just one table. OS operational state describes the local interface and cannot establish reachability to another host.
