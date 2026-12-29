# When2Go — Smart Departure Planner

A traffic-aware driving planner that compares estimated travel times for multiple departure slots using the TomTom Routing and Search APIs. Built with Python, Streamlit, pandas and Folium.

## Features

- Geocode a starting location and destination.
- Compare current and near-future driving departures in configurable intervals.
- Recommend the shortest **driving duration** or the **earliest estimated arrival**, including waiting time.
- Request fastest, shortest or eco-friendly routing alternatives; inspect distances, traffic delays and estimated arrival times.
- Explore alternative routes on an interactive map and compare departure estimates in a chart.
- Save selected estimates to a private-to-session history; clear it whenever needed.

## How it works

```mermaid
flowchart LR
    A[Journey inputs] --> B[TomTom Search]
    B --> C[TomTom Routing]
    C --> D[Compare departure slots]
    D --> E[Recommendation and alternatives]
    E --> F[Map and comparison chart]
```

The comparison uses the fastest returned alternative per sampled departure and ranks options with unrounded seconds. Route priority changes the alternatives requested from TomTom; the app does not independently estimate environmental impact.

## Quick start

Python 3.10+ and a TomTom API key are required.

```bash
git clone https://github.com/Veena2708/when-2-go.git
cd when-2-go
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and enter your own TomTom API key as `TOMTOM_API_KEY`. Never commit the populated file. In hosted environments, configure the environment variable securely.

```bash
python -m streamlit run when2go_streamlit.py
```

### Command-line interface

```bash
python tomtom_optimizer.py "Hitech City, Hyderabad" "Secunderabad" --window 60 --interval 10 --objective arrival --map routes_map.html
```

Use `--window 0` for a current-departure estimate. The HTML map is optional and generated locally.

## Project structure

| File | Purpose |
|---|---|
| `when2go_streamlit.py` | Streamlit interface, comparison chart and map |
| `routing.py` | Shared API client and departure ranking |
| `tomtom_optimizer.py` | Command-line planner and optional map export |
| `tests/test_routing.py` | Offline unit tests using mocked responses |
| `requirements.txt` | Python dependencies |
| `.env.example` | Empty configuration template |

## Testing

```bash
python -m unittest discover -s tests -v
```

Tests cover route ranking, timezone-aware departure slots, validation, geocoding URL encoding, parsing and sanitized API errors. No real API key or network requests are required for these tests.

## Limitations and security

- Driving estimates depend on TomTom's coverage, traffic data, API quota and the sampled departure window. They are not guaranteed arrival times or a trained ML forecasting model.
- Only car routing is supported; the CLI no longer silently substitutes driving directions for bicycle routes.
- Session history stores selected **estimates** in Streamlit session state, not actual measured journey history. It is not written to a shared CSV.
- Location queries and coordinates are sent to TomTom. Maps use OpenStreetMap tiles. Generated HTML maps can contain location data; do not publish them unintentionally.
- A credential was previously committed. Revoke or rotate it through TomTom before using this repository. Removing it from current files does not remove older Git history.
- Hosted demo is currently unavailable or unverified; use the local Streamlit instructions above. Redeploy only after rotating the previously committed TomTom key and configuring the new secret privately.

## Author

G Veena Sahithi · [GitHub](https://github.com/Veena2708)

