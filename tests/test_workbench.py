import socket
from threading import Event
from types import SimpleNamespace

import psutil
from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QGuiApplication

from net_archeologist.ui.app import MainWindow


def test_launch_and_navigation(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()

    assert QGuiApplication.platformName() == "offscreen"
    assert window.isVisible()
    assert window.pages.currentWidget().accessibleName() == "Overview"
    views = (
        "Overview",
        "Discovery",
        "Device Inventory",
        "Topology",
        "Switch Ports",
        "Diagnostics",
        "Snapshots",
        "Reports",
    )
    assert window.navigation.count() == window.pages.count() == len(views)
    for index, title in enumerate(views):
        item = window.navigation.item(index)
        assert item.text() == title
        qtbot.mouseClick(
            window.navigation.viewport(),
            Qt.MouseButton.LeftButton,
            pos=window.navigation.visualItemRect(item).center(),
        )
        assert window.pages.currentWidget().accessibleName() == title
        assert window.pages.currentWidget().isVisible()


def test_discovery_cancels_and_can_run_again(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.navigation.setCurrentRow(1)
    discovery = window.discovery

    qtbot.mouseClick(discovery.start_button, Qt.MouseButton.LeftButton)
    assert not discovery.start_button.isEnabled()
    assert discovery.cancel_button.isEnabled()
    qtbot.mouseClick(discovery.cancel_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: discovery.status.text() == "Demo cancelled")
    assert discovery.start_button.isEnabled()

    qtbot.mouseClick(discovery.start_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: discovery.status.text() == "Demo complete", timeout=5000)
    assert discovery.progress.value() == 100
    assert not discovery.cancel_button.isEnabled()


def test_closing_stops_active_worker(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.discovery.start()
    worker = window.discovery.worker

    assert worker is not None
    assert window.close()
    assert worker.isFinished()
    qtbot.waitUntil(lambda: window.discovery.worker is None)


def test_read_local_interfaces_from_discovery(qtbot, monkeypatch):
    gui_thread = QThread.currentThread()
    calls = []

    def addresses():
        calls.append(QThread.currentThread())
        return {
            "Demo adapter": [
                SimpleNamespace(
                    family=socket.AF_INET, address="192.0.2.8", netmask="255.255.255.0"
                ),
                SimpleNamespace(
                    family=socket.AF_INET6, address="2001:db8::8", netmask="ffff:ffff:ffff:ffff::"
                ),
            ]
        }

    monkeypatch.setattr(psutil, "net_if_addrs", addresses)
    monkeypatch.setattr(
        psutil,
        "net_if_stats",
        lambda: {
            "Demo adapter": SimpleNamespace(isup=True),
            "Spare adapter": SimpleNamespace(isup=False),
        },
    )

    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.navigation.setCurrentRow(1)
    interfaces = window.local_interfaces
    assert not calls
    assert interfaces.table.rowCount() == 0

    with qtbot.waitSignal(interfaces.read_finished):
        qtbot.mouseClick(interfaces.read_button, Qt.MouseButton.LeftButton)

    assert len(calls) == 1 and calls[0] != gui_thread
    assert "Local OS" in interfaces.status.text()
    assert interfaces.read_button.isEnabled()
    table = interfaces.table
    assert [
        tuple(table.item(row, col).text() for col in range(table.columnCount()))
        for row in range(table.rowCount())
    ] == [
        ("Demo adapter", "Up", "IPv4", "192.0.2.8", "/24"),
        ("Demo adapter", "Up", "IPv6", "2001:db8::8", "/64"),
        ("Spare adapter", "Down / disconnected", "—", "No IP address reported", "—"),
    ]

    def fail_to_read():
        raise OSError("Synthetic private adapter detail")

    monkeypatch.setattr(psutil, "net_if_addrs", fail_to_read)
    with qtbot.waitSignal(interfaces.read_finished):
        qtbot.mouseClick(interfaces.read_button, Qt.MouseButton.LeftButton)
    assert "Could not read local OS configuration" in interfaces.status.text()
    assert table.rowCount() == 0
    assert interfaces.read_button.isEnabled()


def test_close_during_local_interface_read(qtbot, monkeypatch):
    release = Event()

    def addresses():
        release.wait(timeout=5)
        return {}

    monkeypatch.setattr(psutil, "net_if_addrs", addresses)
    monkeypatch.setattr(psutil, "net_if_stats", dict)

    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.local_interfaces.read()
    try:
        assert not window.close()
        assert window.isVisible()
    finally:
        release.set()

    qtbot.waitUntil(lambda: not window.isVisible())
    assert window.local_interfaces.worker is None


def test_read_local_routes_from_discovery(qtbot, monkeypatch):
    from datetime import UTC, datetime

    from PySide6.QtWidgets import QTabWidget

    from net_archeologist.discovery.routes import LocalRoute, RouteInventory
    from net_archeologist.ui import local_routes

    gui_thread = QThread.currentThread()
    calls = []
    responses = iter(
        (
            (LocalRoute(6, "::/0", "fe80::1%12", "Ethernet", True, 0, 25, 12),),
            (),
            OSError("Synthetic private detail"),
        )
    )

    def collect(cancelled):
        calls.append(QThread.currentThread())
        assert not cancelled()
        response = next(responses)
        if isinstance(response, OSError):
            raise response
        return RouteInventory(datetime.now(UTC), "Synthetic OS", response)

    monkeypatch.setattr(local_routes, "collect_routes", collect)
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.navigation.setCurrentRow(1)
    tabs = window.pages.currentWidget().findChild(QTabWidget)
    assert tabs.tabText(1) == "Routes"
    tabs.setCurrentIndex(1)
    panel = window.local_routes
    assert panel.isVisible()
    assert not calls

    def read():
        with qtbot.waitSignal(panel.read_finished):
            qtbot.mouseClick(panel.read_button, Qt.MouseButton.LeftButton)
        assert panel.read_button.isEnabled()

    read()
    assert "No IPv4 routes" in panel.status.text()
    assert "1 default" in panel.status.text()
    assert panel.table.rowCount() == 1
    assert [panel.table.item(0, col).text() for col in range(6)] == [
        "IPv6",
        "Default",
        "fe80::1%12",
        "Ethernet (12)",
        "0",
        "25",
    ]
    read()
    assert "No IPv6 routes" in panel.status.text()
    assert panel.table.rowCount() == 0
    read()
    assert panel.status.text() == "Could not read local routes. Try again."
    assert panel.table.rowCount() == 0
    assert len(calls) == 3 and all(thread != gui_thread for thread in calls)


def test_cancel_local_route_read(qtbot, monkeypatch):
    from time import monotonic, sleep

    from net_archeologist.discovery.routes import RouteReadCancelled
    from net_archeologist.ui import local_routes

    def collect(cancelled):
        deadline = monotonic() + 2
        while not cancelled():
            if monotonic() >= deadline:
                raise AssertionError("Route read did not receive cancellation")
            sleep(0.01)
        raise RouteReadCancelled

    monkeypatch.setattr(local_routes, "collect_routes", collect)
    window = MainWindow()
    qtbot.addWidget(window)
    window.local_routes.read()
    with qtbot.waitSignal(window.local_routes.read_finished):
        window.local_routes.cancel()
    assert window.local_routes.status.text() == "Route read cancelled."
    assert window.local_routes.read_button.isEnabled()
