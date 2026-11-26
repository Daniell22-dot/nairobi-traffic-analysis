# Data provenance register

This project does not ship fabricated traffic data. Every input is downloaded from the source below by `pipeline.py` and cached under `data/raw/`.

## OpenStreetMap road network

- Provider: OpenStreetMap contributors
- Access: `https://api.openstreetmap.org/api/0.6/map?bbox=west,south,east,north`
- Method: `python pipeline.py fetch-osm`, tiled at 0.02° increments over `STUDY_BBOX`
- Licence: Open Database License (ODbL) 1.0 — `https://www.openstreetmap.org/copyright`
- Selection: ways tagged `highway` in motorway, trunk, primary, secondary, tertiary and their link classes
- Attributes used: `osm_id`, `name`, `ref`, `highway`, `maxspeed`, `lanes`, `oneway`, geometry
- Known issues: coverage reflects mapper activity; `maxspeed` is often absent; road class defaults are documented in `outputs/analysis_summary.json`

Attribution must be retained in any derivative map or report: "Contains data © OpenStreetMap contributors, available under ODbL."

## Nairobi boda-boda GPS trips

- Title: Nairobi Motorcycle Transit Comparison Dataset: Fuel vs. Electric Vehicle Performance Tracking (2023)
- Authors: Martin Kitetu, Alois Mbutura, Halloran Stratford, MJ Booysen
- DOI: `10.17632/nv3rkn24zv.1`
- Landing page: `https://data.mendeley.com/datasets/nv3rkn24zv/1`
- Metadata API: `https://data.mendeley.com/public-api/datasets/nv3rkn24zv`
- Licence: CC BY 4.0
- Files used: baseline and transition trip CSVs
- Period: 13–26 November 2023 and 10–21 December 2023, East Africa Time (UTC+3)
- Fields used: start date/time, start/end coordinates, average speed, moving speed, maximum speed, distance, duration
- Privacy: rider identifiers are hashed with SHA-256 in generated layers
- Known issues: motorcycle-taxi speeds are a proxy for traffic conditions; the first and last trips of each day have redacted coordinates; speed samples reflect where riders actually travelled

Citation: Kitetu, M., Mbutura, A., Stratford, H. & Booysen, M.J. (2025). *Nairobi Motorcycle Transit Comparison Dataset: Fuel vs. Electric Vehicle Performance Tracking (2023)*. Mendeley Data, V1, DOI 10.17632/nv3rkn24zv.1.

## Deliberately not included

- Uber Movement Nairobi speeds: the original public download endpoint returns 404; extracts are not archived by the publisher.
- World Bank / Ma3Route speed and crash datasets: access is mediated by the Development Data Partnership or microdata registration, so they cannot be reproduced automatically here.
- TomTom, HERE and commercial Nairobi traffic products: proprietary terms prevent redistribution.
- All data previously stored in `data/raw/` and `data/processed/` at project start: synthetic values from the classroom exercise, now preserved only in `legacy/` for reference.
