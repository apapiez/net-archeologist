# ADR 0001 — Evidence-first topology

Status: accepted for MVP.

## Context
ARP, routing tables and switch forwarding tables reveal different aspects of a network. A learned MAC on a port may be several hops away.

## Decision
Store timestamped observations independently from inferred relationships. Every derived relationship links to its evidence and has a confidence and verification status. Physical confirmation is a separate operator observation.

## Consequences
Inference remains explainable and reversible; conflicting or stale information can be surfaced. The model is more complex than a simple device-to-device graph but avoids misleading diagrams.
