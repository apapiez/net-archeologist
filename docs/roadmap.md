# Roadmap

## v0.1.0 — Discovery Workbench

### 1. Bootstrap Python project
Set up src package, pyproject, dependency groups and CI.

Acceptance: Editable install works on Windows/macOS; pytest and ruff run; no real network data in repository.

### 2. Create PySide6 application shell
Build main window and discovery, inventory, switch ports and diagnostics views.

Acceptance: App launches; navigation works; long tasks use workers and cancellation; smoke test uses offscreen Qt.

### 3. Discover local network interfaces
Create platform adapters for interface addresses and masks.

Acceptance: Handles multiple interfaces, IPv4/IPv6 and disconnected interfaces; fixture tests on Windows/macOS.

### 4. Discover IPv4 and IPv6 routes
Collect default gateways and route/interface metrics.

Acceptance: Preserves multiple routes and scope IDs; reports missing routes; parser fixture tests.

### 5. Collect neighbour/ARP tables
Parse native Windows/macOS neighbour output.

Acceptance: Normalises MACs and addresses; handles incomplete entries and scope; no invented mappings.

### 6. Implement Nmap discovery and XML parsing
Explicitly scoped host discovery with optional Nmap dependency.

Acceptance: Validates CIDR, user confirms scope, no shell execution or elevation; timeout/cancel; XML fixture tests and missing-tool error.

### 7. Implement device inventory and correlation
Correlate observations into devices and address bindings.

Acceptance: Conflicting mappings retained; evidence and timestamps visible; synthetic tests cover randomised MACs.

### 8. Import managed switch MAC tables
Support pasted tabular FDB data with switch identity and VLAN.

Acceptance: Preview and validate rows; malformed rows reported; reachability edges retain provenance; tests for multiple ports/VLANs.

### 9. Interactive switch port view
Show learned MACs and correlated devices by port.

Acceptance: Selectable ports, VLAN and evidence shown; unknown not labelled inactive; physical confirmation separate.

### 10. Implement SQLite persistence
Persist observations, derived records and snapshots locally.

Acceptance: Versioned migrations; transactional writes; restart retains data; temporary database tests.

### 11. Implement rule-based diagnostics
Identify gateway, DNS and topology anomalies with actionable next checks.

Acceptance: Rules explain evidence and uncertainty; no automatic remediation; tests for conflicting or missing data.

### 12. Save and compare network snapshots
Compare known-good and current observations.

Acceptance: Scope-aware diff distinguishes changed, missing and unknown; timestamps visible; synthetic regression tests.

## Later milestones
- v0.2: authenticated read-only switch adapters and LLDP.
- v0.3: interactive topology, confidence and physical annotations.
- v0.4: guided emergency diagnostics and baseline comparison improvements.
- v0.5: printable documentation and redacted exports.
- Optional later: opt-in LLM analysis with explicit data review.
