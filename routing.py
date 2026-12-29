"""TomTom client and departure comparison, shared by the web app and CLI."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROUTE_TYPES = {"fastest": "fast", "shortest": "short", "eco-friendly": "efficient"}


class RoutingError(Exception):
    """Safe, user-facing error; never include request URLs or API keys."""


@dataclass(frozen=True)
class Route:
    duration_seconds: int
    delay_seconds: int
    distance_meters: int
    points: tuple


@dataclass(frozen=True)
class Departure:
    time: datetime
    routes: tuple

    @property
    def fastest(self):
        return min(self.routes, key=lambda route: route.duration_seconds)

    @property
    def arrival(self):
        return self.time + timedelta(seconds=self.fastest.duration_seconds)


def load_api_key():
    from dotenv import load_dotenv
    load_dotenv()
    return os.getenv("TOMTOM_API_KEY", "").strip()


def _request(path, params, key, *, attributes=None):
    if not key:
        raise RoutingError("Set TOMTOM_API_KEY before requesting traffic data.")
    headers = {"TomTom-Api-Version": "2", "Accept": "application/json"}
    if attributes:
        headers.update({"TomTom-Api-Key": key, "Attributes": attributes})
    else:
        # Orbis Routing v2 requires the key as a query parameter.
        params = {**params, "key": key}
    url = "https://api.tomtom.com" + path + "?" + urlencode(params)
    request = Request(url, headers=headers)
    try:
        with urlopen(request, timeout=15) as response:
            data = json.load(response)
    except HTTPError as exc:
        if exc.code in (401, 403):
            service = "Geocoding" if attributes else "Routing"
            message = f"TomTom {service} rejected the API credentials (HTTP {exc.code}). Check your key and permissions."
        elif exc.code == 429:
            message = "TomTom request limit reached. Try again later."
        else:
            message = f"TomTom returned HTTP {exc.code}. Check the request and try again."
        raise RoutingError(message) from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise RoutingError("Could not retrieve valid data from TomTom. Try again later.") from None
    if not isinstance(data, dict) or "error" in data:
        raise RoutingError("TomTom returned an unexpected response.")
    return data


def _point(lat, lon):
    lat, lon = float(lat), float(lon)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Invalid coordinates")
    return lat, lon


def geocode(location, key):
    location = location.strip()
    if not location:
        raise RoutingError("Enter a location.")
    data = _request("/maps/orbis/places/geocode", {"query": location}, key,
                    attributes="results.position")
    try:
        results = data["results"]
        if not results:
            return None
        pos = results[0]["position"]
        if pos["type"] != "Point":
            raise ValueError("Unexpected geocoding geometry")
        lon, lat = pos["coordinates"][:2]
        return _point(lat, lon)
    except (KeyError, TypeError, ValueError, IndexError):
        raise RoutingError("TomTom returned invalid geocoding data.") from None


def get_routes(start, end, key, departure=None, priority="fastest"):
    if priority not in ROUTE_TYPES:
        raise RoutingError("Choose a supported route priority.")
    if departure is not None and departure.tzinfo is None:
        raise RoutingError("Departure time must include a time zone.")
    path = f"/maps/orbis/routing/calculateRoute/{start[0]},{start[1]}:{end[0]},{end[1]}/json"
    params = {"traffic": "live", "routeType": ROUTE_TYPES[priority],
              "travelMode": "car", "maxAlternatives": 3}
    if departure is not None:
        params["departAt"] = departure.astimezone(timezone.utc).isoformat(timespec="seconds")
    data = _request(path, params, key)
    try:
        routes = []
        for item in data["routes"]:
            s = item["summary"]
            duration = int(s["travelTimeInSeconds"])
            delay = int(s.get("trafficDelayInSeconds", 0))
            distance = int(s["lengthInMeters"])
            if min(duration, delay, distance) < 0:
                raise ValueError("Negative route metric")
            points = tuple(_point(p["latitude"], p["longitude"])
                           for leg in item["legs"] for p in leg["points"])
            if not points:
                raise ValueError("Missing route geometry")
            routes.append(Route(duration, delay, distance, points))
        return tuple(routes)
    except (KeyError, TypeError, ValueError, OverflowError):
        raise RoutingError("TomTom returned invalid routing data.") from None


def departure_options(start, end, key, window=60, interval=10, priority="fastest", now=None):
    if not isinstance(window, int) or not isinstance(interval, int) or not 5 <= interval <= 30 or not 0 <= window <= 120:
        raise RoutingError("Use a 0–120 minute window and a 5–30 minute interval.")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise RoutingError("Departure time must include a time zone.")
    # Immediate route omits departAt; future slots have an offset-aware timestamp.
    options = []
    for minutes in range(0, window + 1, interval):
        time = now + timedelta(minutes=minutes)
        routes = get_routes(start, end, key, None if minutes == 0 else time, priority)
        if routes:
            options.append(Departure(time, routes))
    return options


def recommend(options, objective="duration"):
    if objective == "duration":
        return min(options, key=lambda x: (x.fastest.duration_seconds, x.time), default=None)
    if objective == "arrival":
        return min(options, key=lambda x: (x.arrival, x.time), default=None)
    raise ValueError("Unknown objective")

def demo_departures():
    """Fixed synthetic timings; no geographic route, API requests or current traffic."""
    start = datetime(2026, 1, 1, 3, 30, tzinfo=timezone.utc)
    # Deliberately different optimal driving duration and arrival time.
    values = [(0, 35, 12), (10, 29, 6), (20, 24, 2), (30, 22, 0)]
    return [
        Departure(start + timedelta(minutes=minute), (
            Route(duration * 60, delay * 60, 12000, ()),
            Route((duration + 4) * 60, max(0, delay - 2) * 60, 15000, ()),
        ))
        for minute, duration, delay in values
    ]
