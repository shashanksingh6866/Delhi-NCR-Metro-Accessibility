import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import geopandas as gpd
import streamlit as st
from config import *
from map_visualization import make_map
st.set_page_config(page_title='Delhi NCR Metro Accessibility',layout='wide')
st.title('Delhi–NCR Metro Accessibility')
@st.cache_data
def load(path,mtime): return gpd.read_file(path)
def read(path): return load(path,path.stat().st_mtime_ns)
case=st.sidebar.radio('Coverage case',[1,2],format_func=lambda x:COVERAGE_CASES[x])
colour_mode=st.sidebar.radio('Map colour mode',['status','network'],format_func=lambda x: 'Infrastructure status' if x=='status' else 'Transportation network')
networks=st.sidebar.multiselect('Networks',NETWORKS,default=list(NETWORKS))
statuses=[s for s in ('operational','under_construction','approved_tendering','proposed') if st.sidebar.checkbox(STATUS_LABELS[s],value=s in COVERAGE_ELIGIBLE_STATUSES)]
est=st.sidebar.checkbox('Include estimated coordinates',value=INCLUDE_ESTIMATED_COORDINATES_DEFAULT)
boundary=read(DELHI_BOUNDARY_FILE)
stations=read(VERIFIED_STATIONS_FILE)
coverage=read(COVERAGE_CASE_1_FILE if case==1 else COVERAGE_CASE_2_FILE)
def filt(g):
    return g[g.network.isin(networks)&g.status.isin(statuses)&(est|g.verification_status.ne('estimated'))].copy()
stations=filt(stations); coverage=filt(coverage)
if case==1: stations=stations[stations.region==REGION_INSIDE]
st.caption('1 km straight-line buffers clipped to Delhi. Approved and proposed stations have no coverage buffers. Coordinates and corridor assignments may be provisional.')
if colour_mode=='network':
    st.caption('Station symbols: solid circle = operational; solid centre + dotted ring = construction; two dotted rings = approved/tendering; three dotted rings = proposed.')
else:
    st.caption('Green: operational; orange: construction; grey: approved/tendering; purple: proposed.')
st.plotly_chart(make_map(boundary,stations,coverage,colour_mode=colour_mode),use_container_width=True)
