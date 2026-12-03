# Flood Volume and Canal Capacity Checker

Streamlit app (Python 3.11) that computes flood volume from a storm hydrograph, checks drainage canal capacity,
and estimates overflow. The three numerical methods are implemented from scratch in `core/`.

## Run
Requires Python 3.11. The four commands (Windows):
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
Or just run `run_app.bat` (Windows) / `./run_app.sh` (macOS/Linux), which do all four steps.
The app works offline and uses relative paths only.

Tests: `pip install -r requirements-dev.txt && python -m pytest -q`

## Structure
| Path | Purpose |
|---|---|
| `core/rating_curve.py` | Method 1 - linear regression, R² |
| `core/integration.py` | Method 2 - Trapezoidal + Simpson's 1/3 (with requirement checks) |
| `core/normal_depth.py` | Method 3 - Newton-Raphson on Manning's equation |
| `core/canal_geometry.py` | Area, perimeter, Manning discharge and its derivative |
| `core/flood_analysis.py` | Combines the methods: capacity, overflow, verdict |
| `data/` | CSV loading and validation |
| `export/` | CSV export |
| `ui/`, `app.py` | Streamlit interface |
| `sample_data/` | Three test cases (realistic, simple, invalid rating curve) |
| `tests/` | Unit, integration and headless app tests + `manual_verification.md` |

## CSV formats
- `canal_parameters.csv`: `parameter,value` rows: bottom_width_m, side_slope_z, channel_slope, manning_n, canal_depth_m, freeboard_m
- `rating_curve.csv`: `water_level_m,discharge_m3s`
- `hydrograph.csv`: one of `time_s` / `time_min` / `time_hr`, plus `discharge_m3s`

## Key assumptions
Normal depth is solved for the peak flow; capacity = Manning discharge at (canal depth − freeboard); the rating curve
is a cross-check of that capacity; no channel storage/routing; overflow = ∫max(Q − Q_cap, 0)dt with interpolated crossings.
