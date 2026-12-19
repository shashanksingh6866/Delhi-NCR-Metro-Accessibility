from pathlib import Path


# ============================================================
# 1. PROJECT DIRECTORIES
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SRC_DIR = PROJECT_ROOT / "src"
DATA_DIR = PROJECT_ROOT / "data"
DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
TESTS_DIR = PROJECT_ROOT / "tests"


# ============================================================
# 2. DATA DIRECTORY STRUCTURE
# ============================================================

RAW_DIR = DATA_DIR / "raw"
REFERENCE_DIR = DATA_DIR / "reference"
PROCESSED_DIR = DATA_DIR / "processed"
AUDIT_DIR = DATA_DIR / "audit"
FINAL_DIR = DATA_DIR / "final"
ARCHIVE_DIR = DATA_DIR / "archive"

# Raw directories
RAW_BOUNDARIES_DIR = RAW_DIR / "boundaries"
RAW_STATIONS_DIR = RAW_DIR / "stations"
RAW_CORRIDORS_DIR = RAW_DIR / "corridors"

# Reference directories
REFERENCE_STATIONS_DIR = REFERENCE_DIR / "stations"
REFERENCE_COORDINATES_DIR = REFERENCE_DIR / "coordinates"
REFERENCE_CORRIDORS_DIR = REFERENCE_DIR / "corridors"

# Processed directories
PROCESSED_BOUNDARIES_DIR = PROCESSED_DIR / "boundaries"
PROCESSED_STATIONS_DIR = PROCESSED_DIR / "stations"
PROCESSED_INVENTORIES_DIR = PROCESSED_DIR / "inventories"

# Audit directories
AUDIT_VALIDATION_DIR = AUDIT_DIR / "validation"
AUDIT_RECONCILIATION_DIR = AUDIT_DIR / "reconciliation"
AUDIT_COORDINATES_DIR = AUDIT_DIR / "coordinates"

# Final directories
FINAL_STATIONS_DIR = FINAL_DIR / "stations"
FINAL_COVERAGE_DIR = FINAL_DIR / "coverage"
FINAL_CORRIDORS_DIR = FINAL_DIR / "corridors"
ROUTE_SEQUENCE_FILE = REFERENCE_CORRIDORS_DIR / "route_station_sequence.csv"
ROUTE_CONNECTIONS_FILE = FINAL_CORRIDORS_DIR / "metro_route_connections.geojson"
ROUTE_DASHES = {"operational": "solid", "under_construction": "dash", "approved_tendering": "dashdot", "proposed": "dot"}

# Archive directories
ARCHIVE_COVERAGE_DIR = ARCHIVE_DIR / "coverage"


# ============================================================
# 3. RAW DATA FILES
# ============================================================

RAW_BOUNDARY_FILE = (
    RAW_BOUNDARIES_DIR / "geoBoundaries-IND-ADM1.geojson"
)

RAW_STATIONS_FILE = (
    RAW_STATIONS_DIR / "osm_metro_stations.json"
)


# ============================================================
# 4. REFERENCE DATA FILES
# ============================================================

STATION_CORRECTIONS_FILE = (
    REFERENCE_STATIONS_DIR / "station_corrections.csv"
)

DMRC_REFERENCE_FILE = (
    REFERENCE_STATIONS_DIR / "dmrc_reference_stations.csv"
)

STATION_COORDINATES_FILE = (
    REFERENCE_COORDINATES_DIR / "station_coordinates.csv"
)

GURUGRAM_COORDINATES_FILE = (
    REFERENCE_COORDINATES_DIR / "gurugram_station_coordinates.csv"
)


# ============================================================
# 5. PROCESSED DATA FILES
# ============================================================

DELHI_BOUNDARY_FILE = (
    PROCESSED_BOUNDARIES_DIR / "delhi_boundary.geojson"
)

VALIDATED_STATIONS_FILE = (
    PROCESSED_STATIONS_DIR / "metro_stations.geojson"
)

NON_DMRC_STATIONS_FILE = (
    PROCESSED_STATIONS_DIR
    / "metro_stations_non_dmrc_updated.geojson"
)

DMRC_PROVISIONAL_FILE = (
    PROCESSED_STATIONS_DIR
    / "metro_stations_dmrc_provisional.geojson"
)

NON_DMRC_INVENTORY_FILE = (
    PROCESSED_INVENTORIES_DIR
    / "non_dmrc_station_inventory.csv"
)


# ============================================================
# 6. AUDIT FILES
# ============================================================

STATIONS_FOR_REVIEW_FILE = (
    AUDIT_VALIDATION_DIR / "stations_for_review.csv"
)

DMRC_STATION_REVIEW_FILE = (
    AUDIT_RECONCILIATION_DIR / "dmrc_station_review.csv"
)

DMRC_PENDING_REVIEW_FILE = (
    AUDIT_RECONCILIATION_DIR / "dmrc_pending_review.csv"
)

DMRC_RECONCILIATION_AUDIT_FILE = (
    AUDIT_RECONCILIATION_DIR / "dmrc_reconciliation_audit.csv"
)

MISSING_COORDINATES_FILE = (
    AUDIT_COORDINATES_DIR / "stations_missing_coordinates.csv"
)

COORDINATE_AUDIT_FILE = (
    AUDIT_COORDINATES_DIR / "coordinate_verification_audit.csv"
)

UNRESOLVED_STATIONS_FILE = (
    AUDIT_COORDINATES_DIR / "unresolved_stations.csv"
)


# ============================================================
# 7. FINAL DATA FILES
# ============================================================

VERIFIED_STATIONS_FILE = (
    FINAL_STATIONS_DIR / "verified_metro_stations.geojson"
)

COVERAGE_CASE_1_FILE = (
    FINAL_COVERAGE_DIR / "coverage_case_1.geojson"
)

COVERAGE_CASE_2_FILE = (
    FINAL_COVERAGE_DIR / "coverage_case_2.geojson"
)


# ============================================================
# 8. SPATIAL CONFIGURATION
# ============================================================

GEOGRAPHIC_CRS = "EPSG:4326"
PROJECTED_CRS = "EPSG:32643"

BUFFER_RADIUS_METERS = 1000

MIN_LATITUDE = 28.20
MAX_LATITUDE = 29.15

MIN_LONGITUDE = 76.70
MAX_LONGITUDE = 78.00

OVERPASS_BBOX = (
    f"{MIN_LATITUDE},{MIN_LONGITUDE},"
    f"{MAX_LATITUDE},{MAX_LONGITUDE}"
)

REGION_INSIDE = "Delhi"
REGION_OUTSIDE = "Outside Delhi"


# ============================================================
# 9. NETWORK CONFIGURATION
# ============================================================

NETWORKS = (
    "Delhi Metro",
    "Noida Metro",
    "Rapid Metro Gurugram",
    "Gurugram Metro expansion",
    "Namo Bharat",
    "Meerut Metro",
)

TRANSPORT_TYPES = {
    "Delhi Metro": "Metro",
    "Noida Metro": "Metro",
    "Rapid Metro Gurugram": "Metro",
    "Gurugram Metro expansion": "Metro",
    "Namo Bharat": "RRTS",
    "Meerut Metro": "Metro",
}

STATION_IDENTITY_COLUMNS = [
    "network",
    "station_name",
]


# ============================================================
# 10. STATION STATUS CONFIGURATION
# ============================================================

VALID_STATUSES = {
    "operational",
    "under_construction",
    "approved_tendering",
    "proposed",
}

COVERAGE_ELIGIBLE_STATUSES = {
    "operational",
    "under_construction",
}

EXCLUDED_COVERAGE_STATUSES = {
    "approved_tendering",
    "proposed",
}

INCLUDE_ESTIMATED_COORDINATES_DEFAULT = False


# ============================================================
# 11. VISUALIZATION CONFIGURATION
# ============================================================

STATUS_COLORS = {
    "operational": "#16A34A",
    "under_construction": "#F59E0B",
    "approved_tendering": "#64748B",
    "proposed": "#8B5CF6",
}

STATUS_LABELS = {
    "operational": "Operational",
    "under_construction": "Under Construction",
    "approved_tendering": "Approved / Tendering",
    "proposed": "Proposed",
}

COVERAGE_CASES = {
    1: "Delhi Stations Only",
    2: "Integrated Delhi-NCR Stations",
}


# ============================================================
# 12. DIRECTORY INITIALIZATION
# ============================================================

DATA_DIRECTORIES = (
    RAW_BOUNDARIES_DIR,
    RAW_STATIONS_DIR,
    RAW_CORRIDORS_DIR,
    REFERENCE_STATIONS_DIR,
    REFERENCE_COORDINATES_DIR,
    REFERENCE_CORRIDORS_DIR,
    PROCESSED_BOUNDARIES_DIR,
    PROCESSED_STATIONS_DIR,
    PROCESSED_INVENTORIES_DIR,
    AUDIT_VALIDATION_DIR,
    AUDIT_RECONCILIATION_DIR,
    AUDIT_COORDINATES_DIR,
    FINAL_STATIONS_DIR,
    FINAL_COVERAGE_DIR,
    FINAL_CORRIDORS_DIR,
    ARCHIVE_COVERAGE_DIR,
)


def initialize_directories():
    for directory in DATA_DIRECTORIES:
        directory.mkdir(parents=True, exist_ok=True)


# ============================================================
# 13. CONFIGURATION VALIDATION
# ============================================================

def validate_configuration():

    existing_files = {
        "Raw boundary": RAW_BOUNDARY_FILE,
        "Raw stations": RAW_STATIONS_FILE,
        "Delhi boundary": DELHI_BOUNDARY_FILE,
        "Validated stations": VALIDATED_STATIONS_FILE,
        "Station corrections": STATION_CORRECTIONS_FILE,
        "DMRC reference": DMRC_REFERENCE_FILE,
        "Station coordinates": STATION_COORDINATES_FILE,
        "Gurugram coordinates": GURUGRAM_COORDINATES_FILE,
        "Non-DMRC stations": NON_DMRC_STATIONS_FILE,
        "DMRC provisional": DMRC_PROVISIONAL_FILE,
        "Non-DMRC inventory": NON_DMRC_INVENTORY_FILE,
        "Stations for review": STATIONS_FOR_REVIEW_FILE,
        "DMRC station review": DMRC_STATION_REVIEW_FILE,
        "DMRC pending review": DMRC_PENDING_REVIEW_FILE,
        "DMRC reconciliation audit": DMRC_RECONCILIATION_AUDIT_FILE,
        "Missing coordinates": MISSING_COORDINATES_FILE,
        "Coordinate audit": COORDINATE_AUDIT_FILE,
        "Unresolved stations": UNRESOLVED_STATIONS_FILE,
        "Verified stations": VERIFIED_STATIONS_FILE,
        "Route sequence": ROUTE_SEQUENCE_FILE,
    }

    missing = []

    print("=" * 65)
    print("PROJECT CONFIGURATION VALIDATION")
    print("=" * 65)

    print(f"\nProject root: {PROJECT_ROOT}")
    print(f"Geographic CRS: {GEOGRAPHIC_CRS}")
    print(f"Projected CRS: {PROJECTED_CRS}")
    print(f"Buffer radius: {BUFFER_RADIUS_METERS} metres")
    print(f"Configured networks: {len(NETWORKS)}")
    print(f"Overpass bounding box: {OVERPASS_BBOX}")

    print("\nEXISTING DATA FILES")
    print("-" * 65)

    for name, path in existing_files.items():

        if path.is_file():
            print(f"[OK] {name}")
        else:
            print(f"[MISSING] {name}")
            missing.append(path)

    print("\nUPCOMING OUTPUT FILES")
    print("-" * 65)

    for path in (
        COVERAGE_CASE_1_FILE,
        COVERAGE_CASE_2_FILE,
        ROUTE_CONNECTIONS_FILE,
    ):
        status = "EXISTS" if path.is_file() else "PENDING"
        print(f"[{status}] {path.name}")

    print("\nVALIDATION SUMMARY")
    print("-" * 65)

    print(f"Expected existing files: {len(existing_files)}")
    print(f"Files found: {len(existing_files) - len(missing)}")
    print(f"Missing files: {len(missing)}")

    if missing:
        print("\nMissing file paths:")

        for path in missing:
            print(path)

        raise FileNotFoundError(
            "Configuration validation failed."
        )

    print("\nConfiguration validation successful.")


if __name__ == "__main__":
    initialize_directories()
    validate_configuration()
