from datetime import UTC
from pathlib import Path

import pytest

from net_archeologist.discovery import routes

FIXTURES = Path(__file__).with_name("fixtures")


def test_parse_macos_routes():
    entries = routes.parse_macos_routes((FIXTURES / "macos-routes.txt").read_text())
    assert len(entries) == 6
    assert [(row.version, row.next_hop, row.interface) for row in entries if row.is_default] == [
        (4, "192.0.2.1", "en0"),
        (4, "198.51.100.1", "en7"),
        (6, "fe80::1%en0", "en0"),
        (6, "fe80::1%en7", "en7"),
    ]
    assert entries[-1].destination == "fe80::%en0/64"
    assert all(row.route_metric is None and row.interface_metric is None for row in entries)


def test_collect_windows_routes(monkeypatch):
    def read(argv, cancelled):
        assert argv[1:4] == ["-NoProfile", "-NonInteractive", "-Command"]
        assert "Get-NetRoute -PolicyStore ActiveStore" in argv[4]
        assert "Get-NetIPInterface -PolicyStore ActiveStore" in argv[4]
        assert not cancelled()
        return (FIXTURES / "windows-routes.json").read_text()

    monkeypatch.setattr(routes.sys, "platform", "win32")
    monkeypatch.setenv("SystemRoot", "C:/Windows")
    monkeypatch.setattr(routes, "_read_command", read)
    inventory = routes.collect_routes(lambda: False)
    assert inventory.collected_at.tzinfo is UTC
    assert inventory.source == "Windows NetTCPIP"
    assert [(row.route_metric, row.interface_metric) for row in inventory.routes] == [
        (0, 5),
        (10, None),
        (15, 25),
        (256, 25),
    ]
    assert [row.next_hop for row in inventory.routes if row.is_default] == [
        "192.0.2.1",
        "198.51.100.1",
        "fe80::1%12",
    ]
    assert inventory.routes[-1].destination == "fe80::%12/64"
    assert inventory.routes[-1].next_hop == "On-link"


def test_collect_macos_routes(monkeypatch):
    calls = []

    def read(argv, cancelled):
        calls.append(argv)
        return "Routing tables\n"

    monkeypatch.setattr(routes.sys, "platform", "darwin")
    monkeypatch.setattr(routes, "_read_command", read)
    assert routes.collect_routes(lambda: False).routes == ()
    assert calls == [
        ["/usr/sbin/netstat", "-rnW", "-f", "inet"],
        ["/usr/sbin/netstat", "-rnW", "-f", "inet6"],
    ]


def test_empty_and_invalid_tables():
    assert routes.parse_windows_routes('{"Routes": [], "Interfaces": []}') == ()
    with pytest.raises(ValueError):
        routes.parse_macos_routes("Routing tables\nnetstat: sysctl failed\n")
    with pytest.raises(ValueError):
        routes.parse_windows_routes("")
