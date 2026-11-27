"""City-published complaint classifications, dates and coordinates for six 311 systems."""

import json

from sources_common import get_json, socrata


def _soda(host, dataset, *, key, date, kind, where, standard,
          lat="latitude", lon="longitude", order=None):
    url = f"https://{host}/resource/{dataset}.json"
    select = f"{key} AS case_id,{date} AS opened,{lat} AS y,{lon} AS x,{kind} AS original"
    # A case may have several matching address or update rows. Sorting by its
    # ID keeps duplicates adjacent and avoids a set that grows with the archive.
    previous = None
    for item in socrata(url, select=select, where=where, order=order or key):
        case_id = item["case_id"]
        if case_id == previous:
            continue
        previous = case_id
        original = item["original"]
        category = standard(original) if callable(standard) else standard
        yield _row(case_id, item["opened"], item.get("y"), item.get("x"), original, category)


def _row(case_id, date, lat, lon, original, standard):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        lat = lon = None
    return [str(case_id), date[:10], lat, lon, original, standard]


def cincinnati():
    # sr_type persists across wording changes. The three additional rows name
    # rodents specifically; mouse-only and combined insect categories stay out.
    rodent_labels = ("FOOD OPERATION, RODENTS", "RESTAURANT, RODENTS",
                     "SCHOOL, RODENTS IN OR AROUND")
    yield from _soda(
        "data.cincinnati-oh.gov", "gcej-gmiw", key="sr_number", date="date_created",
        kind="sr_type_desc",
        where=("sr_type IN ('RATS','RATSOUT','RTSNSWR','NSTTTNRM','RTSCHLDR')"
               " OR sr_type_desc IN ('FOOD OPERATION, RODENTS','RESTAURANT, RODENTS',"
               "'SCHOOL, RODENTS IN OR AROUND')"),
        standard=lambda label: "Rodent complaint" if label in rodent_labels else "Rat service",
    )


def buffalo():
    host = "data.buffalony.gov"
    yield from _soda(
        host, "whkc-e5vr", key="case_reference", date="open_date", kind="type",
        where="type='Rodents (Req_Serv)'", standard="Rodent service",
    )
    yield from _soda(
        host, "3tj7-3tdz", key="casenumber", date="createddate", kind="type",
        where="type='Rodent Control Issue' AND duplicate_request=false", standard="Rodent service",
    )


def cambridge():
    # issue_type can be a resident-written title. Prefer the structured category
    # and only fall back to an exact historical label for uncategorized tickets.
    yield from _soda(
        "data.cambridgema.gov", "2z9k-mv9g", key="ticket_id", date="ticket_created_date_time",
        kind="coalesce(issue_category,issue_type)", lat="lat", lon="lng",
        where=("issue_category='Rodent Sighting' OR "
               "(issue_category IS NULL AND issue_type='Rodent Sighting')"),
        standard="Rodent sighting",
    )


def new_orleans():
    host = "data.nola.gov"
    # The OPCD migration copied legacy case IDs and locations but stamped many
    # with January 2019 creation dates. Preserve the actual original filing date.
    historical_ids = set()
    for row in _soda(
        host, "3iz8-nghx", key="ticket_id", date="ticket_created_date_time", kind="issue_type",
        where="issue_type='Rodent Complaint'", standard="Rodent complaint",
        order="ticket_id,latitude IS NULL,longitude IS NULL,:id",
    ):
        historical_ids.add(row[0])
        yield row
    for row in _soda(
        host, "2jgv-pqrq", key="service_request", date="date_created", kind="request_reason",
        where="request_reason IN ('Rodent Complaint (Rats)','Rodent Complaint (Mice & Rats)')",
        standard=lambda label: "Rat service" if label == "Rodent Complaint (Rats)" else "Rodent complaint",
    ):
        if row[0] not in historical_ids:
            yield row


def kansas_city():
    host = "data.kcmo.org"
    yield from _soda(
        host, "7at3-sxhp", key="case_id", date="creation_date", kind="request_type",
        lat="ycoordinate", lon="xcoordinate",
        where="request_type IN ('Rat Control Treatment','Rat Control Education')", standard="Rat service",
    )
    yield from _soda(
        host, "d4px-6rwg", key="reported_issue", date="open_date_time", kind="issue_sub_type",
        where="issue_sub_type='Rats'", standard="Rat service",
    )


def pittsburgh():
    # CKAN's structured subject filter covers cases carried over from the
    # earlier system. unique_id includes the legacy/current system distinction.
    endpoint = "https://data.wprdc.org/api/3/action/datastore_search"
    params = {
        "resource_id": "5202679a-d243-402e-b82a-63189995a942",
        "filters": json.dumps({"subject": "Rodent Control"}),
        "fields": "_id,unique_id,created_date_et,latitude,longitude,subject",
        "sort": "_id asc", "limit": 1000, "offset": 0,
    }
    while True:
        data = get_json(endpoint, params)
        if not data.get("success"):
            raise RuntimeError(f"Pittsburgh 311 query failed: {data.get('error')}")
        page = data["result"]["records"]
        for item in page:
            yield _row(item["unique_id"], item["created_date_et"], item["latitude"],
                       item["longitude"], item["subject"], "Rodent service")
        if len(page) < params["limit"]:
            break
        params["offset"] += len(page)


CITIES = {
    "cincinnati": {
        "name": "Cincinnati", "state": "OH", "center": [39.103, -84.512],
        "source": "Cincinnati 311 (Non-Emergency) Service Requests",
        "url": "https://data.cincinnati-oh.gov/d/gcej-gmiw",
        "notes": "Includes rat service codes and specifically labeled rodent complaints in food, restaurant and school settings. Mouse-only and mixed insect reports are excluded.",
        "fetch": cincinnati,
    },
    "buffalo": {
        "name": "Buffalo", "state": "NY", "center": [42.886, -78.879],
        "source": "Open Data Buffalo 311 Service Requests",
        "url": "https://data.buffalony.gov/d/3tj7-3tdz",
        "notes": "Includes the July 2008 to May 2024 archive (https://data.buffalony.gov/d/whkc-e5vr) and its successor. Current duplicate-flagged cases and archival generic pest cases are excluded. Species is unspecified.",
        "fetch": buffalo,
    },
    "cambridge": {
        "name": "Cambridge", "state": "MA", "center": [42.374, -71.110],
        "source": "Cambridge Commonwealth Connect Service Requests",
        "url": "https://data.cambridgema.gov/d/2z9k-mv9g",
        "notes": "Uses the Rodent Sighting category and identically titled uncategorized tickets. Species is unspecified.",
        "fetch": cambridge,
    },
    "new-orleans": {
        "name": "New Orleans", "state": "LA", "center": [29.951, -90.072],
        "source": "New Orleans 311 OPCD Calls and historic 311 calls",
        "url": "https://data.nola.gov/d/2jgv-pqrq",
        "notes": "Includes the historic 2012–2018 system (https://data.nola.gov/d/3iz8-nghx). Migrated tickets retain their original dates and categories rather than the replacement system's 2019 import dates. Current complaint reasons distinguish rats from the combined mice and rats category.",
        "fetch": new_orleans,
    },
    "kansas-city": {
        "name": "Kansas City", "state": "MO", "center": [39.100, -94.579],
        "source": "Kansas City 311 Call Center Reported Issues and historic Service Requests",
        "url": "https://data.kcmo.org/d/d4px-6rwg",
        "notes": "Includes historic rat treatment and education requests (https://data.kcmo.org/d/7at3-sxhp) and the successor's Rats subtype. No matching archived records were found between June 2015 and the modern system's March 2021 start.",
        "fetch": kansas_city,
    },
    "pittsburgh": {
        "name": "Pittsburgh", "state": "PA", "center": [40.441, -79.996],
        "source": "City of Pittsburgh 311 Data, Western Pennsylvania Regional Data Center",
        "url": "https://data.wprdc.org/dataset/pittsburgh-311-data",
        "notes": "Includes the city's Rodent Control subject. Public coordinates may be rounded or withheld.",
        "fetch": pittsburgh,
    },
}
