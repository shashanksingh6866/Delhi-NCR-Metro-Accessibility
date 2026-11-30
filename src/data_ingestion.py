import argparse
import json
import time
from collections import Counter
from pathlib import Path

import requests

from config import (
    RAW_STATIONS_FILE,
    OVERPASS_BBOX,
    initialize_directories,
)


# ============================================================
# 1. OVERPASS API CONFIGURATION
# ============================================================

OVERPASS_ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)

REQUEST_TIMEOUT = 180
MAX_RETRIES = 2


# ============================================================
# 2. OVERPASS QUERY
# ============================================================

def build_overpass_query():

    return f"""
    [out:json][timeout:120];
    (
        nwr["railway"="station"]["station"="subway"]
            ({OVERPASS_BBOX});

        nwr["railway"="station"]["subway"="yes"]
            ({OVERPASS_BBOX});

        nwr["railway"="station"]["network"~"metro|rapid|rrts|namo bharat",i]
            ({OVERPASS_BBOX});

        nwr["railway"="construction"]["construction"="station"]
            ({OVERPASS_BBOX});

        nwr["railway"="construction"]["station"="subway"]
            ({OVERPASS_BBOX});

        nwr["railway"="proposed"]["station"="subway"]
            ({OVERPASS_BBOX});

        nwr["railway"="station"]["construction"="yes"]
            ({OVERPASS_BBOX});
    );
    out center;
    """


# ============================================================
# 3. RAW RESPONSE VALIDATION
# ============================================================

def validate_response(data):

    if not isinstance(data, dict):
        raise ValueError("Invalid Overpass response format.")

    if "elements" not in data:
        raise ValueError(
            "Overpass response has no elements field."
        )

    if not isinstance(data["elements"], list):
        raise ValueError("Invalid elements format.")

    if not data["elements"]:
        raise ValueError("No station records returned.")

    if data.get("remark"):
        raise ValueError(
            f"Overpass returned a warning: {data['remark']}"
        )

    for element in data["elements"]:

        if "id" not in element or "type" not in element:
            raise ValueError(
                "Raw record is missing its OSM identity."
            )

    return True


# ============================================================
# 4. LOAD CACHED RAW DATA
# ============================================================

def load_cached_data():

    with RAW_STATIONS_FILE.open(
        "r", encoding="utf-8-sig"
    ) as file:

        data = json.load(file)

    validate_response(data)

    return data


# ============================================================
# 5. FETCH DATA FROM OVERPASS API
# ============================================================

def fetch_overpass_data():

    query = build_overpass_query()

    errors = []

    for endpoint in OVERPASS_ENDPOINTS:

        for attempt in range(1, MAX_RETRIES + 1):

            print(f"\nEndpoint: {endpoint}")
            print(f"Attempt: {attempt}/{MAX_RETRIES}")

            try:

                response = requests.post(
                    endpoint,
                    data={"data": query},
                    timeout=REQUEST_TIMEOUT,
                    headers={
                        "User-Agent": (
                            "GeoMetroAccessibilityProject/1.0"
                        )
                    },
                )

                response.raise_for_status()

                data = response.json()

                validate_response(data)

                print("Overpass request successful.")

                return data

            except (
                requests.RequestException,
                ValueError,
            ) as error:

                errors.append(
                    f"{endpoint}: {error}"
                )

                print(f"Request failed: {error}")

                if attempt < MAX_RETRIES:
                    time.sleep(5 * attempt)

    raise RuntimeError(
        "All Overpass API requests failed.\n"
        + "\n".join(errors)
    )


# ============================================================
# 6. SAVE RAW DATA
# ============================================================

def save_raw_data(data):

    validate_response(data)

    temporary_file = Path(
        str(RAW_STATIONS_FILE) + ".tmp"
    )

    with temporary_file.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2,
        )

    temporary_file.replace(RAW_STATIONS_FILE)

    print(f"\nRaw data saved: {RAW_STATIONS_FILE}")


# ============================================================
# 7. DATA INGESTION SUMMARY
# ============================================================

def print_summary(data, source):

    elements = data["elements"]

    element_types = Counter(
        element.get("type", "unknown")
        for element in elements
    )

    identities = [
        (element["type"], element["id"])
        for element in elements
    ]

    timestamp = data.get(
        "osm3s", {}
    ).get(
        "timestamp_osm_base", "Unavailable"
    )

    print("\n" + "=" * 65)
    print("DATA INGESTION SUMMARY")
    print("=" * 65)

    print(f"Data source: {source}")
    print(f"Bounding box: {OVERPASS_BBOX}")
    print(f"OSM timestamp: {timestamp}")
    print(f"Total raw records: {len(elements)}")

    print("\nOSM ELEMENT DISTRIBUTION")
    print("-" * 65)

    for element_type, count in sorted(
        element_types.items()
    ):
        print(f"{element_type}: {count}")

    print(
        "\nDuplicate OSM identities:",
        len(identities) - len(set(identities)),
    )

    print(f"Raw file: {RAW_STATIONS_FILE}")

    print("\nData ingestion successful.")


# ============================================================
# 8. MAIN INGESTION FUNCTION
# ============================================================

def ingest_data(refresh=False):

    initialize_directories()

    print("=" * 65)
    print("DELHI-NCR METRO DATA INGESTION")
    print("=" * 65)

    if RAW_STATIONS_FILE.is_file() and not refresh:

        print("\nExisting raw dataset found.")
        print("Using cached data without modification.")

        data = load_cached_data()

        source = "Cached OpenStreetMap response"

    else:

        print("\nFetching data from Overpass API.")

        data = fetch_overpass_data()

        save_raw_data(data)

        source = "Live OpenStreetMap Overpass API"

    print_summary(data, source)

    return data


# ============================================================
# 9. COMMAND-LINE EXECUTION
# ============================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Delhi-NCR metro station data ingestion."
    )

    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Fetch and replace the cached raw dataset.",
    )

    args = parser.parse_args()

    ingest_data(refresh=args.refresh)
