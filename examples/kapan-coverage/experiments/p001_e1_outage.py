#!/usr/bin/env python3
"""P-001/E1: how long is the audio gone after a coverage fade of d seconds?

Monte Carlo model of the user-visible outage, using the timings read from
the actual sources Kåpan runs on (2026-12-01):

  livekit-client 2.21.0 (client/package-lock.json)
    - reconnect only starts when the signal ping times out or a PC reaches
      'failed' (src/room/RTCEngine.ts:578, handleDisconnect)
    - retry delays: 0, 0.3, 1.2, 2.7, 4.8, then 7 s x5; + U(0,1) s jitter from
      the 3rd retry; after 10 attempts it gives up and emits Disconnected
      (src/room/DefaultReconnectPolicy.ts)
    - websocketTimeout 15 s per attempt (src/room/defaults.ts)
  livekit-server v1.13.11 (infra uses livekit-server:latest)
    - pingInterval 5 s, pingTimeout 15 s (pkg/rtc/participant.go:92-93)
  Kåpan client
    - on Disconnected: setState("idle"), no automatic rejoin
      (client/src/useChannel.ts:82)

Assumptions (not measured, change them and re-run):
  - The fade is total: no packets at all for d seconds, then the link returns
    with the same IP address.
  - Detection: the client's ping timeout fires 15 s after the last pong;
    the last pong arrived U(0,5) s before the fade started.
  - Without a reconnect, media resumes R0 s after the link returns.
  - A reconnect that starts after the fade has ended takes R s.
  - 'fast-fail': an attempt made during the fade fails at once (no network).
    'hang': it blocks for the 15 s websocket timeout; if the fade ends while
    it is blocked, it succeeds after TCP's next SYN retry (~U(0,3) s) plus R.
"""

import random
import statistics

PING_INTERVAL = 5.0
PING_TIMEOUT = 15.0
DELAYS = [0, 0.3, 1.2, 2.7, 4.8, 7, 7, 7, 7, 7]
WS_TIMEOUT = 15.0
R0 = 0.3   # media resume without reconnect (assumed)
R = 1.5    # resume after reconnect on a weak link (assumed)


def outage(d, mode, rng):
    """Seconds from fade start until audio flows again; None = permanent."""
    t_detect = PING_TIMEOUT - rng.uniform(0, PING_INTERVAL)
    if d < t_detect:
        return d + R0
    t = t_detect
    for k, delay in enumerate(DELAYS):
        t += delay + (rng.uniform(0, 1) if k >= 2 else 0)
        if t >= d:                       # link is back when this attempt starts
            return t + R
        if mode == "hang":
            if d < t + WS_TIMEOUT:       # link returns while attempt is blocked
                return d + rng.uniform(0, 3) + R
            t += WS_TIMEOUT
    return None                          # gave up: Disconnected -> idle, no rejoin


def main():
    rng = random.Random(6)
    fades = [1, 3, 5, 8, 10, 12, 15, 20, 30, 45, 60, 90, 120, 240]
    for mode in ("fast-fail", "hang"):
        print(f"\nmode={mode}  (R0={R0}s, R={R}s)")
        print(f"{'fade s':>7} {'median extra s':>15} {'p90 extra s':>12} {'P(permanent)':>13}")
        for d in fades:
            res = [outage(d, mode, rng) for _ in range(20000)]
            alive = [r - d for r in res if r is not None]
            perm = 1 - len(alive) / len(res)
            med = statistics.median(alive) if alive else float("nan")
            p90 = sorted(alive)[int(0.9 * len(alive))] if alive else float("nan")
            print(f"{d:>7} {med:>15.1f} {p90:>12.1f} {perm:>13.0%}")


if __name__ == "__main__":
    main()
