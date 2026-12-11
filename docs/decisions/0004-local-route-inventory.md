# ADR 0004 — Local route inventory

Status: accepted for v0.1.0.

Discovery reads numeric macOS route tables with `netstat` and the Windows active route and IP interface tables with the local NetTCPIP cmdlets. The commands use fixed arguments, run on a worker thread, and have an output limit, timeout and cancellation. No destination is contacted.

Each route keeps its destination, next hop, interface and supplied scope identifiers. Windows route and interface metrics are shown separately and joined by address family and interface index. macOS netstat does not provide these metrics. An empty table, a family without a default route, and a failed read each have distinct status text.

The snapshot stays in memory with its source and UTC collection time. The OS may change its configuration between table reads. Route entries describe local configuration and do not establish reachability.
