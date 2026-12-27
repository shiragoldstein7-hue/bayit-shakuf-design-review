# Bayit Shakuf (בית שקוף)

A free, non-profit site that makes home prices all over Israel open to everyone, in English and Hebrew. Live preview: https://claude.ai/artifact/UoDgwYeSUsojzszvMnyJeK

## What is here

- `site/`: the site itself. `index.html` is the whole page; the JSON files are its data (sales, map and schools per neighborhood). This is the source of truth.
- `design/directions/`: an earlier page of design directions.
- `tools/`: the scripts and source copies that make the data files.

To look at the site locally, run `python3 -m http.server` inside `site/` and open the address it prints. Saving rent reports only works on the live page.

## Rebuilding the data

    cd tools/bs
    mkdir -p out && tar -xzf lots.tgz && gunzip -k ../nat/bs.csv.gz
    python3 build2.py    # out/sales-*.json
    python3 maps.py      # out/map-*.json, schools (needs pyproj and ../hey/sch.json)

### The rest of Israel

`tools/il/` makes `site/places.json` (1,144 towns with small towns, moshavim and kibbutzim; 2,440 neighborhoods), `site/prices.json` (rough prices and position of each place, for the map of Israel) and `site/il/*.json` (1.76 million sales since 2015, or since 1998 in towns with fewer than 400 sales, about 106 MB). `site/il/` is build output and is not kept here, so a fresh copy shows only Beit Shemesh until you build it:

    cd tools/il
    TAX=<folder with the tax files, one CSV per city> GM=<GovMap file, .parquet> python3 build.py
    python3 blocks.py <zip of the data.gov.il land blocks "sub_gush_all">    # aux/gush.pkl: which town a land block is in
    SITE=../../site python3 assemble.py    # out/places.json, out/prices.json and out/il/, copy them into site/
    TAX=<same folder> python3 ../bs/dayoff.py    # before assemble.py: drops Beit Shemesh copies of a sale dated a day early (build.py does it for the rest)
    python3 ../bs/kablan.py                # after dayoff.py, before assemble.py: marks Beit Shemesh homes sold while the builder was still selling as new (rule in runs.py; build.py does it for the rest)
    python3 eden.py                        # last, on site/: gives Givot Eden its own page (the lists file its sales under other towns)
    TAX=<same folder> python3 ../bs/twins.py    # after eden.py: site/twins.json, plots where one address may hold two buildings
    python3 natmap.py <Natural Earth geojson folder> out/il ../../site ../../site/natmap.json    # coast, lakes and roads behind the map of Israel

`names.py` and `lex.json` make the English names. Where the sources have no building year, new and second-hand sales cannot be told apart, and the site shows them together as "All sales".

`tools/hey/sch.json` (Education Ministry list) is left out because many kindergarten names are a person's name. `tools/mm/` matches lots to official Mechir LaMishtaken projects; its map file is the Housing Ministry layer `gis_dira.zip` on data.gov.il. `tools/review/` holds the browser checks; they need a local server for `site/` on port 8774, and `FONT_DIR` set to a `node_modules` folder holding the `@fontsource-variable` fonts.

## Sources

- Sale records: Israel Tax Authority, through the open archive Girsaot LaAm (over.org.il), dataset `fd06f5ae-8a4f-4120-b275-8a514ad23499`, to September 2026. Lots and addresses are from the same archive.
- Addresses, floors and about 2,600 more sales: the GovMap sales list, through the same archive, dataset `4174aac2-c8b2-443e-9425-3773ce47c8da`, copy of 4 December 2026. `tools/govmap/extract.py` cuts it down to Beit Shemesh and `tools/bs/link.py` matches it to the tax file.
- Mechir LaMishtaken projects and prices: Ministry of Construction and Housing, data.gov.il.
- Schools: Ministry of Education, data.gov.il.
- Rents: Central Bureau of Statistics table 4.9 (17 big cities and 6 districts); nadlan.gov.il for RBS Alef. `tools/rents/build.py` reads the table and the data.gov.il list of localities, which says which district a town is in.
- RBS Alef map, shuls and stops: © OpenStreetMap contributors (ODbL).
- Photo credits are shown on the site.

"First sale", "from the kablan" and "Mechir LaMishtaken" are worked out from the records, not stated in them. The site's About page explains how.

## Streets and buildings behind the maps

`site/bm/` (about 55 MB) is build output and is not kept here. It comes from [Overture Maps](https://docs.overturemaps.org/attribution/) (OpenStreetMap contributors and other open sources). In `tools/bm/`: `overture.py` downloads Israel (run once each for `transportation segment`, `buildings building`, `base land_use`, `base land`, `base water`; its last argument is the list of columns), `pack.py` cuts it to what is near the recorded sales, and `bundle.py` joins the result into `site/bm/`.

`tiles.py` (needs `scipy`, `shapely`) makes `site/tl/` (25 MB): roads, streets, parks, sea and town shapes for the map of Israel at every zoom.

## Prices shared by buyers

The `#paid` page asks buyers what they paid. It never asks for a name, street, building or day. Reports go in `paid/<viewer id>`, the owner's decisions in `paidreview/<viewer id>`, and only rounded group prices of 3 or more people in `paidstats/now`. The database rules must hold: `paid` and `paidreview` read and write `admin`; `paid/{self}` read `view`, write `interact`; `paidstats` read `view`, write `admin`. On claude.ai only the owner and invited people can save, so the public sees a "not open yet" note. `tools/review/paid.js` checks all of this.

## Finding any address

`tools/ad/build.py` makes `site/ad/` (7 MB): every town and street in Israel with other spellings, and 274,000 house numbers with their place. Its inputs are listed at the top of the file. `ds.py <resource id> <file>` downloads the data.gov.il lists: streets `9ad3862c-8391-4b2f-84a4-2d4c68625f4b`, other spellings `bf185c7f-1a4e-4662-88c5-fa118a244bda`, Beer Sheva house numbers `66755b06-bf71-4e4e-989b-e6ee98cffb68`. A number that is not listed is placed between its neighbors, usually within 6 metres and 9 times out of 10 within 28 (tested by hiding each known number).

## Share page and WhatsApp cards

`docs/` is the share page (GitHub Pages: branch `main`, folder `/docs`). Chat apps read its picture and text, and people who open it go straight to the site. English is `/`, Hebrew is `/he/`. `tools/card/share.js` makes the wide pictures (1200x630, save as JPG under 300 KB in `docs/`) and `tools/card/night.js` the tall ones to attach by hand. Both need `FONT_DIR` and the built `site/tl/`.
