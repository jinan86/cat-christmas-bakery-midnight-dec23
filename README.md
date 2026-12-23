# A Cat Secretly Running a Christmas Bakery

![make.fun competition](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf.svg)
![rank](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/jinan86/cat-christmas-bakery-midnight-dec23/rank.svg)
![reward](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/jinan86/cat-christmas-bakery-midnight-dec23/reward.svg)

Entry for the [make.fun competition](https://make.fun/c/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf): a stdlib-only Python program that procedurally draws one original picture and writes it to `/output/entry.png`, honouring `MAKEFUN_OUTPUT_DIR` when set.

"Shhh! Midnight Bakery" — at exactly midnight, behind a CLOSED sign and a snowy window, a ginger cat in a chef hat and apron is caught running the Christmas bakery alone: one floury paw on the rolling pin, the other raised in a shush, wide eyes on the viewer. Around it, the brick oven glows with mince pies on the hearth, a gingerbread house and gingerbread man wait on the flour-dusted counter, string lights and holly garlands warm the room, and a mouse accomplice in its own tiny chef hat keeps watch by the flour sack.

The image is rendered at 2x with hand-built vector shapes and box-downsampled to a deterministic 1024x1024 PNG (byte-identical on every run), with a `validate()` gate check for format, dimensions, size and chunk integrity.

Run it with:

```sh
python3 main.py
```
