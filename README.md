# salon-slots

Can this stylist really take that appointment? Give the tool the day's bookings, the service length and the buffer you want, and it returns the free windows, the start times that actually fit, and a straight yes or no for a time you are about to promise a customer.

One Python file, no dependencies, no network, no clock reads, and nothing stored.

## The problem

Razorpay's Fix My Itch list carries two of these in **Beauty & Personal Care**: "Why don't salon bookings guarantee your preferred stylist?", itch score 62, and "Why do confirmed salon appointments still involve 30-minute waits?", itch score 66. Checked on the live list on **2026-12-31** (`razorpay.com/m/fix-my-itch`, ALL PROBLEMS, Beauty & Personal Care filter).

The list is curated by Razorpay from what people submitted. The scores are theirs, not a demand survey, and this repo does not claim the problem is big or that anyone asked for this tool. These are the two lowest scores in that filter, and the README says so.

A reception desk promises a stylist and a time from memory, and the promise breaks when the previous service runs over. This tool answers the only question that matters before you say yes: is that window really free, and is there room for the buffer.

## What it does

```
python3 salon_slots.py find --open 10:00 --close 20:00 \
  --booked 10:00-11:00 --booked 12:30-13:15 --booked 15:00-16:30 \
  --need 45 --buffer 10 [--stylist "Rita"] [--at 16:30]
```

`--booked` can be repeated for each appointment already on the book. `--need` is the service length in minutes, `--buffer` the gap wanted after it (default 10). `--at` is a time you are about to promise, and it gets a yes or a no with the reason.

Nothing else: no calendar, no customers, no prices, no history.

## Quick start

```
$ python3 salon_slots.py find --stylist "Rita" --open 10:00 --close 20:00 --booked 10:00-11:00 --booked 12:30-13:15 --booked 15:00-16:30 --need 45 --buffer 10
Rita: open 10:00 to 20:00, 3 booked
  free 11:00-12:30 (90 minutes)
  free 13:15-15:00 (105 minutes)
  free 16:30-20:00 (210 minutes)
  45 minute service with a 10 minute buffer fits at: 11:00, 13:15, 16:30
$ python3 salon_slots.py find --stylist "Rita" --open 10:00 --close 20:00 --booked 10:00-11:00 --booked 12:30-13:15 --booked 15:00-16:30 --need 45 --at 16:30
Rita: open 10:00 to 20:00, 3 booked
  free 11:00-12:30 (90 minutes)
  free 13:15-15:00 (105 minutes)
  free 16:30-20:00 (210 minutes)
  45 minute service with a 10 minute buffer fits at: 11:00, 13:15, 16:30
  booking at 16:30: YES, 16:30-17:15 is free, 155 minutes spare after the 10 minute buffer
$ python3 salon_slots.py find --stylist "Rita" --open 10:00 --close 20:00 --booked 10:00-11:00 --booked 12:30-13:15 --booked 15:00-16:30 --need 45 --at 16:45
Rita: open 10:00 to 20:00, 3 booked
  free 11:00-12:30 (90 minutes)
  free 13:15-15:00 (105 minutes)
  free 16:30-20:00 (210 minutes)
  45 minute service with a 10 minute buffer fits at: 11:00, 13:15, 16:30
  booking at 16:45: YES, 16:45-17:30 is free, 140 minutes spare after the 10 minute buffer
$ python3 salon_slots.py find --stylist "Rita" --open 10:00 --close 20:00 --booked 10:00-11:00 --booked 12:30-13:15 --booked 15:00-16:30 --need 45 --at 12:00
Rita: open 10:00 to 20:00, 3 booked
  free 11:00-12:30 (90 minutes)
  free 13:15-15:00 (105 minutes)
  free 16:30-20:00 (210 minutes)
  45 minute service with a 10 minute buffer fits at: 11:00, 13:15, 16:30
  booking at 12:00: NO, 12:00-12:45 overlaps the booking 12:30-13:15
```

## What the output means

- **Free windows** are the gaps between bookings, within the working day.
- **Fits at** lists the start time of every window long enough for the service plus the buffer. It does not try to pack several services into one window.
- **Booking at HH:MM** answers three ways: `NO` outside the working day, `NO` when it overlaps a booking (naming that booking), `NO` when the buffer does not fit before closing, otherwise `YES` with the minutes left over after the buffer.
- Bookings that overlap each other, or fall outside the working day, are refused rather than quietly merged: a book that already has a clash is a book to fix first.

## Limits

- **It only knows the bookings you type.** Nothing is read from a calendar, a POS or a phone, and nothing is written back. A booking taken somewhere else will not appear here.
- One stylist at a time. There is no chair or room constraint, so two stylists cannot be planned together in one run.
- Whole minutes only, no seconds, one timezone, no overnight opening hours: closing time must be after opening time on the same day.
- The buffer is a single number for the whole day, not per service type, and it is not a cleaning or turnover model.
- It says whether a time is free, not whether the customer will turn up.
- Python 3.9 or newer. No third-party packages.

## Landscape, checked 2026-12-31

None of these were used, tested or compared; they are what a search for this problem turns up, so that nobody mistakes this repo for the only option.

- **Salon booking platforms** such as Fresha, Zenoti and Salonist, which hold the calendar, take online bookings and handle staff schedules.
- **Generic calendar apps**, which show the day but do not know service lengths or buffers.
- **Paper appointment books**, which is what many small salons still use.

Those are systems of record. This is a one-command check you can run before promising a slot, with no account, no syncing and nothing to set up.

## Tests

```
python -m unittest -v
```

17 tests, standard library only. They cover the free windows and fit list, a zero buffer, a service too long for any window, a fully booked day, and each verdict: yes with spare time, no because of an overlap, no outside the working day, no because the buffer does not fit. They also cover a bad time, closing before opening, a malformed booking, a booking that ends before it starts, a booking outside the day, overlapping bookings, a service or buffer out of range, and no command at all.

CI runs the same suite on ubuntu-24.04 and windows-latest with Python 3.9 and 3.13.

## License

MIT. Copyright (c) 2026 Mehul Jhabak.
