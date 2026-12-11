"""Read the local OS interface tables without opening network connections."""

import socket
from dataclasses import dataclass
from datetime import UTC, datetime
from ipaddress import ip_address

import psutil


@dataclass(frozen=True)
class InterfaceAddress:
    address: str
    version: int
    prefix_length: int | None


@dataclass(frozen=True)
class LocalInterface:
    name: str
    is_up: bool | None
    addresses: tuple[InterfaceAddress, ...]


@dataclass(frozen=True)
class InterfaceInventory:
    collected_at: datetime
    interfaces: tuple[LocalInterface, ...]


def _prefix_length(netmask: str | None, version: int) -> int | None:
    if not netmask:
        return None
    try:
        mask = ip_address(netmask)
    except ValueError:
        return None
    if mask.version != version:
        return None

    # Invert the mask. A contiguous prefix leaves only trailing ones.
    host_bits = ((1 << mask.max_prefixlen) - 1) ^ int(mask)
    if host_bits & (host_bits + 1):
        return None
    return mask.max_prefixlen - host_bits.bit_length()


def collect_interfaces() -> InterfaceInventory:
    """Capture OS-reported addresses and operational states by adapter name."""
    addresses_by_name = psutil.net_if_addrs()
    stats_by_name = psutil.net_if_stats()
    interfaces = []
    for name in sorted(addresses_by_name.keys() | stats_by_name.keys(), key=str.casefold):
        addresses = []
        for entry in addresses_by_name.get(name, ()):
            if entry.family not in (socket.AF_INET, socket.AF_INET6):
                continue
            version = 4 if entry.family == socket.AF_INET else 6
            addresses.append(
                InterfaceAddress(entry.address, version, _prefix_length(entry.netmask, version))
            )
        stats = stats_by_name.get(name)
        interfaces.append(
            LocalInterface(name, stats.isup if stats is not None else None, tuple(addresses))
        )
    return InterfaceInventory(datetime.now(UTC), tuple(interfaces))
