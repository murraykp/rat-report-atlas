"""Individual municipal 311 requests from Analyze Boston and Open Baltimore."""

import csv
from datetime import datetime, timezone
import io
import re
import subprocess
from tempfile import TemporaryFile
from zoneinfo import ZoneInfo

from sources_common import get_json


BOSTON = "https://data.boston.gov"
CKAN = BOSTON + "/api/3/action/"
BOSTON_TYPES = {
    "Rodent Activity": "Rodent complaint",
    "Rat Bite": "Rat bite",
    "Rat Activity": "Rat complaint",
}


def _coordinates(lat, lon):
    try:
        return float(lat), float(lon)
    except (TypeError, ValueError):
        return None, None


def _legacy_csv(resource):
    # Some annual files (2011 and 2014 at launch) contain rows in the
    # city's CSV even though the corresponding CKAN DataStore table is empty.
    # A temporary download allows curl to retry without repeating partial CSV.
    with TemporaryFile() as raw:
        subprocess.run(
            ["curl", "--fail", "--silent", "--show-error", "--location",
             "--compressed", "--max-time", "180", "--retry", "3", resource["url"]],
            stdout=raw, check=True,
        )
        raw.seek(0)
        with io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["type"] in ("Rodent Activity", "Rat Bite"):
                    yield row


def _boston_rows(resource, id_field, date_field, category):
    legacy = category == "type"
    if legacy and not resource["datastore_active"]:
        yield from _legacy_csv(resource)
        return
    categories = "('Rodent Activity','Rat Bite')" if legacy else "('Rat Activity')"
    # IDs originate in CKAN's municipal package metadata.
    table = resource["id"]
    if not re.fullmatch(r"[0-9a-f-]{36}", table):
        raise ValueError(f"Invalid Boston resource ID {table!r}")
    sql = (f'SELECT "_id",{id_field},{date_field},latitude,longitude,{category} '
           f'FROM "{table}" WHERE {category} IN {categories} ')
    last_id = 0
    page_size = 5000
    while True:
        query = sql + f'AND "_id" > {last_id} ORDER BY "_id" LIMIT {page_size}'
        rows = get_json(CKAN + "datastore_search_sql", {"sql": query})["result"]["records"]
        if not rows and not last_id and legacy:
            result = get_json(CKAN + "datastore_search", {"resource_id": table, "limit": 0})
            if result["result"]["total"] == 0:
                yield from _legacy_csv(resource)
                return
        yield from rows
        if len(rows) < page_size:
            return
        last_id = int(rows[-1]["_id"])


def boston():
    resources = get_json(CKAN + "package_show", {"id": "311-service-requests"})["result"]["resources"]
    selected = []
    for resource in resources:
        name = (resource.get("name") or "").strip()
        if name.casefold() == "311 service requests - new system":
            selected.append((True, resource))
        elif re.fullmatch(r"311 service requests - \d{4}", name, flags=re.I):
            selected.append((False, resource))
    if not selected:
        raise ValueError("Analyze Boston did not list any recognized 311 resources")
    # Both systems operate during the migration. Preserve their distinct city
    # case IDs. refresh.py also deduplicates IDs that appear in multiple feeds.
    for new_system, resource in selected:
        id_field, date_field, category = (
            ("case_id", "open_date", "service_name") if new_system
            else ("case_enquiry_id", "open_dt", "type")
        )
        for row in _boston_rows(resource, id_field, date_field, category):
            if not row[id_field] or not row[date_field]:
                raise ValueError(f"Boston request lacks a case identifier or date in {resource['id']}")
            yield [str(row[id_field]), row[date_field][:10],
                   *_coordinates(row["latitude"], row["longitude"]),
                   row[category], BOSTON_TYPES[row[category]]]


BALTIMORE = "https://services1.arcgis.com/UWYHeuuJISiGmgXx/ArcGIS/rest/services"
BALT_PREFIX = "311_Customer_Service_Requests"
BALT_TYPES = {
    "HCD-Rodents": "Rodent complaint",
    "SW-Rat Rubout": "Rat service",
    "SW-Rat Rubout Follow-up": "Rat service",
}
BALT_FILTER = "SRType IN ('HCD-Rodents','SW-Rat Rubout','SW-Rat Rubout Follow-up')"
EASTERN = ZoneInfo("America/New_York")


def _baltimore_layers():
    # 2004–2022 occupy separate layers of Yearly; subsequent annual files
    # are independent feature services. The current service rolls forward.
    directory = get_json(BALTIMORE, {"f": "json"})
    selected = set()
    for service in directory["services"]:
        name = service["name"]
        if service["type"] == "FeatureServer" and re.fullmatch(
            BALT_PREFIX + r"_(?:[0-9]{4}|Yearly|current)", name
        ):
            selected.add(name)
    if BALT_PREFIX + "_current" not in selected or BALT_PREFIX + "_Yearly" not in selected:
        raise ValueError("Open Baltimore did not list its current and historical 311 services")
    for name in sorted(selected, key=lambda s: (s.endswith("_current"), s), reverse=True):
        base = f"{BALTIMORE}/{name}/FeatureServer"
        layers = get_json(base, {"f": "json"})["layers"]
        for layer in layers:
            if re.fullmatch(r"311[ _]Customer[ _]Service[ _]Requests[ _][0-9]{4}", layer["name"], re.I):
                yield f'{base}/{layer["id"]}'
            else:
                raise ValueError(f"Unrecognized Baltimore annual layer {layer['name']!r}")


def baltimore():
    fields = "ServiceRequestNum,SRRecordID,CreatedDate,Latitude,Longitude,SRType"
    for layer in _baltimore_layers():
        metadata = get_json(layer, {"f": "json"})
        oid = metadata["objectIdField"]
        page_size = min(2000, metadata["maxRecordCount"])
        last_id = -1
        while True:
            result = get_json(layer + "/query", {
                "where": f"{BALT_FILTER} AND {oid} > {last_id}",
                "outFields": f"{oid},{fields}", "orderByFields": f"{oid} ASC",
                "resultRecordCount": page_size, "returnGeometry": "false", "f": "json",
            })
            features = result["features"]
            for feature in features:
                row = feature["attributes"]
                case = row["ServiceRequestNum"] or row["SRRecordID"]
                if not case:
                    raise ValueError(f"Baltimore row {row[oid]} has no case identifier")
                instant = datetime.fromtimestamp(row["CreatedDate"] / 1000, timezone.utc)
                yield [case, instant.astimezone(EASTERN).date().isoformat(),
                       *_coordinates(row["Latitude"], row["Longitude"]),
                       row["SRType"], BALT_TYPES[row["SRType"]]]
            if not features or (len(features) < page_size and not result.get("exceededTransferLimit")):
                break
            last_id = int(features[-1]["attributes"][oid])


CITIES = {
    "boston": {
        "name": "Boston", "state": "MA", "center": [42.3601, -71.0589],
        "source": "Analyze Boston · 311 Service Requests",
        "url": BOSTON + "/dataset/311-service-requests",
        "notes": ("Annual legacy 311 files include Rodent Activity and Rat Bite. The new system "
                  "includes Rat Activity. Mouse-only and general pest requests are excluded. "
                  "Distinct city case IDs are retained during the system transition."),
        "fetch": boston,
    },
    "baltimore": {
        "name": "Baltimore", "state": "MD", "center": [39.2904, -76.6122],
        "source": "Open Baltimore · 311 Customer Service Requests",
        "url": "https://data.baltimorecity.gov/search?q=311%20Customer%20Service%20Requests",
        "notes": ("Resident service categories include HCD-Rodents, SW-Rat Rubout and "
                  "SW-Rat Rubout Follow-up. Each follow-up with its own 311 ticket is a "
                  "separate service request. Proactive city treatments and alley work orders "
                  "are excluded. Dates use Baltimore local time."),
        "fetch": baltimore,
    },
}
