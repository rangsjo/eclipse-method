#!/usr/bin/env python3
"""P-002/E1: how far can two phones carried on the body reach each other in forest?

Link budget at 2.44 GHz for three phone radios, three terrains.
All radio numbers are typical values from memory, not measurements. They are
listed here so they can be argued with and changed:

  radio            TX dBm  RX sensitivity dBm  usable for Opus voice?
  BLE 1M PHY         +5          -95           yes (1 Mbit/s raw)
  BLE Coded S=8      +5         -103           probably (125 kbit/s raw)
  Wi-Fi 2.4 MCS0    +15          -90           yes

  antenna gain per phone   -3 dBi     (small, inefficient phone antennas)
  body loss per end         8 dB      (phone in a pocket; 3-15 dB reported)
  fade margin              10 dB      (multipath in forest, ~90% availability)
  antenna height          1.2 m       (chest/hip)

Path loss = two-ray ground model (free space up to the breakpoint
4*h1*h2/lambda, then 40 dB/decade) + Weissberger foliage loss
  L_f = 1.33 * f^0.284 * df^0.588   (14 m < df <= 400 m, f in GHz)
  L_f = 0.45 * f^0.284 * df         (df <= 14 m)
where df is the depth of foliage along the path.
"""

import math

F_GHZ = 2.44
LAMBDA = 0.299792458 / F_GHZ
H = 1.2
ANT_GAIN = -3.0
BODY_LOSS = 8.0
FADE_MARGIN = 10.0

RADIOS = {
    "BLE 1M": (5, -95),
    "BLE Coded S8": (5, -103),
    "Wi-Fi 2.4 MCS0": (15, -90),
}
TERRAINS = {           # share of the path that runs through foliage
    "open field": 0.0,
    "sparse forest": 0.3,
    "dense forest": 1.0,
}


def fspl(d):
    return 20 * math.log10(4 * math.pi * d / LAMBDA)


def ground(d):
    d_b = 4 * H * H / LAMBDA
    return fspl(d) if d <= d_b else fspl(d_b) + 40 * math.log10(d / d_b)


def foliage(df):
    if df <= 0:
        return 0.0
    k = F_GHZ ** 0.284
    return 0.45 * k * df if df <= 14 else 1.33 * k * df ** 0.588


def margin(d, radio, terrain, body=BODY_LOSS):
    tx, sens = RADIOS[radio]
    received = tx + 2 * ANT_GAIN - 2 * body - ground(d) - foliage(d * TERRAINS[terrain])
    return received - sens - FADE_MARGIN


def max_range(radio, terrain, body=BODY_LOSS):
    d = 1.0
    while d < 5000 and margin(d + 1, radio, terrain, body) >= 0:
        d += 1
    return d


def main():
    print(f"breakpoint distance {4 * H * H / LAMBDA:.0f} m")
    for body in (3, BODY_LOSS, 15):
        print(f"\nmax range in metres (body loss {body} dB per end, fade margin {FADE_MARGIN:g} dB)")
        print(f"{'':16}" + "".join(f"{t:>15}" for t in TERRAINS))
        for r in RADIOS:
            print(f"{r:16}" + "".join(f"{max_range(r, t, body):>15}" for t in TERRAINS))
    print("\nmargin dB at 100 m / 200 m, dense forest, body loss 8 dB:")
    for r in RADIOS:
        print(f"  {r:16} {margin(100, r, 'dense forest'):6.1f} / {margin(200, r, 'dense forest'):6.1f}")


if __name__ == "__main__":
    main()
