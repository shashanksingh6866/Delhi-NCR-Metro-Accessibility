## Live Dashboard
[Launch Interactive Dashboard](https://delhi-ncr-metro-accessibility.streamlit.app)

# Delhi–NCR Metro Accessibility Dashboard


An interactive geospatial analytics dashboard for visualizing metro and regional rapid transit accessibility across Delhi–NCR using spatial buffering, administrative boundary clipping and integrated transportation network analysis.

## Project Overview

The project evaluates spatial accessibility through 1 km straight-line catchment zones surrounding operational and under-construction railway stations. It integrates six transportation networks into a unified interactive visualization platform.

## Key Features

- Interactive geospatial dashboard built using Streamlit and Plotly.
- Integrated inventory of 392 station records across six transportation networks.
- 1 km station accessibility buffers using projected spatial coordinates.
- Two accessibility scenarios with coverage restricted to Delhi's administrative boundary.
- Infrastructure status-based and transportation network-based colour modes.
- Distinct station symbols for operational, construction, approved and proposed infrastructure.
- Dynamic network, infrastructure status and coordinate reliability filters.
- Station identity reconciliation, duplicate handling and coordinate validation.
- Offline map rendering without external map tile services or API keys.

## Transportation Networks

| Network | Operational | Construction | Approved | Proposed | Total |
|---|---:|---:|---:|---:|---:|
| Delhi Metro | 244 | 25 | 18 | 2 | 289 |
| Noida Metro | 21 | 0 | 0 | 7 | 28 |
| Rapid Metro Gurugram | 11 | 0 | 0 | 0 | 11 |
| Gurugram Metro Expansion | 0 | 14 | 13 | 0 | 27 |
| Namo Bharat (RRTS) | 15 | 0 | 0 | 0 | 15 |
| Meerut Metro | 12 | 1 | 0 | 9 | 22 |
| **Total** | **303** | **40** | **31** | **18** | **392** |

These counts represent the project's reconciled station inventory rather than independently certified official network totals.

## Accessibility Scenarios

### Case 1 — Delhi Stations Only

Includes eligible stations geographically located within Delhi's administrative boundary.

### Case 2 — Integrated Delhi–NCR

Includes eligible stations across Delhi–NCR whose 1 km accessibility buffers intersect Delhi's administrative boundary.

| Metric | Case 1 | Case 2 |
|---|---:|---:|
| Operational station buffers | 204 | 210 |
| Under-construction station buffers | 25 | 25 |
| Total intersecting buffers | 229 | 235 |

All displayed coverage polygons are clipped to Delhi's administrative boundary.

## Technology Stack

- **Programming:** Python
- **Data Processing:** Pandas, NumPy
- **Geospatial Processing:** GeoPandas, Shapely, PyProj, Pyogrio
- **Data Acquisition:** Requests, Overpass API
- **Visualization:** Plotly
- **Web Application:** Streamlit
- **Testing:** Pytest
- **Version Control:** Git, GitHub

## Data Processing Pipeline

1. Administrative boundary extraction
2. OpenStreetMap station data ingestion
3. Data cleaning and validation
4. Transportation network classification
5. Station identity reconciliation
6. Infrastructure status verification
7. Missing coordinate integration
8. Spatial buffering and boundary clipping
9. Interactive map visualization
10. Streamlit dashboard

## Coordinate Reference Systems

- Geographic CRS: EPSG:4326 — WGS 84
- Projected CRS: EPSG:32643 — WGS 84 / UTM Zone 43N
- Accessibility radius: 1,000 metres

## Local Installation

Clone the repository and navigate to the project directory.

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Launch the dashboard:

```bash
streamlit run dashboard/app.py
```

Open http://localhost:8501 in your browser.

## Data Sources and Attribution

- OpenStreetMap contributors — station locations and infrastructure information.
- Overpass API — OpenStreetMap data extraction.
- geoBoundaries — administrative boundary geometries.
- Delhi Metro Rail Corporation — station and corridor reference information.
- Gurugram Metro Rail Limited — Detailed Project Report and Environmental and Social Impact Assessment reference information.
- Manually reconciled station inventories and infrastructure classifications.

OpenStreetMap data © OpenStreetMap contributors, available under the Open Database License (ODbL).

https://www.openstreetmap.org/copyright

Administrative boundary data:

https://www.geoboundaries.org/

## Limitations

- Accessibility is based on straight-line distance rather than actual pedestrian routes or travel times.
- Estimated future station coordinates are approximate and excluded by default.
- Approved and proposed stations are displayed as markers without accessibility buffers.
- Infrastructure classifications represent a dated project snapshot and may change.
- The reconciled DMRC inventory is not an exhaustive, independently certified official station list.
- The dashboard visualizes spatial accessibility and does not calculate population coverage or accessibility percentages.

## Future Enhancements

- Walking-network-based accessibility analysis.
- Population-weighted transit accessibility.
- Individual metro corridor visualization.
- Automated infrastructure status updates.
- Historical accessibility comparison.
- Multimodal public transportation integration.

## End-to-End Pipeline Execution

The project provides a centralized pipeline orchestrator that executes all seven data processing stages sequentially.

```bash
python src/pipeline.py
```

The pipeline performs:

1. Delhi administrative boundary extraction.
2. OpenStreetMap data ingestion.
3. Data validation and classification.
4. Non-DMRC station verification.
5. DMRC station reconciliation.
6. Station coordinate verification and integration.
7. Spatial buffer generation and boundary clipping.

The orchestrator reuses cached raw data, reports execution time for each stage, and terminates immediately if any stage fails.

### Execution Benchmark

| Metric | Result |
|---|---:|
| Pipeline stages completed | 7/7 |
| Total execution time | 20.42 seconds |
| Final station records | 392 |
| Unresolved coordinates | 0 |
| Case 1 coverage buffers | 229 |
| Case 2 coverage buffers | 235 |

Execution time was measured locally using the cached dataset and may vary across environments.

### Launch Dashboard

After successful pipeline execution, launch the interactive dashboard:

```bash
streamlit run dashboard/app.py
```