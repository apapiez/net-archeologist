"""User-initiated display of local interface configuration."""

import psutil
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from net_archeologist.discovery.interfaces import InterfaceInventory, collect_interfaces


class InterfaceRead(QThread):
    inventory: InterfaceInventory | None = None

    def run(self) -> None:
        try:
            self.inventory = collect_interfaces()
        except (OSError, psutil.Error):
            # System error text can contain local interface names.
            pass


class LocalInterfaces(QWidget):
    read_finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.worker: InterfaceRead | None = None
        self.read_button = QPushButton("Read local interfaces")
        self.read_button.clicked.connect(self.read)
        self.status = QLabel("Read the adapters and addresses configured on this computer.")
        self.status.setWordWrap(True)
        self.table = QTableWidget(0, 5)
        self.table.setAccessibleName("Local network interfaces")
        self.table.setHorizontalHeaderLabels(("Adapter", "OS state", "Family", "Address", "Prefix"))
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.read_button)
        layout.addWidget(self.status)
        layout.addWidget(self.table)

    def read(self) -> None:
        if self.worker is not None:
            return
        self.read_button.setEnabled(False)
        self.table.setRowCount(0)
        self.status.setText("Reading local OS configuration…")
        self.worker = InterfaceRead(self)
        self.worker.finished.connect(self.finish)
        self.worker.start()

    def finish(self) -> None:
        worker = self.worker
        if worker is None:
            return
        self.worker = None
        worker.deleteLater()
        if worker.inventory is None:
            self.status.setText("Could not read local OS configuration. Try again.")
        else:
            self.show_inventory(worker.inventory)
        self.read_button.setEnabled(True)
        self.read_finished.emit()

    def show_inventory(self, inventory: InterfaceInventory) -> None:
        states = {True: "Up", False: "Down / disconnected", None: "Unknown"}
        rows = []
        for interface in inventory.interfaces:
            state = states[interface.is_up]
            if not interface.addresses:
                rows.append((interface.name, state, "—", "No IP address reported", "—"))
            for entry in interface.addresses:
                prefix = "Unknown" if entry.prefix_length is None else f"/{entry.prefix_length}"
                rows.append((interface.name, state, f"IPv{entry.version}", entry.address, prefix))

        self.table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            for column, value in enumerate(row):
                self.table.setItem(index, column, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()

        timestamp = inventory.collected_at.strftime("%Y-%m-%d %H:%M:%S UTC")
        count = len(inventory.interfaces)
        adapters = "1 adapter" if count == 1 else f"{count} adapters"
        self.status.setText(f"Local OS · {timestamp} · {adapters}")
