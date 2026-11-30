"""
Module: port_scanner.py
Puporse:
    Lists available serial ports and their details

Responsibilities:
    - Enumerate the serial currently available
    - Return each port as a small, consistent record
    - Rescan on demand, 'refresh' button or timer gets current list
    - Handle platform and permission faliures quietly
    - Optional: Detect device plugin and disconnect

"""
# TODO : Create a test script for port_scan module

import logging
from dataclasses import dataclass

from PySide6.QtSerialPort import QSerialPortInfo

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PortInfo:
    """Represents an available port and its information"""

    port_name: str  # short name e.g "ttyUSB1"
    device: str  # e.g "COM4" or "/dev/ttyUSB0"
    description: str = ""
    manufacturer: str = ""
    vendor_ID: int | None = None  # None if not USB port
    product_ID: int | None = None  # None if not USB port
    serial_number: str = ""


class PortScanner:
    """Finds available serial ports and reruns them as PortInfo records"""

    def __init__(self) -> None:
        self._ports: list[PortInfo] = []
        self._last_error: str | None = None
        self._previous_ports: list[PortInfo] = [] 

    @property
    def last_error(self) -> str | None:
        """Returns message for the last error or none"""
        return self._last_error

    def scan_port(self) -> list[PortInfo]:
        """Scan system for available ports.
        
        Returns list of discovered ports. On unexpected faluire, 
        records the error and returns an empty list
        """
        try:
            sys_ports = QSerialPortInfo.availablePorts()
        except RuntimeError as error:
            self._handle_scan_error(error)
            return []

        self._last_error = None
        ports = []

        for sys_port in sys_ports:
            vendor_id = (
                sys_port.vendorIdentifier()
                if sys_port.hasVendorIdentifier()
                else None
            )

            product_id = (
                sys_port.productIdentifier()
                if sys_port.hasProductIdentifier()
                else None
            )

            port = PortInfo(
                port_name=sys_port.portName(),
                device=sys_port.systemLocation(),
                description=sys_port.description(),
                manufacturer=sys_port.manufacturer(),
                vendor_ID=vendor_id,
                product_ID=product_id,
                serial_number=sys_port.serialNumber(),
            )

            ports.append(port)
        return ports

    def refresh(self) -> list[PortInfo]:
        """Scans for ports again and store the reuslt in a snapshot"""
        ports = self.scan_port()
        if self._last_error is not None:
            self.get_ports()

        self._previous_ports = self._ports
        self._ports = ports
        return self.get_ports()

    def get_ports(self) -> list[PortInfo]:
        """Returns the current snapshot without touching the hardware"""
        return list(self._ports)

    def _handle_scan_error(self, error: Exception) -> None:
        """Records a detailed scan faliure without raising"""
        self._last_error = str(error) or type(error).__name__
        logger.warning(
            "Serial port scan failed: %s",
            self._last_error,
            exc_info=(type(error), error, error.__traceback__),
        )

    def detect_changes(
        self,
    ) -> tuple[list[PortInfo], list[PortInfo]]:
        """Refreshs, then reports what changed since the previous snapshot.

        Returns:
            A tuple of (added, removed). Ports are compared by their
            ``device`` value. On the first call every port counts as added.
            If the scan fails, both lists are empty.
        """
        self.refresh()
        if self._last_error is not None:
            return [], []

        previous_devices = {port.device for port in self._previous_ports}
        current_devices = {port.device for port in self._ports}

        added = [p for p in self._ports if p.device not in previous_devices]
        removed = [p for p in self._previous_ports if p.device not in current_devices]
        return added, removed
