# World's Worst Alarm Clock: Wake the Cat

[![make.fun](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/sw897636-web/worst-alarm-clock-wake-cat-20261217/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/sw897636-web/worst-alarm-clock-wake-cat-20261217/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

A caption-free funny image for the make.fun bounty: a frantic red alarm
clock — bells rattling, sweat flying, one glove tugging at the earmuffs —
failing completely to wake an impossibly sleepy orange cat, who smiles in
its sleep, drools a little, and calmly pushes the clock's face away with
one soft paw while the sun shines high overhead.

`main.py` is pure Python standard library: a small scanline rasterizer
(2x supersampled for anti-aliasing) plus a hand-written PNG encoder
(`zlib` + `struct`). No Pillow, no numpy, no text anywhere in the picture.

Run it with:

```sh
python3 main.py
```

It writes a 1024x1024 `entry.png` into `$MAKEFUN_OUTPUT_DIR`
(default `/output`).
