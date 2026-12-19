import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import geopandas as gpd
import pandas as pd
import streamlit as st
from config import *
from map_visualization import make_map
st.set_page_config(page_title='Delhi NCR Metro Accessibility',layout='wide')
st.title('Delhi–NCR Metro Accessibility')
@st.cache_data
def load(path,mtime): return gpd.read_file(path)
def read(path): return load(path,path.stat().st_mtime_ns)
case=st.sidebar.radio('Coverage case',[1,2],index=1,format_func=lambda x:COVERAGE_CASES[x])
colour_mode=st.sidebar.radio('Map colour mode',['status','network','line'],index=2,format_func=lambda x: {'status':'Infrastructure status','network':'Transportation network','line':'Individual metro lines'}[x])
networks=st.sidebar.multiselect('Networks',NETWORKS,default=list(NETWORKS))
statuses=[s for s in ('operational','under_construction','approved_tendering','proposed') if st.sidebar.checkbox(STATUS_LABELS[s],value=True)]
est=st.sidebar.checkbox('Include estimated coordinates',value=True)
show_stations=st.sidebar.checkbox('Show metro stations',value=True)
show_routes=st.sidebar.checkbox('Show route connections',value=True)
show_coverage=st.sidebar.checkbox('Show 1 km coverage',value=True)
boundary=read(DELHI_BOUNDARY_FILE)
all_stations=read(VERIFIED_STATIONS_FILE)
stations=all_stations
coverage=read(COVERAGE_CASE_1_FILE if case==1 else COVERAGE_CASE_2_FILE)
def filt(g):
    return g[g.network.isin(networks)&g.status.isin(statuses)&(est|g.verification_status.ne('estimated'))].copy()
stations=filt(stations); coverage=filt(coverage)
if case==1: stations=stations[stations.region==REGION_INSIDE]
st.caption('1 km straight-line buffers clipped to Delhi. Approved and proposed stations have no coverage buffers. Coordinates and corridor assignments may be provisional.')
if colour_mode in ('network','line'):
    st.caption('Station symbols: solid circle = operational; solid centre + dotted ring = construction; two dotted rings = approved/tendering; three dotted rings = proposed.')
else:
    st.caption('Green: operational; orange: construction; grey: approved/tendering; purple: proposed.')
routes=None
memberships={}
if ROUTE_SEQUENCE_FILE.is_file() and colour_mode=='line':
    reference=pd.read_csv(ROUTE_SEQUENCE_FILE)
    for key, group in reference.groupby(['network','station_name']):
        memberships[key]=list(group[['line_name','line_color']].drop_duplicates().itertuples(index=False,name=None))
if show_routes:
    if ROUTE_CONNECTIONS_FILE.is_file():
        routes=read(ROUTE_CONNECTIONS_FILE)
        routes=routes[routes.network.isin(networks)&routes.segment_status.isin(statuses)&(est|~routes.estimated_coordinate.astype(bool))].copy()
        if case==1:
            inside=set(zip(all_stations.loc[all_stations.region==REGION_INSIDE,'network'],all_stations.loc[all_stations.region==REGION_INSIDE,'station_name']))
            routes=routes.loc[[(n,a) in inside and (n,b) in inside for n,a,b in zip(routes.network,routes.from_station,routes.to_station)]]
        st.caption(f'{len(routes)} visible route segments. Solid = operational; dashed = construction; dash-dot = approved; dotted = proposed. Straight connections are schematic, not track geometry.')
    else:
        st.warning('Route file missing. Run python src/route_processing.py.')
if colour_mode=='line':
    st.caption('Coverage retains infrastructure-status colours. Stations without route assignments use network colours. Interchange markers may overlap.')
if not show_coverage: coverage=coverage.iloc[0:0]
st.plotly_chart(make_map(boundary,stations,coverage,colour_mode=colour_mode,routes=routes,show_stations=show_stations,line_memberships=memberships),use_container_width=True)
