"""Read the active local IPv4 and IPv6 routing tables."""

import json
import os
import subprocess
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from ipaddress import ip_address, ip_network
from pathlib import Path
from time import monotonic

MAX_OUTPUT = 4 * 1024 * 1024
READ_TIMEOUT = 15

WINDOWS_QUERY = """
$ErrorActionPreference = 'Stop'
$WarningPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$routes = @(Get-NetRoute -PolicyStore ActiveStore |
    Select-Object DestinationPrefix, NextHop, InterfaceIndex, InterfaceAlias, RouteMetric)
$interfaces = @(Get-NetIPInterface -PolicyStore ActiveStore |
    Select-Object InterfaceIndex, InterfaceMetric,
        @{Name='Family'; Expression={$_.AddressFamily.ToString()}})
ConvertTo-Json -InputObject @{Routes=$routes; Interfaces=$interfaces} -Depth 4 -Compress
"""


@dataclass(frozen=True)
class LocalRoute:
    version: int
    destination: str
    next_hop: str
    interface: str
    is_default: bool
    route_metric: int | None = None
    interface_metric: int | None = None
    interface_index: int | None = None


@dataclass(frozen=True)
class RouteInventory:
    collected_at: datetime
    source: str
    routes: tuple[LocalRoute, ...]


class RouteReadCancelled(Exception):
    """The operator cancelled the local read."""


def parse_macos_routes(output: str) -> tuple[LocalRoute, ...]:
    lines = iter(line.split() for line in output.splitlines() if line.strip())
    if next(lines, None) != ["Routing", "tables"]:
        raise ValueError("Missing routing table")
    families = {"Internet:": 4, "Internet6:": 6}
    version = None
    routes = []
    for fields in lines:
        if len(fields) == 1 and fields[0] in families:
            version = families[fields[0]]
            header = next(lines, [])
            destination_col, gateway_col, interface_col = (
                header.index(label) for label in ("Destination", "Gateway", "Netif")
            )
            continue
        if version is None or len(fields) <= max(destination_col, gateway_col, interface_col):
            raise ValueError("Invalid routing table row")
        destination = fields[destination_col]
        near_zero = "0.0.0.0/0" if version == 4 else "::/0"
        routes.append(
            LocalRoute(
                version,
                destination,
                fields[gateway_col],
                fields[interface_col],
                destination in {"default", near_zero},
            )
        )
    return tuple(routes)


def parse_windows_routes(output: str) -> tuple[LocalRoute, ...]:
    table = json.loads(output)
    interfaces = {
        (entry["Family"], entry["InterfaceIndex"]): entry["InterfaceMetric"]
        for entry in table["Interfaces"]
    }
    routes = []
    for entry in table["Routes"]:
        destination = entry["DestinationPrefix"]
        network = ip_network(destination, strict=False)
        next_hop = entry["NextHop"]
        address = ip_address(next_hop)
        if address.version != network.version:
            raise ValueError("Route address families differ")
        index = entry["InterfaceIndex"]
        routes.append(
            LocalRoute(
                network.version,
                destination,
                "On-link" if address.is_unspecified else next_hop,
                entry["InterfaceAlias"] or str(index),
                network.prefixlen == 0,
                entry["RouteMetric"],
                interfaces.get((f"IPv{network.version}", index)),
                index,
            )
        )
    return tuple(routes)


def _read_command(argv: list[str], cancelled: Callable[[], bool]) -> str:
    if cancelled():
        raise RouteReadCancelled
    with (
        ThreadPoolExecutor(max_workers=1) as readers,
        subprocess.Popen(
            argv,
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        ) as process,
    ):
        assert process.stdout is not None
        output = readers.submit(process.stdout.read, MAX_OUTPUT + 1)
        deadline = monotonic() + READ_TIMEOUT
        try:
            while True:
                if cancelled():
                    raise RouteReadCancelled
                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise OSError("Local route read timed out")
                try:
                    data = output.result(timeout=min(remaining, 0.1))
                    break
                except TimeoutError:
                    continue
            if len(data) > MAX_OUTPUT:
                raise OSError("Local route output exceeded size limit")
            if process.wait(timeout=max(0, deadline - monotonic())) != 0:
                raise OSError("Local route read failed")
            return data.decode("utf-8-sig")
        finally:
            if process.poll() is None:
                process.kill()


def collect_routes(cancelled: Callable[[], bool]) -> RouteInventory:
    """Capture active routes, raising on an unsuccessful or unreadable OS response."""
    if sys.platform == "darwin":
        source = "macOS netstat"
        argv = ["/usr/sbin/netstat", "-rnW", "-f", "inet"]
        v4 = parse_macos_routes(_read_command(argv, cancelled))
        v6 = parse_macos_routes(_read_command([*argv[:-1], "inet6"], cancelled))
        routes = v4 + v6
    elif sys.platform == "win32":
        source = "Windows NetTCPIP"
        powershell = (
            Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        )
        argv = [str(powershell), "-NoProfile", "-NonInteractive", "-Command", WINDOWS_QUERY]
        routes = parse_windows_routes(_read_command(argv, cancelled))
    else:
        raise OSError("Local route inventory is unavailable on this OS")
    return RouteInventory(datetime.now(UTC), source, routes)
