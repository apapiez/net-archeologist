"""User-initiated display of the active local routes."""

import subprocess

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from net_archeologist.discovery.routes import RouteInventory, RouteReadCancelled, collect_routes


class RouteRead(QThread):
    inventory: RouteInventory | None = None
    cancelled = False

    def run(self) -> None:
        try:
            self.inventory = collect_routes(self.isInterruptionRequested)
        except RouteReadCancelled:
            self.cancelled = True
        except (OSError, subprocess.TimeoutExpired, ValueError, TypeError, KeyError):
            # Command output and OS errors may contain local network details.
            pass


class LocalRoutes(QWidget):
    read_finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.worker: RouteRead | None = None
        self.read_button = QPushButton("Read local routes")
        self.cancel_button = QPushButton("Cancel route read")
        self.cancel_button.setEnabled(False)
        self.read_button.clicked.connect(self.read)
        self.cancel_button.clicked.connect(self.cancel)
        self.status = QLabel("Read this computer’s IPv4 and IPv6 routing tables.")
        self.status.setWordWrap(True)
        columns = (
            "Family",
            "Destination",
            "Gateway / next hop",
            "Interface",
            "Route metric",
            "Interface metric",
        )
        self.table = QTableWidget(0, len(columns))
        self.table.setAccessibleName("Local network routes")
        self.table.setHorizontalHeaderLabels(columns)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        buttons = QHBoxLayout()
        buttons.addWidget(self.read_button)
        buttons.addWidget(self.cancel_button)
        buttons.addStretch()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(buttons)
        layout.addWidget(self.status)
        layout.addWidget(self.table)

    def read(self) -> None:
        if self.worker is not None:
            return
        self.table.setRowCount(0)
        self.status.setText("Reading local routes…")
        self.read_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.worker = RouteRead(self)
        self.worker.finished.connect(self.finish)
        self.worker.start()

    def cancel(self) -> None:
        if self.worker is not None:
            self.worker.requestInterruption()
            self.cancel_button.setEnabled(False)

    def finish(self) -> None:
        worker = self.worker
        self.worker = None
        worker.deleteLater()
        if worker.cancelled or worker.isInterruptionRequested():
            self.status.setText("Route read cancelled.")
        elif worker.inventory is None:
            self.status.setText("Could not read local routes. Try again.")
        else:
            self.show_inventory(worker.inventory)
        self.read_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.read_finished.emit()

    def show_inventory(self, inventory: RouteInventory) -> None:
        summaries = []
        for version in (4, 6):
            routes = [route for route in inventory.routes if route.version == version]
            defaults = sum(route.is_default for route in routes)
            if routes:
                default_status = f"{defaults} default" if defaults else "no default route"
                summaries.append(f"IPv{version} · {len(routes)} total, {default_status}")
            else:
                summaries.append(f"No IPv{version} routes")
        timestamp = inventory.collected_at.strftime("%Y-%m-%d %H:%M:%S UTC")
        self.status.setText(" | ".join((inventory.source, timestamp, *summaries)))
        self.table.setRowCount(len(inventory.routes))
        for row, route in enumerate(inventory.routes):
            interface = route.interface
            if route.interface_index is not None and interface != str(route.interface_index):
                interface = f"{interface} ({route.interface_index})"
            destination = "Default" if route.is_default else route.destination
            values = (
                f"IPv{route.version}",
                destination,
                route.next_hop,
                interface,
                route.route_metric,
                route.interface_metric,
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem("—" if value is None else str(value))
                self.table.setItem(row, column, item)
        self.table.resizeColumnsToContents()
