import json
import math

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

from config import (
    RAW_STATIONS_FILE as RAW_FILE,
    DELHI_BOUNDARY_FILE as BOUNDARY_FILE,
    VALIDATED_STATIONS_FILE as OUTPUT_FILE,
    STATIONS_FOR_REVIEW_FILE as REVIEW_FILE,
    GEOGRAPHIC_CRS as CRS,
    MIN_LATITUDE as SOUTH,
    MIN_LONGITUDE as WEST,
    MAX_LATITUDE as NORTH,
    MAX_LONGITUDE as EAST,
    initialize_directories,
)


# ==========================================
# 2. NETWORK STANDARDIZATION
# ==========================================

NETWORK_MAPPING = {
    "delhi metro": "Delhi Metro",
    "dmrc": "Delhi Metro",
    "pink line": "Delhi Metro",
    "blue line": "Delhi Metro",

    "noida metro": "Noida Metro",
    "nmrc": "Noida Metro",
    "aqua line": "Noida Metro",

    "rapid metro gurgaon": "Rapid Metro Gurugram",
    "rapid metro gurugram": "Rapid Metro Gurugram",

    "meerut metro": "Meerut Metro",

    "rapidx": "Namo Bharat",
    "rrts": "Namo Bharat",
    "namo bharat": "Namo Bharat",
}


OPERATOR_MAPPING = {
    "delhi metro rail corporation limited": "Delhi Metro",
    "delhi metro rail corporation": "Delhi Metro",
    "delhi metro": "Delhi Metro",
    "dmrc": "Delhi Metro",

    "noida metro rail corporation limited": "Noida Metro",
    "noida metro rail corporation limited (nmrc)": "Noida Metro",
    "nmrc": "Noida Metro",

    "haryana mass rapid transport corporation limited":
        "Rapid Metro Gurugram",
}


def identify_network(tags):

    network = tags.get("network", "").strip().lower()
    operator = tags.get("operator", "").strip().lower()

    # Prioritize explicit network information
    if network in NETWORK_MAPPING:
        return NETWORK_MAPPING[network]

    # Use operator only when network is missing
    if not network and operator in OPERATOR_MAPPING:
        return OPERATOR_MAPPING[operator]

    return "Unknown"


# ==========================================
# 3. TRANSPORT TYPE CLASSIFICATION
# ==========================================

def identify_transport(network):

    if network == "Namo Bharat":
        return "RRTS"

    if network in {
        "Delhi Metro",
        "Noida Metro",
        "Rapid Metro Gurugram",
        "Meerut Metro",
    }:
        return "Metro"

    return "Unknown"


# ==========================================
# 4. INFRASTRUCTURE STATUS CLASSIFICATION
# ==========================================

def identify_status(tags):

    railway = tags.get("railway", "").lower()
    construction = tags.get("construction", "").lower()

    construction_railway = tags.get(
        "construction:railway", ""
    ).lower()

    proposed = tags.get("proposed", "").lower()

    proposed_railway = tags.get(
        "proposed:railway", ""
    ).lower()

    # Closed or abandoned infrastructure
    if railway in {
        "abandoned",
        "disused",
        "demolished",
        "razed",
    }:
        return "inactive"

    if (
        tags.get("disused:railway") == "station"
        or tags.get("abandoned:railway") == "station"
        or tags.get("disused") == "yes"
        or tags.get("abandoned") == "yes"
    ):
        return "inactive"

    # Proposed infrastructure
    if (
        railway == "proposed"
        or proposed == "station"
        or proposed_railway == "station"
    ):
        return "proposed"

    # Under-construction infrastructure
    if (
        railway == "construction"
        or construction_railway == "station"
        or construction == "station"
    ):
        return "under_construction"

    # Operational station candidates
    if railway == "station" and (
        tags.get("station") == "subway"
        or tags.get("subway") == "yes"
    ):
        return "operational"

    return "unknown"


# ==========================================
# 5. COORDINATE EXTRACTION
# ==========================================

def extract_coordinates(element):

    # OSM nodes contain direct coordinates
    if element.get("type") == "node":

        latitude = element.get("lat")
        longitude = element.get("lon")

    # OSM ways and relations use center coordinates
    else:

        center = element.get("center", {})

        latitude = center.get("lat")
        longitude = center.get("lon")

    return latitude, longitude


def valid_coordinates(latitude, longitude):

    if not isinstance(latitude, (int, float)):
        return False

    if not isinstance(longitude, (int, float)):
        return False

    if isinstance(latitude, bool):
        return False

    if isinstance(longitude, bool):
        return False

    if not math.isfinite(latitude):
        return False

    if not math.isfinite(longitude):
        return False

    return (
        -90 <= latitude <= 90
        and -180 <= longitude <= 180
    )


def within_study_bbox(latitude, longitude):

    return (
        SOUTH <= latitude <= NORTH
        and WEST <= longitude <= EAST
    )


# ==========================================
# 6. MAIN DATA VALIDATION PIPELINE
# ==========================================

def validate_metro_stations():

    print("=" * 60)
    print("DELHI-NCR METRO DATA VALIDATION")
    print("=" * 60)

    # --------------------------------------
    # Check required input files
    # --------------------------------------

    if not RAW_FILE.exists():
        raise FileNotFoundError(
            f"Raw station file not found: {RAW_FILE}"
        )

    if not BOUNDARY_FILE.exists():
        raise FileNotFoundError(
            f"Delhi boundary not found: {BOUNDARY_FILE}"
        )

    # --------------------------------------
    # Load raw OSM data
    # --------------------------------------

    with open(RAW_FILE, "r", encoding="utf-8") as file:
        raw_data = json.load(file)

    if raw_data.get("remark"):
        raise ValueError(
            f"Overpass API remark: {raw_data['remark']}"
        )

    elements = raw_data.get("elements", [])

    if not elements:
        raise ValueError("Raw station dataset is empty.")

    source_timestamp = raw_data.get(
        "osm3s", {}
    ).get("timestamp_osm_base", "")

    print(f"\nTotal raw records: {len(elements)}")
    print(f"Source timestamp: {source_timestamp}")

    # --------------------------------------
    # Load Delhi administrative boundary
    # --------------------------------------

    delhi = gpd.read_file(BOUNDARY_FILE)

    if delhi.empty:
        raise ValueError("Delhi boundary is empty.")

    if delhi.crs is None:
        raise ValueError("Delhi boundary CRS is missing.")

    delhi = delhi.to_crs(CRS)

    if not delhi.geometry.is_valid.all():
        raise ValueError("Invalid Delhi boundary geometry.")

    delhi_geometry = delhi.geometry.union_all()

    print("Delhi boundary loaded successfully.")

    # --------------------------------------
    # Initialize validation containers
    # --------------------------------------

    validated_records = []
    review_records = []
    seen_ids = set()

    # --------------------------------------
    # Process each raw station record
    # --------------------------------------

    for element in elements:

        tags = element.get("tags", {})

        osm_type = element.get("type")
        raw_id = element.get("id")

        osm_id = f"{osm_type}/{raw_id}"

        station_name = (
            tags.get("name:en")
            or tags.get("name")
            or ""
        ).strip()

        latitude, longitude = extract_coordinates(element)

        network = identify_network(tags)

        transport_type = identify_transport(network)

        status = identify_status(tags)

        issues = []

        # Validate OSM identifier
        if osm_type not in {"node", "way", "relation"}:
            issues.append("invalid_osm_type")

        if raw_id is None:
            issues.append("missing_osm_id")

        # Detect repeated OSM identifiers
        if osm_id in seen_ids:
            issues.append("duplicate_osm_id")

        seen_ids.add(osm_id)

        # Validate station name
        if not station_name:
            issues.append("missing_station_name")

        # Validate coordinates
        coordinates_valid = valid_coordinates(
            latitude, longitude
        )

        if not coordinates_valid:
            issues.append("invalid_coordinates")

        elif not within_study_bbox(latitude, longitude):
            issues.append("outside_ingestion_bbox")

        # Validate transportation network
        if network == "Unknown":
            issues.append("unknown_network")

        # Validate infrastructure status
        if status == "unknown":
            issues.append("unknown_status")

        if status == "inactive":
            issues.append("inactive_station")

        # Flag potential non-passenger infrastructure
        if "depot" in station_name.lower():
            issues.append("depot_requires_review")

        # ----------------------------------
        # Geographical classification
        # ----------------------------------

        region = "Unknown"

        if coordinates_valid:

            point = Point(longitude, latitude)

            if delhi_geometry.covers(point):
                region = "Delhi"
            else:
                region = "Outside Delhi"

        # ----------------------------------
        # Construct standardized record
        # ----------------------------------

        record = {
            "osm_id": osm_id,
            "osm_type": osm_type,
            "station_name": station_name,

            "latitude": latitude,
            "longitude": longitude,

            "network": network,
            "transport_type": transport_type,
            "status": status,
            "region": region,

            "operator": tags.get("operator", ""),
            "station_ref": tags.get("ref", ""),
            "wikidata": tags.get("wikidata", ""),

            "raw_network": tags.get("network", ""),
            "raw_railway": tags.get("railway", ""),
            "raw_station": tags.get("station", ""),

            "raw_construction": tags.get(
                "construction", ""
            ),

            "raw_construction_railway": tags.get(
                "construction:railway", ""
            ),

            "raw_proposed": tags.get("proposed", ""),

            "verification_status": "osm_unverified",
            "source": "OpenStreetMap",
            "source_timestamp": source_timestamp,
        }

        # Separate questionable records
        if issues:

            record["review_reason"] = "; ".join(issues)

            review_records.append(record)

            continue

        validated_records.append(record)

    # ======================================
    # 7. CREATE PROCESSED GEODATAFRAME
    # ======================================

    if not validated_records:
        raise ValueError("No valid station records found.")

    df = pd.DataFrame(validated_records)

    stations = gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(
            df["longitude"],
            df["latitude"]
        ),
        crs=CRS
    )

    stations = stations.sort_values(
        by=["network", "status", "station_name"]
    ).reset_index(drop=True)

    # ======================================
    # 8. EXPORT PROCESSED DATASETS
    # ======================================

    initialize_directories()

    stations.to_file(
        OUTPUT_FILE,
        driver="GeoJSON"
    )

    review_df = pd.DataFrame(
        review_records,
        columns=list(df.columns) + ["review_reason"]
    )

    review_df.to_csv(
        REVIEW_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    # Verify record reconciliation
    assert len(elements) == (
        len(stations) + len(review_df)
    ), "Record count mismatch."

    # ======================================
    # 9. DISPLAY VALIDATION SUMMARY
    # ======================================

    print("\n" + "=" * 60)
    print("DATA VALIDATION SUMMARY")
    print("=" * 60)

    print(f"Raw records       : {len(elements)}")
    print(f"Accepted records  : {len(stations)}")
    print(f"Review records    : {len(review_df)}")

    print("\nRecords by transportation network:")
    print(stations["network"].value_counts().to_string())

    print("\nRecords by transport type:")
    print(
        stations["transport_type"]
        .value_counts()
        .to_string()
    )

    print("\nRecords by infrastructure status:")
    print(stations["status"].value_counts().to_string())

    print("\nRecords by geographical region:")
    print(stations["region"].value_counts().to_string())

    print("\nNetwork-wise infrastructure status:")

    network_summary = pd.crosstab(
        stations["network"],
        stations["status"],
        margins=True,
        margins_name="Total"
    )

    print(network_summary.to_string())

    print("\nNetwork-wise geographical distribution:")

    region_summary = pd.crosstab(
        stations["network"],
        stations["region"],
        margins=True,
        margins_name="Total"
    )

    print(region_summary.to_string())

    if not review_df.empty:

        print("\nRecords requiring manual review:")

        print(
            review_df[
                [
                    "station_name",
                    "raw_network",
                    "review_reason"
                ]
            ].to_string(index=False)
        )

    print("\n" + "=" * 60)
    print("OUTPUT FILES")
    print("=" * 60)

    print(f"\nProcessed stations:\n{OUTPUT_FILE}")

    print(f"\nManual review records:\n{REVIEW_FILE}")

    print("\nData validation completed successfully.")

    return stations


# ==========================================
# 10. SCRIPT ENTRY POINT
# ==========================================

if __name__ == "__main__":
    validate_metro_stations()
