"""Build straight-line route segments from the curated ordered reference."""
from pathlib import Path
import re
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[1]
STATIONS = ROOT / 'data/final/stations/verified_metro_stations.geojson'
ROUTES = ROOT / 'data/reference/corridors/route_station_sequence.csv'
OUTPUT = ROOT / 'data/final/corridors/metro_route_connections.geojson'
STATUSES = {'operational', 'under_construction', 'approved_tendering', 'proposed'}


def build_segments(stations, routes):
    keys = ['network', 'station_name']
    if stations.crs is None:
        raise ValueError('Station CRS is missing')
    stations = stations.to_crs('EPSG:4326')
    if stations.duplicated(keys).any():
        raise ValueError('Duplicate station identities')
    if stations.geometry.isna().any() or stations.geometry.is_empty.any() or not stations.geometry.is_valid.all() or not stations.geom_type.eq('Point').all():
        raise ValueError('Invalid station point geometry')
    lookup = stations.set_index(keys)
    required = keys + ['route_id', 'sequence', 'segment_status', 'line_name', 'corridor_name', 'line_color', 'source', 'source_url', 'verification_status', 'reference_date']
    if missing := set(required) - set(routes.columns):
        raise ValueError(f'Missing route columns: {missing}')
    routes = routes.copy()
    routes['sequence'] = pd.to_numeric(routes['sequence'], errors='raise')
    if routes[required].drop(columns=['segment_status', 'source_url']).isna().any().any():
        raise ValueError('Missing route metadata')
    if routes.duplicated(['route_id', 'sequence']).any():
        raise ValueError('Duplicate route sequence keys')
    records = []
    for route_id, group in routes.groupby('route_id', sort=False):
        group = group.sort_values('sequence')
        if group.sequence.tolist() != list(range(1, len(group)+1)) or len(group) < 2:
            raise ValueError(f'Invalid sequence: {route_id}')
        for col in ['network', 'line_name', 'corridor_name', 'line_color']:
            if group[col].nunique() != 1:
                raise ValueError(f'Inconsistent {col}: {route_id}')
        if not re.fullmatch(r'#[0-9a-fA-F]{6}', group.line_color.iloc[0]):
            raise ValueError(f'Invalid colour: {route_id}')
        if pd.notna(group.segment_status.iloc[-1]) or not group.segment_status.iloc[:-1].isin(STATUSES).all():
            raise ValueError(f'Invalid segment status placement: {route_id}')
        rows = list(group.itertuples(index=False))
        for a, b in zip(rows, rows[1:]):
            ka, kb = (a.network, a.station_name), (b.network, b.station_name)
            if ka not in lookup.index or kb not in lookup.index:
                raise ValueError(f'Unmatched station: {ka} / {kb}')
            start, end = lookup.loc[ka], lookup.loc[kb]
            geom = LineString([start.geometry, end.geometry])
            if not geom.is_valid or geom.is_empty or geom.length == 0:
                raise ValueError(f'Invalid segment: {route_id} {a.station_name} -> {b.station_name}')
            estimated = any(str(s.get('verification_status', '')).lower() == 'estimated' for s in (start, end))
            records.append(dict(segment_id=f'{route_id}_{int(a.sequence):03d}', route_id=route_id, network=a.network, line_name=a.line_name, corridor_name=a.corridor_name, from_station=a.station_name, to_station=b.station_name, sequence=int(a.sequence), segment_status=a.segment_status, status=a.segment_status, line_color=a.line_color, source=a.source, source_url=a.source_url, verification_status=a.verification_status, reference_date=a.reference_date, estimated_coordinate=estimated, geometry=geom))
    result = gpd.GeoDataFrame(records, geometry='geometry', crs='EPSG:4326')
    if len(result) != routes.segment_status.notna().sum() or result.segment_id.duplicated().any():
        raise ValueError('Segment count or identity mismatch')
    return result


def main():
    stations = gpd.read_file(STATIONS)
    routes = pd.read_csv(ROUTES, encoding='utf-8-sig')
    result = build_segments(stations, routes)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_name('metro_route_connections.tmp.geojson')
    result.to_file(temporary, driver='GeoJSON', index=False)
    temporary.replace(OUTPUT)
    print('Input stations:', len(stations))
    print('Route entries:', len(routes))
    print('Route sections:', result.route_id.nunique())
    print('Generated segments:', len(result))
    print(result.segment_status.value_counts().to_string())
    print('Invalid geometries:', (~result.geometry.is_valid).sum())
    print('Estimated-coordinate segments:', result.estimated_coordinate.sum())
    print('CRS:', result.crs)
    print('Saved:', OUTPUT)


if __name__ == '__main__':
    main()