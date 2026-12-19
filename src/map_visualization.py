"""Offline Plotly map; union visible buffers by status to avoid overlap darkening."""
import plotly.graph_objects as go
from config import STATUS_COLORS, STATUS_LABELS, ROUTE_DASHES

NETWORK_COLORS = {"Delhi Metro":"#dc2626", "Noida Metro":"#0891b2", "Rapid Metro Gurugram":"#2563eb", "Gurugram Metro expansion":"#ca8a04", "Namo Bharat":"#9333ea", "Meerut Metro":"#16a34a"}

def polygons(g):
    if g.geom_type=='Polygon': yield g
    elif hasattr(g,'geoms'):
        for part in g.geoms: yield from polygons(part)

def make_map(boundary, stations, coverage, colour_mode="status", routes=None, show_stations=True, line_memberships=None):
    by_network = colour_mode == "network"
    fig=go.Figure()
    for p in polygons(boundary.geometry.union_all()):
        x,y=p.exterior.xy
        fig.add_trace(go.Scatter(x=list(x),y=list(y),mode='lines',line=dict(color='#64748b',width=2),name='Delhi boundary',showlegend=False,hoverinfo='skip'))
    for key in (NETWORK_COLORS if by_network else ("under_construction", "operational")):
        subset=coverage[coverage.network==key] if by_network else coverage[coverage.status==key]
        if subset.empty: continue
        # SVG path with opposite winding for interior rings preserves holes.
        from shapely.geometry.polygon import orient
        for p in polygons(subset.geometry.union_all()):
            p=orient(p,sign=1.0)
            path=' '.join('M '+' L '.join(f'{x},{y}' for x,y in ring.coords)+' Z' for ring in [p.exterior,*p.interiors])
            fig.add_shape(type='path',path=path,fillcolor=(NETWORK_COLORS[key] if by_network else STATUS_COLORS[key]),opacity=.25,line_width=0,layer='below')
    if routes is not None and not routes.empty:
        routes = routes.copy()
        routes["display_color"] = (routes.segment_status.map(STATUS_COLORS) if colour_mode == "status" else routes.network.map(NETWORK_COLORS) if by_network else routes.line_color)
        for (network, line, status, color), group in routes.groupby(["network", "line_name", "segment_status", "display_color"]):
            x, y, hover = [], [], []
            for r in group.itertuples():
                coords = list(r.geometry.coords)
                x.extend([c[0] for c in coords]+[None]); y.extend([c[1] for c in coords]+[None])
                label = f"{network} | {line}<br>{r.from_station} → {r.to_station}<br>{STATUS_LABELS[status]}"
                hover.extend([label]*len(coords)+[None])
            fig.add_trace(go.Scatter(x=x,y=y,mode="lines",line=dict(color=color,width=2.5,dash=ROUTE_DASHES[status]),name=f"{line} · {STATUS_LABELS[status]}",text=hover,hovertemplate="%{text}<extra></extra>"))
    if not show_stations:
        stations = stations.iloc[0:0]
    if colour_mode == "line":
        stations = stations.copy()
        memberships = line_memberships or {}
        stations["display_groups"] = [memberships.get((n,s), [(n, NETWORK_COLORS[n])]) for n,s in zip(stations.network,stations.station_name)]
        stations = stations.explode("display_groups")
        stations["display_name"] = stations.display_groups.map(lambda v:v[0])
        stations["display_color"] = stations.display_groups.map(lambda v:v[1])
    if colour_mode == "status":
        for status, group in stations.groupby('status'):
            fig.add_trace(go.Scatter(x=group.geometry.x,y=group.geometry.y,mode='markers',name=STATUS_LABELS[status],marker=dict(color=STATUS_COLORS[status],size=5),text=group.station_name+' | '+group.network,hovertemplate='%{text}<extra></extra>'))
    else:
        # SVG rings are anchored to station coordinates.
        import base64
        for network, group in stations.groupby('network' if by_network else 'display_name'):
            color = NETWORK_COLORS[network] if by_network else group.display_color.iloc[0]
            fig.add_trace(go.Scatter(x=[None], y=[None], mode='markers', name=network,
                marker=dict(color=color,size=9), hoverinfo='skip'))
            for status, part in group.groupby('status'):
                if status == 'operational':
                    fig.add_trace(go.Scatter(x=part.geometry.x,y=part.geometry.y,mode='markers',showlegend=False,marker=dict(color=color,size=7),text=part.station_name+' | '+part.network+' | '+STATUS_LABELS[status],hovertemplate='%{text}<extra></extra>'))
                    continue
                rings = {'under_construction':[13], 'approved_tendering':[7,13], 'proposed':[5,10,15]}[status]
                svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36">'
                if status == 'under_construction': svg += f'<circle cx="18" cy="18" r="5" fill="{color}"/>'
                for r in rings:
                    svg += f'<circle cx="18" cy="18" r="{r}" fill="none" stroke="{color}" stroke-width="2" stroke-dasharray="1 4" stroke-linecap="round"/>'
                svg += '</svg>'
                uri = 'data:image/svg+xml;base64,'+base64.b64encode(svg.encode()).decode()
                for point in part.geometry:
                    fig.add_layout_image(dict(source=uri,xref='x',yref='y',x=point.x,y=point.y,sizex=.009,sizey=.009/1.14,xanchor='center',yanchor='middle',sizing='contain',layer='above'))
                fig.add_trace(go.Scatter(x=part.geometry.x,y=part.geometry.y,mode='markers',showlegend=False,marker=dict(color=color,size=12,opacity=0.01),text=part.station_name+' | '+part.network+' | '+STATUS_LABELS[status],hovertemplate='%{text}<extra></extra>'))
    fig.update_layout(height=720,margin=dict(l=10,r=10,t=10,b=10),xaxis_title='Longitude',yaxis_title='Latitude',legend=dict(orientation='h',y=-0.15), )
    fig.update_yaxes(scaleanchor='x',scaleratio=1.14)
    return fig
