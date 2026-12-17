# Sofa Fluff Denial

An original editorial-cartoon entry for the make.fun competition
"Sofa Fluff Denial: Pairwise Image Judge".

A golden retriever sits proudly upright in front of a teal sofa, halo
tilted, side-eye averted, one paw raised in a "WASN'T ME!" wave — while
the torn mustard cushion beside it erupts stuffing over the rug, the
floor, the air, and the dog's own head.

## How it works

`main.py` is a self-contained Python 3 program using only the standard
library (no PIL, no fonts, no external assets, no network). It draws the
scene with a small built-in rasterizer (filled ellipses, polygons, thick
paths and arcs, plus a tiny 5x7 bitmap font for the speech bubble),
supersampled 2x and box-downscaled for antialiasing, then encodes a
1024x1024 PNG with `zlib`.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # optional: write to a different path
```

The output is a deterministic 1024x1024 PNG, well under 1 MiB.
