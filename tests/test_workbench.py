from PySide6.QtCore import Qt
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
