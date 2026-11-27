#!/usr/bin/env python3
"""Independently verify every published chunk, including provenance and coverage."""
from datetime import date
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def verify():
    manifest = json.loads((ROOT/'data/manifest.json').read_text())
    if not manifest['cities']:
        raise ValueError('Empty manifest')
    grand_total = 0
    grand_mapped = 0
    for city in manifest['cities']:
        seen = set()
        mapped = 0
        earliest, latest = '9999', '0000'
        assert city['url'].startswith('https://') and city['source']
        for chunk in city['chunks']:
            path = ROOT/chunk['path']
            payload = path.read_bytes()
            assert hashlib.sha256(payload).hexdigest()[:12] in path.name
            rows = json.loads(gzip.decompress(payload))
            assert len(rows) == chunk['count']
            previous_day = ''
            for key, day, lat, lon, raw, standard in rows:
                assert key and key not in seen and raw.strip() and standard.strip(), (city['id'],key)
                seen.add(key)
                assert day[:4] == str(chunk['year']) and day >= previous_day
                date.fromisoformat(day)
                previous_day = day
                assert (lat is None) == (lon is None)
                if lat is not None:
                    assert 24 < lat < 50 and -126 < lon < -65, (city['id'],key)
                    mapped += 1
            earliest = min(earliest, rows[0][1])
            latest = max(latest, rows[-1][1])
        assert (len(seen),mapped,earliest,latest) == (city['total'],city['mapped'],city['minDate'],city['maxDate'])
        assert json.loads((ROOT/'data'/city['id']/'source.json').read_text()) == city
        grand_total += len(seen)
        grand_mapped += mapped
        print(f'{city["name"]}: {len(seen):,} distinct IDs, {mapped:,} mapped')
    print(f'{len(manifest["cities"])} cities, {grand_total:,} cases, {grand_mapped:,} geolocated')


if __name__ == '__main__':
    verify()
