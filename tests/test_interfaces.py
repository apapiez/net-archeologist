import socket
from datetime import UTC
from types import SimpleNamespace

import psutil
import pytest

from net_archeologist.discovery.interfaces import (
    InterfaceAddress,
    LocalInterface,
    collect_interfaces,
)


def address(family, value, netmask=None):
    return SimpleNamespace(family=family, address=value, netmask=netmask)


@pytest.fixture(params=["macOS", "Windows"])
def os_interface_tables(request, monkeypatch):
    if request.param == "macOS":
        main, disconnected, unknown, scope = "en0", "en8", "utun9", "en0"
        disconnected_addresses = {disconnected: [address(psutil.AF_LINK, "02:00:00:00:00:08")]}
    else:
        main, disconnected, unknown, scope = "Ethernet", "Ethernet 2", "Example VPN", "12"
        disconnected_addresses = {}  # Windows can report an adapter in stats alone.
    addresses = {
        main: [
            address(socket.AF_INET, "192.0.2.8", "255.255.255.0"),
            address(socket.AF_INET, "198.51.100.20", "255.255.255.252"),
            address(socket.AF_INET6, f"fe80::1%{scope}", "ffff:ffff:ffff:ffff::"),
            address(socket.AF_INET6, "2001:db8::8", "ffff:ffff:ffff:ff80::"),
        ],
        unknown: [
            address(socket.AF_INET6, "2001:db8::9"),
            address(socket.AF_INET, "203.0.113.9", "255.0.255.0"),
        ],
        **disconnected_addresses,
    }
    stats = {main: SimpleNamespace(isup=True), disconnected: SimpleNamespace(isup=False)}
    monkeypatch.setattr(psutil, "net_if_addrs", lambda: addresses)
    monkeypatch.setattr(psutil, "net_if_stats", lambda: stats)
    return main, disconnected, unknown, scope


def test_collect_interfaces(os_interface_tables):
    main, disconnected, unknown, scope = os_interface_tables
    inventory = collect_interfaces()

    assert inventory.collected_at.tzinfo is UTC
    assert inventory.interfaces == (
        LocalInterface(
            main,
            True,
            (
                InterfaceAddress("192.0.2.8", 4, 24),
                InterfaceAddress("198.51.100.20", 4, 30),
                InterfaceAddress(f"fe80::1%{scope}", 6, 64),
                InterfaceAddress("2001:db8::8", 6, 57),
            ),
        ),
        LocalInterface(disconnected, False, ()),
        LocalInterface(
            unknown,
            None,
            (InterfaceAddress("2001:db8::9", 6, None), InterfaceAddress("203.0.113.9", 4, None)),
        ),
    )
