"""Qt entry point and workbench navigation."""

import sys

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from net_archeologist.demo import PAGES
from net_archeologist.ui.local_interfaces import LocalInterfaces
from net_archeologist.ui.local_routes import LocalRoutes


class DiscoveryReplay(QThread):
    """Replay synthetic progress with bounded interruption checks."""

    progress = Signal(int)

    def run(self) -> None:
        for step in range(1, 41):
            self.msleep(50)
            if self.isInterruptionRequested():
                return
            self.progress.emit(step * 100 // 40)


class DiscoveryControls(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.worker: DiscoveryReplay | None = None
        self.status = QLabel("Ready")
        self.progress = QProgressBar()
        self.start_button = QPushButton("Run demo")
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setEnabled(False)
        self.start_button.clicked.connect(self.start)
        self.cancel_button.clicked.connect(self.cancel)

        buttons = QHBoxLayout()
        buttons.addWidget(self.start_button)
        buttons.addWidget(self.cancel_button)
        buttons.addStretch()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(buttons)
        layout.addWidget(self.progress)
        layout.addWidget(self.status)
        self.progress.setValue(0)

    def start(self) -> None:
        if self.worker is not None:
            return
        self.progress.setValue(0)
        self.status.setText("Replaying synthetic discovery…")
        self.start_button.setEnabled(False)
        self.cancel_button.setEnabled(True)

        self.worker = DiscoveryReplay(self)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.finished.connect(self.finish)
        self.worker.start()

    def cancel(self) -> None:
        if self.worker is not None:
            self.worker.requestInterruption()
            self.cancel_button.setEnabled(False)
            self.status.setText("Cancelling…")

    def finish(self) -> None:
        worker = self.worker
        if worker is None:
            return
        self.worker = None
        worker.deleteLater()
        cancelled = self.progress.value() < self.progress.maximum()
        self.status.setText("Demo cancelled" if cancelled else "Demo complete")
        self.start_button.setEnabled(True)
        self.cancel_button.setEnabled(False)

    def shutdown(self) -> None:
        if self.worker is not None:
            self.worker.requestInterruption()
            self.worker.wait()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Network Archaeologist")
        self.resize(1100, 650)

        self.navigation = QListWidget()
        self.navigation.setAccessibleName("Workbench views")
        self.navigation.setFixedWidth(175)
        self.pages = QStackedWidget()
        self.discovery = DiscoveryControls()
        self.local_interfaces = LocalInterfaces()
        self.local_routes = LocalRoutes()
        self.close_pending = False
        self.local_interfaces.read_finished.connect(self.finish_pending_close)

        self.local_routes.read_finished.connect(self.finish_pending_close)

        for page in PAGES:
            self.navigation.addItem(page.title)
            view = QWidget()
            view.setAccessibleName(page.title)
            layout = QVBoxLayout(view)
            heading = QLabel(page.title)
            font = heading.font()
            font.setPointSize(22)
            font.setBold(True)
            heading.setFont(font)
            layout.addWidget(heading)
            description = QLabel(page.description)
            description.setWordWrap(True)
            layout.addWidget(description)

            if page.title == "Discovery":
                layout.addWidget(self.discovery)
                local_configuration = QTabWidget()
                local_configuration.addTab(self.local_interfaces, "Interfaces")
                local_configuration.addTab(self.local_routes, "Routes")
                layout.addWidget(local_configuration, 1)
            if page.columns:
                table = QTableWidget(len(page.rows), len(page.columns))
                table.setAccessibleName(f"{page.title} examples")
                table.setHorizontalHeaderLabels(page.columns)
                table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
                for row_index, row in enumerate(page.rows):
                    for column_index, value in enumerate(row):
                        table.setItem(row_index, column_index, QTableWidgetItem(value))
                table.resizeColumnsToContents()
                table.horizontalHeader().setStretchLastSection(True)
                layout.addWidget(table)
            elif page.title != "Discovery":
                layout.addStretch()
            self.pages.addWidget(view)

        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.navigation.setCurrentRow(0)

        root = QWidget()
        layout = QHBoxLayout(root)
        layout.addWidget(self.navigation)
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)
        self.statusBar().showMessage("Offline workbench")

    def finish_pending_close(self) -> None:
        if self.close_pending:
            self.close()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.local_routes.cancel()
        if self.local_interfaces.worker is not None or self.local_routes.worker is not None:
            self.close_pending = True
            event.ignore()
            return
        self.discovery.shutdown()
        super().closeEvent(event)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Network Archaeologist")
    window = MainWindow()
    window.show()
    return app.exec()
