from config import initialize_directories, VERIFIED_STATIONS_FILE, DELHI_BOUNDARY_FILE, COVERAGE_CASE_1_FILE, COVERAGE_CASE_2_FILE, PROJECTED_CRS, GEOGRAPHIC_CRS, BUFFER_RADIUS_METERS, COVERAGE_ELIGIBLE_STATUSES
"""Build clipped 1 km station catchments for two Delhi accessibility cases."""
from pathlib import Path
import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / 'data' / 'processed'
METRIC_CRS = PROJECTED_CRS
OUTPUT_CRS = GEOGRAPHIC_CRS
BUFFER_METRES = BUFFER_RADIUS_METERS
STATUSES = COVERAGE_ELIGIBLE_STATUSES


def build_coverage(stations, boundary, delhi_only):
    """Retain individual clipped buffers and their station provenance."""
    selected = stations[stations['status'].isin(STATUSES)].copy()
    if delhi_only:
        selected = selected[selected.geometry.apply(boundary.covers)].copy()
    selected['estimated_coordinate'] = selected['verification_status'].eq('estimated')
    selected['buffer_radius_m'] = BUFFER_METRES
    selected['coverage_case'] = 'delhi_only' if delhi_only else 'integrated_ncr'
    selected.geometry = selected.geometry.buffer(BUFFER_METRES).intersection(boundary)
    selected = selected[~selected.geometry.is_empty].copy()
    selected = selected[selected.geometry.geom_type.isin(['Polygon', 'MultiPolygon'])].copy()
    if not selected.geometry.is_valid.all():
        raise ValueError('Invalid coverage geometry detected')
    if not selected.geometry.apply(lambda g: g.difference(boundary).is_empty).all():
        # Overlay arithmetic can introduce tiny numerical boundary artifacts.
        if not selected.geometry.apply(lambda g: boundary.buffer(0.001).covers(g)).all():
            raise ValueError('Coverage extends beyond Delhi boundary')
    return selected.to_crs(OUTPUT_CRS)


def main():
    initialize_directories()
    stations = gpd.read_file(VERIFIED_STATIONS_FILE)
    boundary = gpd.read_file(DELHI_BOUNDARY_FILE)
    required = {'network', 'station_name', 'status', 'transport_type', 'verification_status'}
    if not required.issubset(stations.columns):
        raise ValueError(f'Missing fields: {required - set(stations.columns)}')
    if stations.crs is None or boundary.crs is None:
        raise ValueError('Missing CRS')
    if stations.duplicated(['network', 'station_name']).any():
        raise ValueError('Duplicate station identities')
    if stations.geometry.isna().any() or stations.geometry.is_empty.any() or not stations.geometry.geom_type.eq('Point').all():
        raise ValueError('Expected nonempty point geometries')
    stations = stations.to_crs(METRIC_CRS)
    delhi = boundary.to_crs(METRIC_CRS).geometry.union_all()
    if delhi.is_empty or not delhi.is_valid or delhi.geom_type not in ('Polygon', 'MultiPolygon'):
        raise ValueError('Invalid Delhi boundary')
    print('Input stations:', len(stations))
    print('Eligible station statuses:', stations.status.isin(STATUSES).sum())
    print('Buffer radius (m):', BUFFER_METRES)
    print('Processing CRS:', METRIC_CRS)
    for case, delhi_only in [(1, True), (2, False)]:
        coverage = build_coverage(stations, delhi, delhi_only)
        path = COVERAGE_CASE_1_FILE if case == 1 else COVERAGE_CASE_2_FILE
        coverage.to_file(path, driver='GeoJSON', index=False)
        print(f'\nCASE {case}')
        print('Nonempty clipped station buffers:', len(coverage))
        print('Estimated coordinate buffers:', int(coverage.estimated_coordinate.sum()))
        print('Default eligible buffers:', int((~coverage.estimated_coordinate).sum()))
        print(coverage.groupby(['network', 'status']).size().unstack(fill_value=0).to_string())
        print('Output:', path)
    print('\nSpatial processing complete.')


if __name__ == '__main__':
    main()
