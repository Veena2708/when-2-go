"""Command-line interface for When2Go."""
from argparse import ArgumentParser
from pathlib import Path
from zoneinfo import ZoneInfo

from routing import ROUTE_TYPES, RoutingError, departure_options, geocode, load_api_key, recommend


def main():
    parser = ArgumentParser(description="Compare traffic-aware driving departures.")
    parser.add_argument("origin")
    parser.add_argument("destination")
    parser.add_argument("--window", type=int, default=60, help="Minutes to compare; 0 for now only")
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--priority", choices=ROUTE_TYPES, default="fastest")
    parser.add_argument("--objective", choices=["duration", "arrival"], default="duration")
    parser.add_argument("--map", type=Path, help="Optional output HTML map")
    args = parser.parse_args()
    try:
        key = load_api_key()
        start = geocode(args.origin, key)
        end = geocode(args.destination, key)
        if start is None or end is None or start == end:
            raise RoutingError("Choose two distinct, valid locations.")
        options = departure_options(start, end, key, args.window, args.interval, args.priority)
        best = recommend(options, args.objective)
        if best is None:
            raise RoutingError("No driving routes found.")
        ist = ZoneInfo("Asia/Kolkata")
        print(f"Departure (IST): {best.time.astimezone(ist):%d %b %H:%M}")
        print(f"Driving time: {best.fastest.duration_seconds / 60:.1f} min")
        print(f"Arrival (IST): {best.arrival.astimezone(ist):%d %b %H:%M}")
        print(f"Distance: {best.fastest.distance_meters / 1000:.1f} km")
        if args.map:
            import folium
            m = folium.Map(location=start, tiles="OpenStreetMap")
            folium.Marker(start, tooltip="Start").add_to(m)
            folium.Marker(end, tooltip="Destination").add_to(m)
            folium.PolyLine(best.fastest.points, color="blue").add_to(m)
            m.fit_bounds(best.fastest.points)
            m.save(str(args.map))
            print(f"Map saved to {args.map}")
        return 0
    except RoutingError as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
