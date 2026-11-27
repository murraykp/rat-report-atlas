#!/usr/bin/env python3
"""Rebuild one or all cities directly from municipal APIs, then publish a manifest."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from primary import CITIES as PRIMARY
from secondary import CITIES as SECONDARY
from atlantic import CITIES as ATLANTIC

CITIES = {**PRIMARY, **SECONDARY, **ATLANTIC}
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'


def valid_coords(lat, lon, center):
    try:
        lat, lon = float(lat), float(lon)
    except (ValueError, TypeError):
        return None, None
    # Continental city reports. Qualify against the source city to catch swapped
    # coordinates, 0/0 and stray coordinates hundreds of miles from the service area.
    distance = math.hypot((lat-center[0])*111, (lon-center[1])*111*math.cos(math.radians(center[0])))
    return (round(lat, 6), round(lon, 6)) if distance <= 100 else (None, None)


def build_city(city_id):
    config = CITIES[city_id]
    output = DATA / city_id
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as workspace:
        db = sqlite3.connect(Path(workspace)/'requests.sqlite')
        db.execute('CREATE TABLE records(id TEXT PRIMARY KEY, date TEXT, lat REAL, lon REAL, original TEXT, kind TEXT)')
        count = 0
        for record_id, day, lat, lon, original, kind in config['fetch']():
            if not record_id or not day or not original or not kind:
                raise ValueError(f'Missing required field in {city_id}: {(record_id, day, original, kind)}')
            day = date.fromisoformat(str(day)[:10]).isoformat()
            lat, lon = valid_coords(lat, lon, config['center'])
            db.execute('INSERT OR IGNORE INTO records VALUES(?,?,?,?,?,?)',
                       (str(record_id), day, lat, lon, original, kind))
            count += 1
        if count == 0:
            raise ValueError(f'{city_id} returned no rows')
        db.commit()
        total, mapped, start, end = db.execute('SELECT count(*),count(lat),min(date),max(date) FROM records').fetchone()
        chunks = []
        for year in range(int(start[:4]), int(end[:4])+1):
            rows = db.execute('SELECT * FROM records WHERE date>=? AND date<? ORDER BY date,id',
                              (f'{year}-01-01',f'{year+1}-01-01')).fetchall()
            if not rows:
                continue
            payload = gzip.compress(json.dumps(rows, separators=(',', ':'),ensure_ascii=False).encode(), compresslevel=7, mtime=0)
            filename = f'{year}-{hashlib.sha256(payload).hexdigest()[:12]}.json.gz'
            (output/filename).write_bytes(payload)
            chunks.append({'year':year,'path':f'data/{city_id}/{filename}','count':len(rows)})
        meta = {k:v for k,v in config.items() if k != 'fetch'}
        meta.update(id=city_id,minDate=start,maxDate=end,total=total,mapped=mapped,
                    repeatedIds=count-total,chunks=chunks,refreshed=datetime.now(timezone.utc).date().isoformat())
        path=output/'source.json'
        temp=path.with_suffix('.tmp')
        temp.write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
        temp.replace(path)
        db.close()
        print(f'{city_id}: {total:,} records, {mapped:,} geolocated, {start} to {end}',flush=True)


def manifest():
    files = sorted(DATA.glob('*/source.json'))
    cities = sorted((json.loads(p.read_text()) for p in files),key=lambda c:c['name'])
    today = datetime.now(timezone.utc).date().isoformat()
    target = DATA/'manifest.json'
    temp = target.with_suffix('.tmp')
    temp.write_text(json.dumps({'updated':today,'cities':cities},ensure_ascii=False,indent=2)+'\n')
    temp.replace(target)
    coverage = [
        '# Municipal coverage', '',
        f'Snapshot assembled {today}. Dates below are the first and last qualifying records in each published source. A city may have internal gaps.',
        '', '| City | First request | Latest request | Requests | Mapped | Unmapped |',
        '|---|---|---|---:|---:|---:|',
    ]
    for city in cities:
        coverage.append(f'| {city["name"]}, {city["state"]} | {city["minDate"]} | {city["maxDate"]} | {city["total"]:,} | {city["mapped"]:,} | {city["total"]-city["mapped"]:,} |')
    coverage += ['', '## Sources and inclusion rules', '']
    for city in cities:
        coverage += [f'**{city["name"]}, {city["state"]}.** {city["notes"]} [{city["source"]}](<{city["url"]}>)', '']
    (ROOT/'COVERAGE.md').write_text('\n'.join(coverage))
    # Content-hashed files let viewers safely finish using the previous manifest until the next deployment.
    for city in cities:
        keep = {file['path'] for file in city['chunks']}
        for chunk in (DATA/city['id']).glob('*.json.gz'):
            if str(chunk.relative_to(ROOT)) not in keep:
                chunk.unlink()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cities', nargs='*', help='City slugs. Defaults to all sources.')
    parser.add_argument('--jobs',type=int,default=3)
    args=parser.parse_args()
    selected=args.cities or list(CITIES)
    if set(selected)-CITIES.keys():
        parser.error(f'Unknown city. Choices: {", ".join(CITIES)}')
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for result in pool.map(build_city,selected):
            pass
    manifest()
