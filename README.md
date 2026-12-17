[![make.fun](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/qsc985/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/qsc985/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

# Deny Everything: The Golden Retriever Sofa Cushion Contest

A golden retriever sits proudly in the middle of an exploded teal sofa
cushion, stuffing everywhere — a wig of fluff on its head, a blob on its
nose, drifts across the rug, the ripped cushion flung into the corner —
wearing a half-lidded side-eye smirk and raising one paw in denial:
wasn't me.

The image is drawn entirely by `main.py`, a pure-stdlib Python program
(no Pillow, no fonts, no external assets): it carries its own supersampling
canvas (ellipses, polygons, capsules, beziers) and its own PNG encoder
(zlib + struct), and writes one 1024x1024 PNG.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or pass an output path
ENTRY_PNG=out.png python3 main.py
```

Runs in a few seconds on a bare Python 3.13.
