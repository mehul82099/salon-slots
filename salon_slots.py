#!/usr/bin/env python3
"""salon-slots - can this stylist really take that appointment?

You give the stylist's day: opening and closing time, the appointments already
on the book, how long the new service takes and the buffer you want after it.
The tool returns the free windows, the start times that actually fit, and a
straight yes or no for a time you are about to promise a customer. No
dependencies, no network, no clock reads.
"""

from __future__ import annotations

import argparse
import re
import sys

TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")
RANGE_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)-([01]?\d|2[0-3]):([0-5]\d)$")


class UserError(Exception):
    """Something the person running the tool can fix."""


def parse_time(text, what):
    match = TIME_RE.match((text or "").strip())
    if not match:
        raise UserError("error: %s needs a 24-hour time as HH:MM, got %r" % (what, text))
    return int(match.group(1)) * 60 + int(match.group(2))


def clock(minutes):
    return "%02d:%02d" % (minutes // 60, minutes % 60)


def parse_booked(spec):
    match = RANGE_RE.match((spec or "").strip())
    if not match:
        raise UserError("error: --booked needs HH:MM-HH:MM, got %r" % spec)
    start = int(match.group(1)) * 60 + int(match.group(2))
    end = int(match.group(3)) * 60 + int(match.group(4))
    if end <= start:
        raise UserError("error: --booked %r ends before it starts" % spec)
    return start, end


def free_windows(open_min, close_min, booked):
    windows = []
    cursor = open_min
    for start, end in sorted(booked):
        if start > cursor:
            windows.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < close_min:
        windows.append((cursor, close_min))
    return windows


def check(args):
    open_min = parse_time(args.open, "--open")
    close_min = parse_time(args.close, "--close")
    if close_min <= open_min:
        raise UserError("error: --close must be after --open")
    booked = [parse_booked(spec) for spec in args.booked]
    for start, end in booked:
        if start < open_min or end > close_min:
            raise UserError(
                "error: booking %s-%s falls outside %s-%s"
                % (clock(start), clock(end), clock(open_min), clock(close_min))
            )
    ordered = sorted(booked)
    for index in range(1, len(ordered)):
        if ordered[index][0] < ordered[index - 1][1]:
            raise UserError(
                "error: bookings %s-%s and %s-%s overlap"
                % (
                    clock(ordered[index - 1][0]),
                    clock(ordered[index - 1][1]),
                    clock(ordered[index][0]),
                    clock(ordered[index][1]),
                )
            )
    need = args.need
    if need < 5 or need > 480:
        raise UserError("error: --need must be between 5 and 480 minutes, got %d" % need)
    if args.buffer < 0 or args.buffer > 120:
        raise UserError("error: --buffer must be between 0 and 120 minutes, got %d" % args.buffer)
    block = need + args.buffer
    windows = free_windows(open_min, close_min, booked)
    fits = [(start, end) for start, end in windows if end - start >= block]
    who = args.stylist or "the stylist"
    lines = ["%s: open %s to %s, %d booked" % (who, clock(open_min), clock(close_min), len(booked))]
    if not windows:
        lines.append("  no free time at all")
    else:
        for start, end in windows:
            lines.append("  free %s-%s (%d minutes)" % (clock(start), clock(end), end - start))
    if not fits:
        lines.append(
            "  no window fits %d minutes plus a %d minute buffer" % (need, args.buffer)
        )
    else:
        starts = ", ".join(clock(start) for start, _ in fits)
        lines.append(
            "  %d minute service with a %d minute buffer fits at: %s"
            % (need, args.buffer, starts)
        )
    if args.at:
        at = parse_time(args.at, "--at")
        end = at + need
        clash = [pair for pair in booked if at < pair[1] and end > pair[0]]
        room_after = close_min - end
        if at < open_min or end > close_min:
            verdict = "NO, %s-%s is outside the working day" % (clock(at), clock(end))
        elif clash:
            verdict = "NO, %s-%s overlaps the booking %s-%s" % (
                clock(at), clock(end), clock(clash[0][0]), clock(clash[0][1])
            )
        elif room_after < args.buffer:
            verdict = "NO, only %d minutes before closing, the buffer needs %d" % (room_after, args.buffer)
        else:
            verdict = "YES, %s-%s is free, %d minutes spare after the %d minute buffer" % (
                clock(at), clock(end), room_after - args.buffer, args.buffer
            )
        lines.append("  booking at %s: %s" % (clock(at), verdict))
    return lines


def build_parser():
    parser = argparse.ArgumentParser(
        prog="salon-slots",
        description="Can this stylist really take that appointment?",
    )
    sub = parser.add_subparsers(dest="command")
    find = sub.add_parser("find", help="free windows and whether a time fits")
    find.add_argument("--open", required=True)
    find.add_argument("--close", required=True)
    find.add_argument("--booked", action="append", default=[], metavar="HH:MM-HH:MM")
    find.add_argument("--need", type=int, required=True, help="service length in minutes")
    find.add_argument("--buffer", type=int, default=10, help="minutes wanted after the service")
    find.add_argument("--stylist", help="a name, for the header line")
    find.add_argument("--at", help="a time you are about to promise, HH:MM")
    find.set_defaults(func=check)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help(sys.stderr)
        return 2
    try:
        for line in args.func(args):
            print(line)
    except UserError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
