# Jiak Jiu

A phone-first gallery of what Nick has been drinking: photos, his ratings and notes, and research on each bottle, its maker and where to buy it in Singapore.

- `wines.json` holds the log, one entry per tasting, whatever the drink. The file keeps its old name so nothing breaks.
- `img/` holds the photos (`<id>-front.jpg`, `<id>-back.jpg`) and the bottles cut out of them (`<id>-cut.webp`).
- `index.html` is the whole site; each drink opens at `#<id>`. The moving background is drawn by the script at the end of it.
- `img/chrome-grapes.webp` is the glass bunch of grapes at the top of the list, and `img/grapes-turn.avif` the same grapes from 36 angles, so they can turn. `img/jiu-glass.webp` is the 酒 in the same glass, and the icons are made from it. `tools/glass.py` draws them.
- `tools/bottle.py` cuts a bottle out of its photo and picks its page colours.

## Adding a wine

Copy an existing entry, change every field and keep `"type": "Wine"`. Then cut out the bottle and give it its colours, as below.

## Adding a drink that isn't wine

Use the same fields, with these differences:

- `type`: the drink in one or two words with a capital, such as `Beer`, `Whisky` or `Sake`. Spell it the same way each time. New types need no code change: the drink filter appears once there are two or more types.
- `wine`: the drink's name.
- `colour`, `grapes`, `vintage`, `region`, `back` and anything else that doesn't apply: leave out or leave as `""`. Empty fields don't show.
- `extra`: optional facts of its own, shown with the others, such as `"extra": {"Hops": "Citra", "Age": "12 years"}`.
- `aboutWine` and `aboutMaker`: the stories. The headings follow the type ("About the beer", "About the maker").

## The bottle and its colours

With the front photo in `img/` and the entry in `wines.json`, run:

    pip install "rembg[cpu]" pillow numpy scipy
    python3 tools/bottle.py <id>

It makes `img/<id>-cut.webp` and fills in three fields. They work for any drink, and the photo itself is not changed.

- `cut`: the cut-out bottle. Look at it before publishing. If it isn't clean, or a person shows in it, delete the field and the page uses the photo instead.
- `crop`: the sides where the photo cuts the bottle off, such as `top`, so that end fades out. Leave it as `""` for a whole bottle. If the script gets it wrong, run it again with `--crop "top bottom"`.
- `shades`: six colours that set the page's moving background and blocks, in this order: base, light, second, accent, dark, pop. Edit them by hand to match the label better. The page keeps the text readable whatever they are. Without them, the page uses the pink and green of the list.

## Scores

The number gets bolder as `rating` goes up. From 8 it glows and moves, and below 6 it is thin and grey. This happens by itself.

## Prices in the filter

The price filter uses `paid` when it starts with a number, otherwise `listed`. Both are in Singapore dollars. Entries with neither are counted as "No price yet".

Served by GitHub Pages from the `main` branch.
