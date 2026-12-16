#!/usr/bin/env python3
"""P-001/E1: how often is no room free, today and without empty bookings?

Erlang's loss formula (Erlang B) gives the share of time that all N
servers are busy when requests arrive at random and a request that finds
them all busy is lost. Here the servers are the 8 meeting rooms and a
request is someone looking for a room for a meeting.

Inputs from the (invented) brief:
  - 8 rooms (P-001/O6)
  - booked 81% of the hours 9-17 Tuesday to Thursday, 58% Monday and
    Friday (P-001/O1): the carried load is 0.81 x 8 = 6.48 rooms busy on
    average at peak
  - 31% of booked rooms empty at a quarter past (P-001/O2)

Assumptions (change them and re-run):
  - Requests arrive at random (Poisson) within the peak days; Erlang B
    does not depend on how long meetings last, only on the mean.
  - Someone who finds no room gives up or goes elsewhere (lost), instead
    of waiting. People who retry later make the real picture worse.
  - Empty bookings are a fixed share of all requests; releasing them
    removes that share of the offered load and nothing else changes.
  - All rooms are interchangeable (sizes ignored: that is P-002's question).
  - Moving demand from the three peak days to the two off-peak days adds
    1.5 times as much load per off-peak day as it removes per peak day.
  - Mon/Fri have the same share of empty bookings as Tue-Thu (the walk in
    O2 does not say which days it covered).
"""

ROOMS = 8
PEAK_BOOKED, OFF_BOOKED = 0.81, 0.58
EMPTY_SHARE = 0.31


def erlang_b(load, servers):
    """Share of time (and of random arrivals) that finds all servers busy."""
    b = 1.0
    for k in range(1, servers + 1):
        b = load * b / (k + load * b)
    return b


def offered_from_carried(carried, servers):
    """Offered load A such that A * (1 - B(A, N)) equals the carried load."""
    lo, hi = carried, carried * 10 + servers
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid * (1 - erlang_b(mid, servers)) < carried:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def line(label, load):
    print(f"  {label:<58} offered {load:5.2f}  no room free {erlang_b(load, ROOMS):6.1%}")


if __name__ == "__main__":
    a_peak = offered_from_carried(PEAK_BOOKED * ROOMS, ROOMS)
    a_off = offered_from_carried(OFF_BOOKED * ROOMS, ROOMS)
    print(f"{ROOMS} rooms; carried load at peak {PEAK_BOOKED * ROOMS:.2f}, off-peak {OFF_BOOKED * ROOMS:.2f}\n")

    print("Today")
    line("Tue-Thu", a_peak)
    line("Mon/Fri", a_off)

    print("\nRelease empty bookings (share of requests removed)")
    for share in (0.15, 0.25, EMPTY_SHARE, 0.40):
        line(f"Tue-Thu, {share:.0%} of requests were empty bookings", a_peak * (1 - share))

    print("\nMove part of the Tue-Thu demand to Mon/Fri (empty bookings kept)")
    for moved in (0.10, 0.20):
        line(f"Tue-Thu, {moved:.0%} moved away", a_peak * (1 - moved))
        line(f"Mon/Fri, receiving it", a_off + a_peak * moved * 1.5)

    print("\nBoth: empty bookings released, then 10% of the rest moved")
    rest = a_peak * (1 - EMPTY_SHARE)
    line("Tue-Thu", rest * 0.9)
    line("Mon/Fri", a_off * (1 - EMPTY_SHARE) + rest * 0.1 * 1.5)

    print("\nHow many rooms would give the same 'no room free' as releasing every empty booking?")
    target = erlang_b(a_peak * (1 - EMPTY_SHARE), ROOMS)
    for n in range(ROOMS, ROOMS + 8):
        if erlang_b(a_peak, n) <= target:
            print(f"  {n} rooms with today's bookings: {erlang_b(a_peak, n):.1%} (target {target:.1%})")
            break
