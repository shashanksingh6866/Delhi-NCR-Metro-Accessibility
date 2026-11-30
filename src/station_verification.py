"""Apply confirmed non-DMRC decisions; never deduplicate by distance."""
import json
import re
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

from config import (
    VALIDATED_STATIONS_FILE, STATIONS_FOR_REVIEW_FILE,
    STATION_CORRECTIONS_FILE, DELHI_BOUNDARY_FILE,
    NON_DMRC_STATIONS_FILE, MISSING_COORDINATES_FILE,
    NON_DMRC_INVENTORY_FILE, GEOGRAPHIC_CRS,
    initialize_directories,
)
NETWORKS = {'Namo Bharat', 'Noida Metro', 'Rapid Metro Gurugram', 'Meerut Metro', 'Gurugram Metro expansion'}
# Explicit name aliases, not spatial matches.
ALIASES = {('Meerut Metro', 'Bhaisali'): 'Bhainsali', ('Meerut Metro', 'Brahmpuri'): 'Brahmapuri'}
# Explicit record IDs from the manual review file.
IDS = {('Namo Bharat','Duhai Depot'):'node/11293126096', ('Noida Metro','Depot Station'):'node/4849447792', ('Noida Metro','Greater Noida Sector 4 Station'):'node/7944688533', ('Meerut Metro','Gandhi Ashram'):'node/7944688619', ('Meerut Metro','Shahpeer Gate'):'node/7944688642', ('Meerut Metro','Sharadhapuri Phase 2'):'node/7944688643', ('Meerut Metro','Tej Garhi'):'node/7944688661', ('Meerut Metro','Rajban Bazar'):'node/7944688665', ('Meerut Metro','Hapur Adda Chauraha'):'node/7944688667', ('Meerut Metro','Baccha Park'):'node/7944688683', ('Meerut Metro','Jagrati Vihar'):'node/7944688701', ('Meerut Metro','Meerut Cantt. Railway Station'):'node/7944688705'}
SHARED = {'Meerut South','Shatabdi Nagar','Begumpul','Modipuram'}

def norm(s):
    return re.sub(r'\s+', ' ', str(s).strip()).casefold()

def run():
    initialize_directories()
    original=gpd.read_file(VALIDATED_STATIONS_FILE).to_crs(GEOGRAPHIC_CRS)
    review=pd.read_csv(STATIONS_FOR_REVIEW_FILE, dtype=str, keep_default_na=False)
    decisions=pd.read_csv(STATION_CORRECTIONS_FILE, dtype=str, keep_default_na=False)
    d=decisions[decisions.network.isin(NETWORKS)].copy()
    mask=(d.network=='Namo Bharat') & (d.station_name=='Duhai Depot')
    assert mask.sum()==1
    d.loc[mask,['manual_status','action','osm_id']]=['operational','retain_or_add','node/11293126096']
    assert not d.duplicated(['network','station_name']).any()
    d=d[d.action!='exclude']
    assert len(d)==103, 'Unexpected manual inventory count'
    boundary=gpd.read_file(DELHI_BOUNDARY_FILE).to_crs(GEOGRAPHIC_CRS).geometry.union_all()
    pool=pd.concat([pd.DataFrame(original.drop(columns='geometry')),review],ignore_index=True)
    rows=[]; pending=[]; audit=[]
    for r in d.itertuples(index=False):
        key=(r.network,r.station_name)
        target=ALIASES.get(key,r.station_name)
        oid=IDS.get(key,r.osm_id)
        source_network='Namo Bharat' if r.network=='Meerut Metro' and r.station_name in SHARED else r.network
        if oid:
            candidates=pool[pool.osm_id==oid]
        else:
            candidates=pool[(pool.network==source_network)&(pool.station_name.map(norm)==norm(target))]
        # Ambiguous records are not silently merged or selected.
        reason='missing_coordinates' if len(candidates)==0 else 'ambiguous_source_records' if len(candidates)>1 else ''
        if reason:
            pending.append(dict(network=r.network,station_name=r.station_name,status=r.manual_status,reason=reason,candidate_osm_ids=';'.join(candidates.osm_id.astype(str))))
        else:
            record=candidates.iloc[0].to_dict()
            record.pop('review_reason',None)
            point=Point(float(record['longitude']),float(record['latitude']))
            record.update(network=r.network,station_name=r.station_name,status=r.manual_status,transport_type='RRTS' if r.network=='Namo Bharat' else 'Metro',region='Delhi' if boundary.covers(point) else 'Outside Delhi',verification_status='manual_confirmed',geometry=point)
            rows.append(record)
        audit.append(dict(network=r.network,station_name=r.station_name,status=r.manual_status,coordinate_status=reason or 'osm_matched'))
    # Keep DMRC features unchanged; shared RRTS/Metro source IDs are intentional.
    dmrc=original[original.network=='Delhi Metro'].copy()
    updated=gpd.GeoDataFrame(rows,geometry='geometry',crs=GEOGRAPHIC_CRS)
    result=gpd.GeoDataFrame(pd.concat([dmrc,updated],ignore_index=True),geometry='geometry',crs=GEOGRAPHIC_CRS)
    assert len(updated)+len(pending)==103
    assert len(result[result.network=='Delhi Metro'])==len(dmrc)
    result.to_file(NON_DMRC_STATIONS_FILE,driver='GeoJSON')
    pd.DataFrame(pending).to_csv(MISSING_COORDINATES_FILE,index=False)
    pd.DataFrame(audit).to_csv(NON_DMRC_INVENTORY_FILE,index=False)
    print('Confirmed non-DMRC entries:',len(d))
    print('Mapped non-DMRC entries:',len(updated))
    print('Pending coordinate/identity review:',len(pending))
    print('DMRC records unchanged:',len(dmrc))
    print(pd.crosstab(d.network,d.manual_status).to_string())

if __name__=='__main__':
    run()
