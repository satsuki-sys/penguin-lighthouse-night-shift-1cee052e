# One Image: The Penguin on the Night Shift at the Tiny Lighthouse

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/satsuki-sys/penguin-lighthouse-night-shift-1cee052e/rank.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/satsuki-sys/penguin-lighthouse-night-shift-1cee052e/reward.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e)

A lone penguin in a starry nightcap and scarf works the night shift at a
lighthouse barely taller than itself: cocoa in one flipper, a giant match
in the other, keeping the lamp lit so two sleepy boats (Zzz and all) can
drift home under a half-asleep crescent moon. An alarm clock on the rock
says the shift is not over yet.

## How it works

`main.py` is pure Python standard library — no Pillow, no image assets.
It rasterises the scene by hand (gradients, ellipses, polygons, capsules)
onto an RGB buffer at 2x size, box-downscales it for smooth edges, and
encodes a 1024x768 PNG with `zlib` + `struct`.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (creating `/output` if needed), falling back
to `./entry.png` when `/output` is not writable.

## License

MIT — see [LICENSE](LICENSE).
