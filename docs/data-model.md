# Evidence model

| Entity | Fields |
|---|---|
| Device | id, display_name, roles, notes |
| Interface | id, device_id, MAC, interface_name |
| Observation | id, source, collected_at UTC, scope, payload, parser_version |
| AddressBinding | interface_id, IP, scope, evidence_ids, last_seen |
| Relationship | subject, predicate, object, evidence_ids, confidence, status |
| SwitchPort | switch_id, port_id, VLAN, link state, notes |
| Snapshot | id, created_at, observation_ids, label |

MAC addresses are interface identifiers, not guaranteed global device identities. Preserve multiple interfaces, address changes, randomised MACs, VLAN and interface scope. Do not silently merge conflicts. Raw evidence remains immutable; derived records can be recomputed. Confidence is categorical (low/medium/high), separate from verification status (observed/inferred/physically_confirmed/stale).

Synthetic example: a forwarding table observes MAC `02:00:00:00:00:01` on switch A port 7 VLAN 1; an ARP observation maps it to `192.0.2.10`. Derive `reachable_via` port 7, not `directly_connected_to`. Multiple MACs suggest an intermediate bridge, but do not prove one.

Snapshots refer to observations; compare only equivalent scopes and report unknown versus absent explicitly.
