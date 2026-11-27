# Rat Report Atlas

Explore US municipal 311 requests about rats and rodents. Select cities, choose an inclusive date range and filter by the kind of report. The map groups nearby reports as you zoom out. The record list and CSV also include cases without coordinates.

[Open the atlas](https://murraykp.github.io/rat-report-atlas/) · [Coverage and source notes](COVERAGE.md) · [Machine-readable manifest](data/manifest.json)

![Working atlas with a national selection of 311 reports](screenshots/national-atlas.png)

[View the city-level map](screenshots/city-detail.png)

## Reading the numbers

Each row represents a municipal request. For observations explicitly labeled as rat sightings, choose **Rat sighting**. A request for bait, a report of droppings, and a mixed rodent/insect infestation carry different information. The record list and export pair the standardized type with the city's original category. In New York, the original type includes both the complaint family and descriptor.

Complaint volume depends on how people report problems and how the city accepts, classifies, and publishes requests. It cannot establish rat population size or relative prevalence across cities. Two residents can report the same incident with different request IDs. Some cities do not publish coordinates. Some archives have closed or cover different historical periods. Consult each city's coverage before interpreting changes over time.

## Reproduce the data

Requires Python 3.10 or later, system curl, and internet access to the official city services. No API keys, hosted database or paid services are required.

```sh
python3 scripts/refresh.py
python3 scripts/verify.py
python3 -m http.server 8000
```

Open [the local app](http://localhost:8000/). To refresh individual sources, pass their slugs, for example `python3 scripts/refresh.py detroit cambridge`. Adjust the number of concurrent city downloads with `--jobs`. Changes in a city's source schema can cause a refresh to fail. A successful refresh writes content-hashed annual files, updates coverage, and replaces the manifest. Publish the changed files together. The checked-in snapshot lets readers query and export without contacting city servers.

## Files and conventions

- [Primary sources](scripts/primary.py), [additional cities](scripts/secondary.py), and [Boston and Baltimore](scripts/atlantic.py) document the original municipal APIs, filters and migrations. Only published request fields are collected. Street addresses, free-text narratives and reporter information are omitted from the published dataset.
- Each city has a `data/<city>/source.json` with its publisher, official URL, notes, available dates, record and map counts, and chunk hashes embedded in the filenames.
- Each annual gzip file holds JSON arrays of `[municipal_id, open_date, latitude, longitude, original_type, normalized_type]`. IDs are unique within their city. Empty coordinates are JSON null. CSV exports use empty fields for those coordinates.
- Records without a valid coordinate pair within 100 km of the source city's center are retained and marked unmapped. The archive does not infer addresses or invent coordinates. Published coordinates are rounded to six decimal places. Some source portals represent an address or block with a shared point.
- The export uses the original city's opening date when available. For ArcGIS feeds that publish timestamps, adapters interpret the timestamp according to the source's reporting locale or date-only convention. Start and end dates are inclusive.
- [The verifier](scripts/verify.py) checks every file's hash, row count, dates, bounds, IDs, and mapped/missing reconciliation against the manifest.

## Attribution

The application and ingestion code are available under the [MIT license](LICENSE). Municipal data remains subject to the respective publisher's terms. Source links are included in each export and [the coverage table](COVERAGE.md). Vendored libraries, fonts and map boundary sources have their own notices in [vendor](vendor/).
