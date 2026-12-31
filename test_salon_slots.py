import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

import salon_slots as ss

BASE = [
    "--open", "10:00",
    "--close", "20:00",
    "--booked", "10:00-11:00",
    "--booked", "12:30-13:15",
    "--booked", "15:00-16:30",
    "--need", "45",
]


class Case(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = ss.main(list(args))
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 2
        return code, out.getvalue(), err.getvalue()

    def find(self, *extra):
        return self.run_cli("find", *(BASE + list(extra)))


class TestWindows(Case):
    def test_free_windows_and_starts(self):
        code, out, err = self.find("--stylist", "Rita")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        lines = out.strip().splitlines()
        self.assertEqual(lines[0], "Rita: open 10:00 to 20:00, 3 booked")
        self.assertEqual(lines[1], "  free 11:00-12:30 (90 minutes)")
        self.assertEqual(lines[2], "  free 13:15-15:00 (105 minutes)")
        self.assertEqual(lines[3], "  free 16:30-20:00 (210 minutes)")
        self.assertEqual(lines[4], "  45 minute service with a 10 minute buffer fits at: 11:00, 13:15, 16:30")

    def test_no_buffer(self):
        _, out, _ = self.find("--buffer", "0")
        self.assertIn("45 minute service with a 0 minute buffer fits at", out)

    def test_no_window_long_enough(self):
        _, out, _ = self.find("--need", "250")
        self.assertIn("no window fits 250 minutes plus a 10 minute buffer", out)

    def test_fully_booked_day(self):
        code, out, _ = self.run_cli(
            "find", "--open", "10:00", "--close", "11:00", "--booked", "10:00-11:00", "--need", "30"
        )
        self.assertEqual(code, 0)
        self.assertIn("no free time at all", out)
        self.assertIn("no window fits 30 minutes", out)


class TestVerdict(Case):
    def test_yes_with_spare(self):
        _, out, _ = self.find("--at", "16:30")
        self.assertIn("booking at 16:30: YES, 16:30-17:15 is free, 155 minutes spare after the 10 minute buffer", out)

    def test_no_overlap(self):
        _, out, _ = self.find("--at", "12:00")
        self.assertIn("booking at 12:00: NO, 12:00-12:45 overlaps the booking 12:30-13:15", out)

    def test_no_outside_day(self):
        _, out, _ = self.find("--at", "19:45")
        self.assertIn("booking at 19:45: NO, 19:45-20:30 is outside the working day", out)

    def test_no_room_for_buffer(self):
        _, out, _ = self.find("--at", "19:00", "--buffer", "20")
        self.assertIn("booking at 19:00: NO, only 15 minutes before closing, the buffer needs 20", out)


class TestErrors(Case):
    def test_bad_time(self):
        code, _, err = self.run_cli("find", "--open", "10.00", "--close", "20:00", "--need", "30")
        self.assertEqual(code, 2)
        self.assertIn("--open needs a 24-hour time", err)

    def test_close_before_open(self):
        code, _, err = self.run_cli("find", "--open", "20:00", "--close", "10:00", "--need", "30")
        self.assertEqual(code, 2)
        self.assertIn("--close must be after --open", err)

    def test_bad_booking_range(self):
        code, _, err = self.run_cli("find", "--open", "10:00", "--close", "20:00", "--booked", "10:00", "--need", "30")
        self.assertEqual(code, 2)
        self.assertIn("--booked needs HH:MM-HH:MM", err)

    def test_booking_ends_before_it_starts(self):
        code, _, err = self.run_cli("find", "--open", "10:00", "--close", "20:00", "--booked", "11:00-10:30", "--need", "30")
        self.assertEqual(code, 2)
        self.assertIn("ends before it starts", err)

    def test_booking_outside_day(self):
        code, _, err = self.run_cli("find", "--open", "10:00", "--close", "20:00", "--booked", "09:00-10:00", "--need", "30")
        self.assertEqual(code, 2)
        self.assertIn("falls outside 10:00-20:00", err)

    def test_overlapping_bookings(self):
        code, _, err = self.run_cli(
            "find", "--open", "10:00", "--close", "20:00",
            "--booked", "10:00-11:00", "--booked", "10:30-11:30", "--need", "30",
        )
        self.assertEqual(code, 2)
        self.assertIn("overlap", err)

    def test_need_out_of_range(self):
        code, _, err = self.run_cli("find", "--open", "10:00", "--close", "20:00", "--need", "2")
        self.assertEqual(code, 2)
        self.assertIn("--need must be between 5 and 480", err)

    def test_buffer_out_of_range(self):
        code, _, err = self.find("--buffer", "200")
        self.assertEqual(code, 2)
        self.assertIn("--buffer must be between 0 and 120", err)

    def test_no_command(self):
        code, _, err = self.run_cli()
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
