# When2Go — Smart Departure Planner

A traffic-aware driving planner that compares estimated travel times for multiple departure slots using the TomTom Orbis Geocoding and Routing APIs (v2). Built with Python, Streamlit, pandas and Folium.

**Live demo:** [When2Go on Streamlit Community Cloud](https://when2go-veena.streamlit.app/) — live traffic-aware route planning and an API-free synthetic sample mode; hosted on free tiers. Live mode is subject to TomTom's free monthly quota.

## Features

- Interactive synthetic sample mode with no TomTom key or API requests; clearly labeled and not for navigation.

- Geocode a starting location and destination.
- Compare current and near-future driving departures in configurable intervals.
- Recommend the shortest **driving duration** or the **earliest estimated arrival**, including waiting time.
- Request fastest, shortest or eco-friendly routing alternatives; inspect distances, traffic delays and estimated arrival times.
- Explore alternative routes on an interactive map and compare departure estimates in a chart.
- Save selected estimates to a private-to-session history; clear it whenever needed.

## How it works

```mermaid
flowchart LR
    A[Journey inputs] --> B[TomTom Geocoding]
    B --> C[TomTom Orbis Routing]
    C --> D[Compare departure slots]
    D --> E[Recommendation and alternatives]
    E --> F[Map and comparison chart]
```

The comparison uses the fastest returned alternative per sampled departure and ranks options with unrounded seconds. Route priority changes the alternatives requested from TomTom; the app does not independently estimate environmental impact.

## Quick start

Python 3.10+ is required. The sample mode runs without a TomTom key. For live routing, use a valid key on a free plan with no paid overages enabled.

```bash
git clone https://github.com/Veena2708/when-2-go.git
cd when-2-go
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

For optional live routing, copy `.env.example` to `.env` and enter your own TomTom API key with Geocoding and Routing access as `TOMTOM_API_KEY`. Never commit the populated file. Without a key, the app starts in synthetic sample mode.

```bash
python -m streamlit run when2go_streamlit.py
```

### Streamlit Community Cloud (free)

Use this repository, the approved branch, `when2go_streamlit.py` as the main file, and Python 3.12. `requirements.txt` is in the root. The sample mode needs no secret. For optional live routing, set the root-level `TOMTOM_API_KEY` in the app's Secrets settings (not Git). Use a newly created, restricted key (Geocoding and Routing); keep the provider account on Freemium and do not enable paid usage. Revoke the previously exposed credential separately. The web UI limits each live submission to two geocodes and up to seven routing requests. Sample mode does not fetch routes, geocodes, or map tiles.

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

Tests cover the API-free synthetic sample, route ranking, timezone-aware departure slots, validation, Orbis v2 authentication and geocoding query encoding, parsing and sanitized API errors. No real API key or network requests are required for these tests.

## Limitations and security

- Driving estimates depend on TomTom's coverage, traffic data, API quota and the sampled departure window. They are not guaranteed arrival times or a trained ML forecasting model.
- Only car routing is supported; the CLI no longer silently substitutes driving directions for bicycle routes.
- Session history stores selected **estimates** in Streamlit session state, not actual measured journey history. It is not written to a shared CSV.
- Location queries and coordinates are sent to TomTom. Maps use OpenStreetMap tiles. Generated HTML maps can contain location data; do not publish them unintentionally.
- A credential was previously committed. Revoke or rotate that old credential through TomTom. The current hosted app uses a separate fresh key stored only in Streamlit Secrets. Removing it from current files does not remove older Git history.
- The hosted demo defaults to synthetic sample mode. Select **Live traffic** to compare real TomTom driving estimates. The sample remains available if the free quota is exhausted. Neither mode guarantees arrival times.

## Hosted verification

On 29 December 2026, verified current-trip estimates, traffic delay, route map, and a 30-minute future departure comparison using the free TomTom integration on Streamlit Community Cloud. The displayed times are estimates that vary with traffic. The dashboard's free allowances are 20,000 monthly requests each for Geocoding and Routing; calls are blocked at the cap on Freemium.

## Author

G Veena Sahithi · [GitHub](https://github.com/Veena2708)


