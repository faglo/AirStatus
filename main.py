import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path
from threading import Event

from bleak import BleakScanner
from bleak.exc import BleakError

UPDATE_DURATION = 30  # Seconds between scans.
LOW_LEVEL = 20  # Percent at which a low-battery notification is shown.
SCAN_TIMEOUT = 4
APPLE_COMPANY_ID = 0x004C
ICONS = Path(__file__).resolve().with_name("icons")


@dataclass(frozen=True)
class BatteryReading:
    model: str
    left: int | None
    right: int | None
    case: int | None

    @property
    def lowest(self):
        return min(
            (level for level in (self.left, self.right) if level is not None),
            default=None,
        )


def battery_percent(nibble):
    return nibble * 10 if nibble <= 10 else None


def parse_battery(payload: bytes) -> BatteryReading | None:
    if len(payload) != 27 or not payload.startswith(b"\x07\x19\x01"):
        return None

    # The status byte indicates the order of the two battery nibbles.
    left, right = payload[6] & 0x0F, payload[6] >> 4
    if not payload[5] & 0x20:
        left, right = right, left

    return BatteryReading(
        model="AirPods Pro" if payload[3:5] == b"\x0e\x20" else "AirPods",
        left=battery_percent(left),
        right=battery_percent(right),
        case=battery_percent(payload[7] & 0x0F),
    )


async def discover_battery():
    devices = await BleakScanner.discover(timeout=SCAN_TIMEOUT, return_adv=True)
    for _, advertisement in devices.values():
        reading = parse_battery(advertisement.manufacturer_data.get(APPLE_COMPANY_ID, b""))
        if reading is not None:
            return reading
    return None


def battery_icon(level):
    if level is None:
        return "no.png"
    if level < 20:
        return "empty.png"
    if level < 40:
        return "low.png"
    if level < 60:
        return "middle.png"
    if level < 80:
        return "much.png"
    return "full.png"


async def monitor_battery(stopped, update):
    while not stopped.is_set():
        try:
            reading = await discover_battery()
        except (BleakError, OSError) as error:
            logging.warning("Bluetooth scan failed: %s", error)
            reading = None

        if stopped.is_set():
            break
        update(reading)
        await asyncio.to_thread(stopped.wait, UPDATE_DURATION)


def run():
    from PIL import Image
    from pystray import Icon, Menu, MenuItem

    stopped = Event()
    previous = None

    def stop(icon, _item):
        stopped.set()
        icon.stop()

    def make_menu(reading):
        if reading is None:
            items = [MenuItem("AirPods not found", None, enabled=False)]
        else:
            items = [MenuItem(reading.model, None, enabled=False)]
            for label, level in (
                ("Left", reading.left),
                ("Right", reading.right),
                ("Case", reading.case),
            ):
                if level is not None:
                    items.append(MenuItem(f"{label}: {level}%", None, enabled=False))
        return Menu(*items, Menu.SEPARATOR, MenuItem("Quit", stop))

    def load_icon(level):
        with Image.open(ICONS / battery_icon(level)) as image:
            return image.copy()

    icon = Icon("AirStatus", load_icon(None), "AirPods not found", make_menu(None))

    def update(reading):
        nonlocal previous
        if reading == previous:
            return

        level = reading.lowest if reading is not None else None
        previous_level = previous.lowest if previous is not None else None
        previous = reading
        icon.title = reading.model if reading is not None else "AirPods not found"
        icon.icon = load_icon(level)
        icon.menu = make_menu(reading)

        if (
            level is not None
            and level <= LOW_LEVEL
            and (previous_level is None or previous_level > LOW_LEVEL)
        ):
            icon.notify(f"AirPods battery is low ({level}%).", "AirStatus")

    def setup(tray):
        tray.visible = True
        asyncio.run(monitor_battery(stopped, update))

    try:
        icon.run(setup=setup)
    finally:
        stopped.set()


if __name__ == "__main__":
    run()
