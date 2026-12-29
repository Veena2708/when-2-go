import io
import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

from routing import Departure, Route, RoutingError, demo_departures, departure_options, geocode, get_routes, recommend

NOW = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
START, END = (17.4, 78.4), (17.5, 78.5)
POINTS = (START, END)


def route(seconds):
    return Route(seconds, 0, 1000, POINTS)


def payload():
    return {"routes": [{"summary": {"travelTimeInSeconds": 97, "trafficDelayInSeconds": 10, "lengthInMeters": 1000},
                         "legs": [{"points": [{"latitude": 17.4, "longitude": 78.4}]}]}]}


class RoutingTests(unittest.TestCase):
    def test_shortest_drive_and_earliest_arrival_differ(self):
        immediate = Departure(NOW, (route(1200), route(1500)))
        later = Departure(NOW + timedelta(minutes=30), (route(600),))
        self.assertEqual(recommend([immediate, later], "duration"), later)
        self.assertEqual(recommend([immediate, later], "arrival"), immediate)

    def test_ranking_uses_seconds_and_alternatives(self):
        a = Departure(NOW, (route(99), route(61)))
        b = Departure(NOW + timedelta(minutes=5), (route(65),))
        self.assertIs(recommend([b, a]), a)

    @patch("routing.get_routes", return_value=(route(120),))
    def test_immediate_slot_and_future_times(self, mock):
        options = departure_options(START, END, "fake", 20, 10, now=NOW)
        self.assertEqual(len(options), 3)
        self.assertIsNone(mock.call_args_list[0].args[3])
        self.assertEqual(mock.call_args_list[1].args[3], NOW + timedelta(minutes=10))
        self.assertEqual(options[-1].time, NOW + timedelta(minutes=20))

    def test_invalid_interval(self):
        with self.assertRaises(RoutingError):
            departure_options(START, END, "fake", 20, 0, now=NOW)

    @patch("routing.urlopen")
    def test_geocode_encodes_location_and_sets_timeout(self, mock):
        mock.return_value = io.BytesIO(json.dumps({"results":[{"position":{"type":"Point","coordinates":[78.4,17.4]}}]}).encode())
        self.assertEqual(geocode("A/B #1", "fake"), START)
        request = mock.call_args.args[0]
        self.assertEqual(urlparse(request.full_url).path, "/maps/orbis/places/geocode")
        self.assertEqual(parse_qs(urlparse(request.full_url).query), {"query": ["A/B #1"]})
        self.assertEqual(request.get_header("Tomtom-api-key"), "fake")
        self.assertEqual(request.get_header("Tomtom-api-version"), "2")
        self.assertEqual(request.get_header("Attributes"), "results.position")
        self.assertNotIn("fake", request.full_url)
        self.assertEqual(mock.call_args.kwargs["timeout"], 15)

    @patch("routing.urlopen")
    def test_routing_auth_and_response(self, mock):
        mock.return_value = io.BytesIO(json.dumps(payload()).encode())
        self.assertEqual(get_routes(START, END, "fake")[0].duration_seconds, 97)
        request = mock.call_args.args[0]
        query = parse_qs(urlparse(request.full_url).query)
        self.assertEqual(query["key"], ["fake"])
        self.assertEqual(query["traffic"], ["live"])
        self.assertEqual(request.get_header("Tomtom-api-version"), "2")

    @patch("routing._request", return_value=payload())
    def test_parses_exact_duration(self, mock):
        item = get_routes(START, END, "fake", NOW, "eco-friendly")[0]
        self.assertEqual(item.duration_seconds, 97)
        self.assertTrue(mock.call_args.args[0].startswith("/maps/orbis/routing/calculateRoute/"))
        self.assertEqual(mock.call_args.args[1]["routeType"], "efficient")
        self.assertEqual(mock.call_args.args[1]["traffic"], "live")
        self.assertIn("+00:00", mock.call_args.args[1]["departAt"])

    @patch("routing.urlopen", side_effect=HTTPError("https://example.invalid/", 403, "denied", {}, None))
    def test_credential_error_identifies_geocoding(self, mock):
        with self.assertRaisesRegex(RoutingError, "Geocoding.*HTTP 403") as error:
            geocode("Example", "FAKE_SECRET")
        self.assertNotIn("FAKE_SECRET", str(error.exception))

    @patch("routing.urlopen", side_effect=HTTPError("https://example.invalid/?key=FAKE_SECRET", 429, "quota", {}, None))
    def test_error_does_not_expose_key(self, mock):
        with self.assertRaisesRegex(RoutingError, "request limit") as error:
            geocode("Example", "FAKE_SECRET")
        self.assertNotIn("FAKE_SECRET", str(error.exception))

    @patch("routing.urlopen", side_effect=URLError("FAKE_SECRET"))
    def test_network_error_is_sanitized(self, mock):
        with self.assertRaises(RoutingError) as error:
            geocode("Example", "FAKE_SECRET")
        self.assertNotIn("FAKE_SECRET", str(error.exception))

    @patch("routing._request", side_effect=AssertionError("no API calls in sample mode"))
    def test_sample_demo_without_api(self, mock):
        options = demo_departures()
        self.assertEqual(len(options), 4)
        self.assertEqual(recommend(options, "arrival").time, options[0].time)
        self.assertEqual(recommend(options, "duration").time, options[-1].time)
        self.assertTrue(all(not route.points for option in options for route in option.routes))
        mock.assert_not_called()

    def test_empty_recommendation(self):
        self.assertIsNone(recommend([]))


if __name__ == "__main__":
    unittest.main()
