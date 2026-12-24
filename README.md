# Jiak Jiu

A phone-first gallery of what Nick has been drinking: photos, his ratings and notes, and research on each bottle, its maker and where to buy it in Singapore.

- `wines.json` holds the log, one entry per tasting, whatever the drink. The file keeps its old name so nothing breaks.
- `img/` holds the photos (`<id>-front.jpg`, `<id>-back.jpg`).
- `index.html` is the whole site; each drink opens at `#<id>`. The moving background is drawn by the script at the end of it.
- `img/chrome-grapes.webp` is the glass bunch of grapes at the top of the list.

## Adding a wine

Copy an existing entry, change every field and keep `"type": "Wine"`.

## Adding a drink that isn't wine

Use the same fields, with these differences:

- `type`: the drink in one or two words with a capital, such as `Beer`, `Whisky` or `Sake`. Spell it the same way each time. New types need no code change: the drink filter appears once there are two or more types.
- `wine`: the drink's name.
- `colour`, `grapes`, `vintage`, `region`, `back` and anything else that doesn't apply: leave out or leave as `""`. Empty fields don't show.
- `extra`: optional facts of its own, shown with the others, such as `"extra": {"Hops": "Citra", "Age": "12 years"}`.
- `aboutWine` and `aboutMaker`: the stories. The headings follow the type ("About the beer", "About the maker").

## Prices in the filter

The price filter uses `paid` when it starts with a number, otherwise `listed`. Both are in Singapore dollars. Entries with neither are counted as "No price yet".

Served by GitHub Pages from the `main` branch.
