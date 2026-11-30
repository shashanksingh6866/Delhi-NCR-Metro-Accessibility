from config import initialize_directories, NON_DMRC_STATIONS_FILE, DMRC_REFERENCE_FILE, DMRC_PROVISIONAL_FILE, DMRC_RECONCILIATION_AUDIT_FILE, DMRC_PENDING_REVIEW_FILE
"""Reconcile DMRC against supplied report; unresolved records are not coverage-ready."""
from pathlib import Path
import re
import pandas as pd
import geopandas as gpd
BASE=Path(__file__).resolve().parents[1]
def norm(s):
    return re.sub(r'[^a-z0-9]', '', str(s).casefold())
# Explicit identity aliases, never distance or fuzzy matching.
ALIASES={
'A.I.I.M.S.':'AIIMS','GTB Nagar':'Guru Tegh Bahadur Nagar','Vishwa Vidyalaya':'Vishwavidyalaya','Rajendra Nagar':'Major Mohit Sharma Rajendra Nagar','Dwarka - Kakrola':'Dwarka','Badarpur':'Badarpur Border','N.H.P.C. Chowk':'NHPC Chowk','Surajmal Stadium':'Maharaja Surajmal Stadium','IGI Airport':'Airport (T-3)','Okhla NSIC':'NSIC Okhla','North Pitampura - Prashant Vihar':'Uttari Pitampura – Prashant Vihar','Nanaksar - Sonia Vihar':'Sonia Vihar / Nanaksar','Jagatpur - Wazirabad':'Jagatpur Village / Wazirabad','New Delhi Airport Express Terminal':'New Delhi','Shaheed Sthal':'Shaheed Sthal (New Bus Adda)','Shalimar Bagh Metro Station':'Shalimar Bagh','Mayur Vihar - I':'Mayur Vihar Phase-1','Noida Golf Course':'Golf Course','Barakhambha Road':'Barakhamba Road','Brigadier Hoshiyar Singh':'Brigadier Hoshiar Singh','Ghevra':'Ghevra Metro Station','Sarai Metro Station':'Sarai','Badhkal Mor':'Badkal Mor','Chawri Bazaar':'Chawri Bazar','Satguru Ramsingh Marg':'Satguru Ram Singh Marg','Madhuban Chowk':'Madhuban Chowk (Pitampura)','Sadar Bazar Cantonment':'Sadar Bazaar Cantonment'}
ALIASES.update({'Udyog Bhawan':'Seva Teerth','Mayur Vihar Pocket-1':'Shree Ram Mandir Mayur Vihar'})
A={norm(k):norm(v) for k,v in ALIASES.items()}
def identity(s):
    s=re.sub(r'\s*\((?:Blue|Pink|Yellow|Grey|Green|Red|Violet|Magenta) Line\)$','',str(s))
    k=norm(s); return A.get(k,k)
# Report's explicit upcoming interchange directory; other same-name candidates held.
FUTURE_LINKS={'Aerocity':'Delhi Aerocity','Azadpur':'Azadpur','Chirag Delhi':'Chirag Delhi','Delhi Gate':'Delhi Gate','Greater Kailash':'Greater Kailash','Inderlok':'Inderlok','Lajpat Nagar':'Lajpat Nagar','New Delhi':'New Delhi','Peeragarhi Chowk':'Peera Garhi','Pul Bangash':'Pul Bangash','R K Ashram Marg':'Ramakrishna Ashram Marg'}
RED={'Anaj Mandi','Barwala','Bawana','Bawana Ind. Area-I','Bawana Ind. Area-II','Bawana J.J. Colony','Narela','New Sanoth Colony','Puth Khurd','Sanoth',*[f'Sector-{n} Rohini' for n in [25,26,31,32,36,37]]}
# Only clear station assignments on report-described active construction corridors.
BUILD={'Andrews Ganj','Ajmal Khan Park','Ambedkar Nagar','Anandamayee Marg','Ashok Vihar','Daya Basti','Derawal Nagar','District Court','Ghanta Ghar/Sabji Manti','Keshavpur','Mahipalpur','Mangolpuri','Mashoodpur','Meerabagh','Nabi Karim','Paschim Vihar','Pushpanjali','Sadar Bazar','Saket G Block','Sarai Rohilla','Tigri','Tughlakabad Railway Colony','Vasantkunj Sector D','West Enclave','Rajpura'}
def run():
    initialize_directories()
    g=gpd.read_file(NON_DMRC_STATIONS_FILE).to_crs(4326)
    r=pd.read_csv(DMRC_REFERENCE_FILE); r['key']=r.station_name.map(identity)
    names=r.groupby('key').station_name.first().to_dict(); names.update({norm('Seva Teerth'):'Seva Teerth',norm('Shree Ram Mandir Mayur Vihar'):'Shree Ram Mandir Mayur Vihar'}); memberships=r.groupby('key').line.agg(lambda x:';'.join(dict.fromkeys(x))).to_dict()
    d=g[g.network=='Delhi Metro'].copy(); other=g[g.network!='Delhi Metro'].copy(); d['key']=d.station_name.map(identity)
    audit=[]; pending=[]; rows=[]; matched={}
    def log(row,action,reason,target=''):
        audit.append(dict(osm_id=row.osm_id,station_name=row.station_name,action=action,reason=reason,canonical_station=target))
    for key,group in d[d.status=='operational'].groupby('key'):
        if key not in names:
            for row in group.itertuples(): log(row,'review','not_in_report'); pending.append(dict(station_name=row.station_name,osm_id=row.osm_id,reason='not_in_report'))
            continue
        # Deterministic representative: node before way, then source ID; no spatial criterion.
        group=group.assign(rank=group.osm_type.ne('node').astype(int)).sort_values(['rank','osm_id']); rec=group.iloc[0].drop(labels=['rank','key']).to_dict()
        rec.update(station_name=names[key],lines=memberships[key],verification_status='report_matched',source_osm_ids=';'.join(group.osm_id),future_infrastructure='')
        matched[key]=rec; rows.append(rec)
        for i,row in enumerate(group.itertuples()): log(row,'retain' if i==0 else 'merge','explicit_identity',names[key])
    for row in d[d.status!='operational'].itertuples(index=False):
        n=row.station_name
        if n in {'Dwarka Sector-28','Saket D Block','Sheikh Sarai'}:
            log(row,'exclude','user_confirmed_exclusion'); continue
        if n in {'Domestic Airport','Kirti Nagar'}:
            key=identity('Terminal 1 – IGI Airport' if n=='Domestic Airport' else 'Kirti Nagar')
            if key in matched:
                rec=matched[key]; rec['source_osm_ids']+=';'+row.osm_id
                if n=='Domestic Airport': rec['future_infrastructure']+=';Golden Line Phase V(A):approved_tendering'
                log(row,'merge','confirmed_existing_identity',rec['station_name']); continue
        target=identity(FUTURE_LINKS.get(n,''))
        if target in matched:
            rec=matched[target]; rec['future_infrastructure']+=';'+n+':'+row.osm_id; log(row,'link_future','report_interchange',rec['station_name']); continue
        status='approved_tendering' if n in RED or n in {'Indra Gandhi Stadium','LNJP Hospital'} else 'under_construction' if n in BUILD else 'proposed' if n in {'Ghaziabad','Loni Border'} else 'review_pending'
        if status=='review_pending': pending.append(dict(station_name=n,osm_id=row.osm_id,reason='future_identity_or_status_unresolved')); log(row,'review',status); continue
        rec=d.loc[d.osm_id==row.osm_id].iloc[0].drop(labels=['key']).to_dict(); rec.update(station_name='Indira Gandhi Stadium' if n=='Indra Gandhi Stadium' else n,status=status,verification_status='provisional_corridor_assignment',lines='',source_osm_ids=row.osm_id); rows.append(rec); log(row,'retain',status,rec['station_name'])
    for key in sorted(set(names)-set(matched)): pending.append(dict(station_name=names[key],osm_id='',reason='report_station_missing_in_osm'))
    assert len(audit)==len(d) and len({x['osm_id'] for x in audit})==len(d)
    result=gpd.GeoDataFrame(pd.concat([other,gpd.GeoDataFrame(rows,geometry='geometry',crs=4326)],ignore_index=True),geometry='geometry',crs=4326)
    result.to_file(DMRC_PROVISIONAL_FILE,driver='GeoJSON')
    pd.DataFrame(audit).to_csv(DMRC_RECONCILIATION_AUDIT_FILE,index=False,encoding='utf-8-sig'); pd.DataFrame(pending,columns=['station_name','osm_id','reason']).to_csv(DMRC_PENDING_REVIEW_FILE,index=False,encoding='utf-8-sig')
    print('Report line entries:',len(r),'Unique report identities:',len(names)); print('DMRC input:',len(d),'Non-DMRC unchanged:',len(other)); print(pd.Series([x['status'] for x in rows]).value_counts().to_string()); print('Pending review:',len(pending)); print(pd.DataFrame(pending).to_string(index=False))
if __name__=='__main__': run()
