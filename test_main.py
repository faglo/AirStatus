import unittest
from threading import Event
from unittest.mock import patch

from bleak.backends.scanner import AdvertisementData

from main import (
    APPLE_COMPANY_ID,
    BatteryReading,
    battery_icon,
    discover_battery,
    monitor_battery,
    parse_battery,
)


def packet(status=0x20, earbuds=0x39, case=0x0A):
    return b"\x07\x19\x01\x0e\x20" + bytes((status, earbuds, case)) + bytes(19)


def advertisement(manufacturer_data):
    return AdvertisementData(None, manufacturer_data, {}, [], None, -55, ())


class BatteryTests(unittest.TestCase):
    def test_decodes_both_earbuds_and_uses_the_lower_level(self):
        reading = parse_battery(packet())
        self.assertEqual(reading, BatteryReading("AirPods Pro", 90, 30, 100))
        self.assertEqual(reading.lowest, 30)
        self.assertEqual(battery_icon(reading.lowest), "low.png")

    def test_handles_flipped_order_and_missing_earbud(self):
        reading = parse_battery(packet(status=0, earbuds=0xAF))
        self.assertEqual(reading, BatteryReading("AirPods Pro", 100, None, 100))
        self.assertEqual(reading.lowest, 100)
        self.assertEqual(battery_icon(reading.lowest), "full.png")

    def test_handles_missing_readings_and_unrelated_packets(self):
        reading = parse_battery(packet(earbuds=0xFF, case=0x0F))
        self.assertIsNone(reading.lowest)
        self.assertIsNone(reading.case)
        self.assertEqual(battery_icon(reading.lowest), "no.png")
        self.assertIsNone(parse_battery(bytes(27)))
        self.assertIsNone(parse_battery(packet()[:-1]))


class ScanTests(unittest.IsolatedAsyncioTestCase):
    async def test_skips_other_devices_before_airpods(self):
        devices = {
            "other": (None, advertisement({})),
            "other_apple": (None, advertisement({APPLE_COMPANY_ID: bytes(27)})),
            "airpods": (None, advertisement({APPLE_COMPANY_ID: packet()})),
        }
        with patch("main.BleakScanner.discover", return_value=devices) as discover:
            self.assertEqual(await discover_battery(), BatteryReading("AirPods Pro", 90, 30, 100))
            self.assertTrue(discover.await_args.kwargs["return_adv"])

    async def test_reads_battery_again_after_the_initial_scan(self):
        stopped = Event()
        history = []
        first = BatteryReading("AirPods", 90, 80, 100)
        second = BatteryReading("AirPods", 80, 70, 100)

        def update(reading):
            history.append(reading)
            if len(history) == 2:
                stopped.set()

        with (
            patch("main.UPDATE_DURATION", 0),
            patch("main.discover_battery", side_effect=[first, second]),
        ):
            await monitor_battery(stopped, update)

        self.assertEqual(history, [first, second])


if __name__ == "__main__":
    unittest.main()
