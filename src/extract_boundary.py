import geopandas as gpd

from config import (
    RAW_BOUNDARY_FILE,
    DELHI_BOUNDARY_FILE,
    GEOGRAPHIC_CRS,
    initialize_directories,
)


def extract_delhi_boundary():

    initialize_directories()

    print("=" * 65)
    print("DELHI ADMINISTRATIVE BOUNDARY EXTRACTION")
    print("=" * 65)

    # 1. Validate input file
    if not RAW_BOUNDARY_FILE.is_file():
        raise FileNotFoundError(
            f"Raw boundary file not found: {RAW_BOUNDARY_FILE}"
        )

    # 2. Load India administrative boundaries
    india = gpd.read_file(RAW_BOUNDARY_FILE)

    print(f"Input file: {RAW_BOUNDARY_FILE}")
    print(f"Administrative records: {len(india)}")
    print(f"Original CRS: {india.crs}")

    # 3. Validate required columns
    if "shapeName" not in india.columns:
        raise ValueError(
            "Required column 'shapeName' is missing."
        )

    if india.crs is None:
        raise ValueError(
            "Input dataset has no defined CRS."
        )

    # 4. Extract Delhi administrative boundary
    names = (
        india["shapeName"]
        .astype(str)
        .str.strip()
        .str.casefold()
    )

    delhi = india.loc[
        names.isin({
            "delhi",
            "nct of delhi",
            "national capital territory of delhi",
        })
    ].copy()

    if delhi.empty:
        raise ValueError(
            "Delhi boundary not found in the input dataset."
        )

    print(f"Delhi boundary records: {len(delhi)}")

    # 5. Standardize CRS
    delhi = delhi.to_crs(GEOGRAPHIC_CRS)

    # 6. Validate geometries
    if delhi.geometry.isna().any():
        raise ValueError("Missing boundary geometries.")

    if delhi.geometry.is_empty.any():
        raise ValueError("Empty boundary geometries.")

    if not delhi.geometry.is_valid.all():
        raise ValueError("Invalid boundary geometries.")

    if not delhi.geometry.geom_type.isin(
        ["Polygon", "MultiPolygon"]
    ).all():
        raise ValueError(
            "Unexpected boundary geometry type."
        )

    # 7. Save processed boundary
    delhi.to_file(
        DELHI_BOUNDARY_FILE,
        driver="GeoJSON",
        index=False,
    )

    # 8. Print validation summary
    print("\nBOUNDARY VALIDATION")
    print("-" * 65)

    print(f"Records: {len(delhi)}")
    print(f"CRS: {delhi.crs}")
    print(f"Geometry types: {delhi.geometry.geom_type.unique()}")
    print(f"Missing geometries: {delhi.geometry.isna().sum()}")
    print(f"Invalid geometries: {(~delhi.geometry.is_valid).sum()}")
    print(f"Bounds: {delhi.total_bounds}")

    print(f"\nOutput file: {DELHI_BOUNDARY_FILE}")
    print("\nDelhi boundary extraction successful.")

    return delhi


if __name__ == "__main__":
    extract_delhi_boundary()
