"""Synthetic workbench examples. This module has no Qt dependency."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DemoPage:
    title: str
    description: str
    columns: tuple[str, ...] = ()
    rows: tuple[tuple[str, ...], ...] = ()


SOURCE = "Synthetic forwarding table"
OBSERVED_AT = "2026-01-01 12:00 UTC"

PAGES = (
    DemoPage("Overview", "Explore the workbench using a synthetic network example."),
    DemoPage(
        "Discovery", "Read local interface configuration or replay the synthetic discovery demo."
    ),
    DemoPage(
        "Device Inventory",
        "Example address and interface observations.",
        ("Device", "Address", "Interface MAC", "Source", "Collected at"),
        (("Demo workstation", "192.0.2.10", "02:00:00:00:00:01", "Synthetic ARP", OBSERVED_AT),),
    ),
    DemoPage(
        "Topology",
        "Forwarding evidence suggests reachability through a switch port.",
        ("Device", "Relationship", "Port", "Verification", "Evidence"),
        (("Demo workstation", "Reachable via", "Demo switch / 7", "Inferred", SOURCE),),
    ),
    DemoPage(
        "Switch Ports",
        "Example forwarding records for Demo switch.",
        ("Port", "VLAN", "Learned MAC", "Source", "Collected at"),
        (("7", "1", "02:00:00:00:00:01", SOURCE, OBSERVED_AT),),
    ),
    DemoPage(
        "Diagnostics",
        "Example finding and a suggested check for the operator.",
        ("Finding", "Evidence", "Suggested check"),
        (("Physical path unverified", SOURCE, "Trace the cable from port 7."),),
    ),
    DemoPage(
        "Snapshots",
        "Preview an example baseline. Snapshot storage is planned.",
        ("Baseline", "Scope", "Collected at"),
        (("Demo baseline", "192.0.2.0/24", OBSERVED_AT),),
    ),
    DemoPage(
        "Reports",
        "Preview the contents of a network handover report. Export is planned.",
        ("Section", "Contents"),
        (
            ("Inventory", "1 example device"),
            ("Topology", "1 inferred relationship"),
        ),
    ),
)
