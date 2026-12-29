# Indicator Map — Methodology & Reproduction

## Purpose
This exhibit visualizes publicly reported fire safety inspection findings as a geographic indicator map. It is a selective sample drawn from publicly available council inspection records.

## Sampling methodology
**Selective sample.** Inclusion reflects public data availability, not selection criteria. Sites are anonymized (S-01 through S-08). No street names, property identifiers, or owner names are shown.

## Indicator-only framing
Bubbles show documented deficiency counts by category. This is an indicator only. It is not an allegation, conclusion, or ranking of properties or owners. Filters are reader-controlled; no correlation is pre-assembled by the exhibit.

## Design parameters
- Anonymized site IDs (S-01 through S-08)
- Four category filters: alarm, sprinkler, e-bike, panel
- Bubble colour = category; bubble size = documented deficiency count
- No revenue, valuation, or ownership layer on the map (those registers are listed only as external references)
- Standalone HTML — opens from `file://`; only Leaflet CDN and OpenStreetMap tiles are loaded at runtime

## Reproduction
1. Open `map_exhibit.html` in any modern browser (double-click or File → Open).
2. No server, no build step, no local dependencies.
3. Leaflet 1.9.4 loads from the unpkg CDN; map tiles load from OpenStreetMap.
4. Toggle the four checkboxes to show or hide categories. Click a bubble for the anonymized site ID, category, and count.

## Placeholder: regenerate markers from a public council CSV

```python
"""Placeholder regenerator for the indicator-map marker dataset.

If a public council CSV of inspection findings were supplied, this function
would map rows into the anonymized {id, lat, lon, cat, n} records used by
map_exhibit.html. It does not fetch any network resource. Pass a local path.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable


CATEGORY_MAP = {
    "alarm": "alarm",
    "isolated alarm": "alarm",
    "sprinkler": "sprinkler",
    "booster": "sprinkler",
    "e-bike": "e-bike",
    "ebike": "e-bike",
    "panel": "panel",
    "fire panel": "panel",
}


def regenerate_markers_from_csv(
    csv_path: str | Path,
    *,
    id_prefix: str = "S-",
) -> list[dict]:
    """Read a local public-council CSV and return marker dicts.

    Expected columns (flexible names): latitude/lat, longitude/lon/lng,
    category/type, deficiency_count/n/count. Coordinates must already be
    present in the public file or geocoded offline by the caller. Site IDs
    are reassigned sequentially so street addresses never appear in output.

    This is a placeholder: wire column names to the actual published schema
    when a CSV is available. Returns [] if the file is missing.
    """
    path = Path(csv_path)
    if not path.is_file():
        return []

    markers: list[dict] = []
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for i, row in enumerate(reader, start=1):
            lat = row.get("latitude") or row.get("lat")
            lon = row.get("longitude") or row.get("lon") or row.get("lng")
            raw_cat = (row.get("category") or row.get("type") or "").strip().lower()
            cat = CATEGORY_MAP.get(raw_cat)
            n_raw = row.get("deficiency_count") or row.get("n") or row.get("count") or "1"
            if lat is None or lon is None or cat is None:
                continue
            markers.append(
                {
                    "id": f"{id_prefix}{i:02d}",
                    "lat": float(lat),
                    "lon": float(lon),
                    "cat": cat,
                    "n": int(n_raw),
                }
            )
    return markers


def markers_to_js_array(markers: Iterable[dict]) -> str:
    """Serialize marker dicts as a JS array literal for pasting into the HTML."""
    parts = []
    for m in markers:
        parts.append(
            "{"
            f'id:"{m["id"]}",lat:{m["lat"]},lon:{m["lon"]},'
            f'cat:"{m["cat"]}",n:{m["n"]}'
            "}"
        )
    return "[\n" + ",\n".join(parts) + "\n]"


if __name__ == "__main__":
    # Example only — supply a local CSV path when one exists.
    demo = regenerate_markers_from_csv("council_fire_safety_public.csv")
    print(markers_to_js_array(demo) if demo else "[]  # no CSV supplied")
```

## External source URLs

| Source | URL | What it provides |
| --- | --- | --- |
| City of Sydney — Annual fire safety statement / inspections | https://www.cityofsydney.nsw.gov.au/property-tree-maintenance/register-annual-fire-safety-statement | Public guidance on AFSS lodging and council fire safety inspections |
| City of Sydney Meetings portal | https://meetings.cityofsydney.nsw.gov.au/ | Published council and committee agendas, decisions, and attachments |
| Fire Safety Reports issue listing (example) | https://meetings.cityofsydney.nsw.gov.au/ieIssueDetails.aspx?IId=36798&Opt=3 | Public Fire Safety Reports agenda items and linked inspection PDFs |
| FRNSW building fire safety publications | https://www.fire.nsw.gov.au/fire-safety/building-fire-safety/publications | Public fire safety guidelines, position statements, and forms |
| Australian Business Register (ABR) | https://abr.business.gov.au/ | Public business name / ABN search |
| ASIC Connect company search | https://connectonline.asic.gov.au/ | Public company and organisation register search |
| Valuer General NSW Valuation Portal | https://valuation.property.nsw.gov.au/ | Public land value search tools |
| NSW Government — How to find land values | https://www.nsw.gov.au/housing-and-construction/land-values-nsw/how-to-find-land-values-nsw | Guidance for using Valuer General land value searches |

## Caption (as displayed)
Selective sample of publicly reported inspection findings. Indicator only. Not an allegation. Inclusion reflects public data availability, not selection criteria. Educational and research purposes only.

## AI-assistance disclosure
Compiled with AI-based research assistance — verify all citations against primary sources before relying on them.

## Disclaimer
Educational and research purposes only. Indicator only. Not an allegation. Selective sample based on public data availability, not selection criteria. Compiled with AI-based research assistance — verify all citations against primary sources before relying on them. Not intended to be defamatory or allegationary.
