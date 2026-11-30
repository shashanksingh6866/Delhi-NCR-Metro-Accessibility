from config import initialize_directories, DMRC_PROVISIONAL_FILE, STATION_COORDINATES_FILE, MISSING_COORDINATES_FILE, DELHI_BOUNDARY_FILE, VERIFIED_STATIONS_FILE, COORDINATE_AUDIT_FILE, UNRESOLVED_STATIONS_FILE
from pathlib import Path
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'data' / 'processed'
R = ROOT / 'data' / 'reference'
KEYS = ['network', 'station_name']
STATUSES = {'operational', 'under_construction', 'approved_tendering', 'proposed'}

def integrate_coordinates():
    initialize_directories()
    stations = gpd.read_file(DMRC_PROVISIONAL_FILE).to_crs(4326)
    coords = pd.read_csv(STATION_COORDINATES_FILE, dtype=str, keep_default_na=False, encoding='utf-8-sig')
    missing = pd.read_csv(MISSING_COORDINATES_FILE, dtype=str, keep_default_na=False, encoding='utf-8-sig')
    boundary = gpd.read_file(DELHI_BOUNDARY_FILE).to_crs(4326).geometry.union_all()
    required = set(KEYS + ['latitude','longitude','status','coordinate_source','coordinate_accuracy','verification_status','source_url','notes'])
    if required - set(coords.columns):
        raise ValueError(f'Missing coordinate columns: {required - set(coords.columns)}')
    for df in (stations, coords, missing):
        for col in KEYS:
            df[col] = df[col].astype(str).str.strip()
        if df.duplicated(KEYS).any():
            raise ValueError('Duplicate network/station identities in input')
    for col in ('latitude','longitude'):
        coords[col] = pd.to_numeric(coords[col], errors='coerce')
    lookup = {(r.network,r.station_name): r for r in coords.itertuples(index=False)}
    existing = set(zip(stations.network,stations.station_name))
    pending = set(zip(missing.network,missing.station_name))
    added, audit, unresolved = [], [], []
    def region(geom):
        return 'Delhi' if boundary.covers(geom) else 'Outside Delhi'
    print('Existing mapped stations:',len(stations))
    print('Coordinate entries:',len(coords))
    print('Pending stations:',len(missing))
    for m in missing.itertuples(index=False):
        key = (m.network,m.station_name)
        base = dict(network=m.network,station_name=m.station_name,status=m.status)
        r = lookup.get(key)
        reason = ''
        if key in existing: reason = 'identity_already_exists'
        elif r is None: reason = 'coordinate_not_found'
        elif m.status not in STATUSES or r.status != m.status: reason = 'status_mismatch'
        elif not (28.20 <= r.latitude <= 29.15 and 76.70 <= r.longitude <= 78.00): reason = 'invalid_or_outside_bbox'
        elif r.verification_status not in {'verified','estimated'}: reason = 'coordinate_not_verified_or_estimated'
        elif not r.coordinate_source.strip(): reason = 'missing_coordinate_source'
        if reason:
            unresolved.append(dict(base,reason=reason))
            audit.append(dict(base,result='unresolved',reason=reason))
            continue
        geom = Point(r.longitude,r.latitude)
        record = dict(base,latitude=float(r.latitude),longitude=float(r.longitude),region=region(geom),transport_type='RRTS' if m.network=='Namo Bharat' else 'Metro',source=r.coordinate_source,coordinate_source=r.coordinate_source,coordinate_accuracy=r.coordinate_accuracy,verification_status=r.verification_status,source_url=r.source_url,notes=r.notes)
        added.append(dict(record,geometry=geom))
        audit.append(dict(record,result='integrated',reason=''))
        existing.add(key)
    for network,name in sorted(set(lookup)-pending):
        audit.append(dict(network=network,station_name=name,result='unused_coordinate',reason='not_in_pending_inventory'))
    final = stations.copy()
    if added:
        final = gpd.GeoDataFrame(pd.concat([stations,gpd.GeoDataFrame(added,geometry='geometry',crs=4326)],ignore_index=True),geometry='geometry',crs=4326)
    if final.duplicated(KEYS).any() or final.geometry.isna().any() or final.geometry.is_empty.any() or not final.geometry.geom_type.eq('Point').all() or not final.status.isin(STATUSES).all():
        raise ValueError('Final dataset integrity check failed')
    final['region'] = final.geometry.map(region)
    final['latitude'] = final.geometry.y.astype('float64')
    final['longitude'] = final.geometry.x.astype('float64')
    if not final['latitude'].between(28.20, 29.15).all() or not final['longitude'].between(76.70, 78.00).all():
        raise ValueError('Final coordinates outside project bounding box')
    final.to_file(VERIFIED_STATIONS_FILE,driver='GeoJSON',index=False)
    pd.DataFrame(audit).to_csv(COORDINATE_AUDIT_FILE,index=False,encoding='utf-8-sig')
    pd.DataFrame(unresolved,columns=KEYS+['status','reason']).to_csv(UNRESOLVED_STATIONS_FILE,index=False,encoding='utf-8-sig')
    print('\nCOORDINATE INTEGRATION SUMMARY')
    print('Previously mapped stations:',len(stations))
    print('Newly integrated stations:',len(added))
    print('Unresolved stations:',len(unresolved))
    print('Final mapped stations:',len(final))
    print('CRS:',final.crs)
    print(pd.crosstab(final.network,final.status,margins=True).to_string())
    print(pd.crosstab(final.network,final.region,margins=True))

if __name__ == '__main__':
    integrate_coordinates()
