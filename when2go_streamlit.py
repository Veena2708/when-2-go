"""When2Go — Streamlit departure planner."""
from datetime import timedelta
from zoneinfo import ZoneInfo

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from routing import RoutingError, demo_departures, departure_options, geocode, load_api_key, recommend

IST = ZoneInfo("Asia/Kolkata")


def display_time(value):
    return value.astimezone(IST).strftime("%d %b, %I:%M %p")


def route_map(start, end, routes, selected):
    result = folium.Map(location=start, tiles="OpenStreetMap", zoom_start=11)
    folium.Marker(start, tooltip="Start", icon=folium.Icon(color="green")).add_to(result)
    folium.Marker(end, tooltip="Destination", icon=folium.Icon(color="red")).add_to(result)
    for index, route in enumerate(routes):
        if index != selected:
            folium.PolyLine(route.points, color="#64748b", weight=4, opacity=0.5,
                            tooltip=f"Alternative {index + 1}").add_to(result)
    folium.PolyLine(routes[selected].points, color="#2563eb", weight=6, opacity=0.9,
                    tooltip="Selected route").add_to(result)
    result.fit_bounds([start, end, *routes[selected].points])
    return result


st.set_page_config(page_title="When2Go | Smart departure planner", page_icon="🚗", layout="wide")
st.title("When2Go")
st.caption("Compare traffic-aware driving routes and departure times · India Standard Time (IST)")
key = load_api_key()
with st.sidebar:
    st.header("Plan a journey")
    modes = ["Sample demo"] + (["Live traffic"] if key else [])
    mode = st.radio("Mode", modes)
    if not key:
        st.caption("Live traffic is unavailable until the host configures a TomTom key. Explore the sample without API requests.")
    if st.session_state.get("active_mode") != mode:
        for field in ("journey_result", "departure_idx", "route_idx", "saved_estimates"):
            st.session_state.pop(field, None)
        st.session_state.active_mode = mode
    submitted = False
    if mode == "Sample demo":
        objective = st.radio("Recommend by", ["duration", "arrival"],
                             format_func=lambda x: "Shortest drive time" if x == "duration" else "Earliest arrival",
                             key="sample_objective")
    else:
        with st.form("journey"):
            origin = st.text_input("Starting location", placeholder="e.g. Hitech City, Hyderabad")
            destination = st.text_input("Destination", placeholder="e.g. Secunderabad")
            priority = st.selectbox("Route priority", ["fastest", "shortest", "eco-friendly"],
                                    format_func=lambda x: x.title())
            compare_future = st.checkbox("Compare future departures", value=False)
            window = st.slider("Search window (minutes)", 10, 60, 30, step=10)
            interval = st.slider("Interval (minutes)", 10, 30, 10, step=5)
            objective = st.radio("Recommend by", ["duration", "arrival"],
                                 format_func=lambda x: "Shortest drive time" if x == "duration" else "Earliest arrival")
            submitted = st.form_submit_button("Compare routes", type="primary")
        st.caption("Each submission uses two geocoding requests and up to seven routing requests. Driving estimates can change.")

if mode == "Sample demo":
    st.info("Sample demo: all timings and distances are synthetic. No traffic, geocoding or map requests are made. Not for journey planning.")
    options = demo_departures()
    if "journey_result" not in st.session_state:
        st.session_state.departure_idx = options.index(recommend(options, objective))
    st.session_state.journey_result = ("Sample origin", "Sample destination", None, None, options, objective)

if submitted:
    for field in ("journey_result", "departure_idx", "route_idx"):
        st.session_state.pop(field, None)
    try:
        if not origin.strip() or not destination.strip():
            raise RoutingError("Enter both locations.")
        with st.spinner("Looking up locations and traffic estimates…"):
            start = geocode(origin, key)
            end = geocode(destination, key)
            if start is None or end is None:
                raise RoutingError("One or both locations could not be found. Try more specific addresses.")
            if start == end:
                raise RoutingError("Choose different starting and destination locations.")
            options = departure_options(start, end, key, window if compare_future else 0, interval, priority)
        if not options:
            raise RoutingError("No driving routes found for this journey.")
        best = recommend(options, objective)
        st.session_state.journey_result = (origin.strip(), destination.strip(), start, end, options, objective)
        st.session_state.departure_idx = options.index(best)
    except RoutingError as exc:
        st.error(str(exc))

if "journey_result" not in st.session_state:
    st.info("Enter your journey details to compare routes.")
    st.stop()

origin, destination, start, end, options, objective = st.session_state.journey_result
best = recommend(options, objective)
st.subheader(f"{origin} → {destination}")
st.caption("The recommendation compares the fastest alternative for each sampled departure."
           if mode == "Sample demo" else
           "The recommendation compares the fastest returned alternative for each sampled departure. Route priority changes the alternatives requested from TomTom.")
cols = st.columns(3)
cols[0].metric("Recommended departure", display_time(best.time))
cols[1].metric("Estimated driving time", f"{best.fastest.duration_seconds / 60:.1f} min")
cols[2].metric("Estimated arrival", display_time(best.arrival))

def reset_route():
    st.session_state.pop("route_idx", None)


selection = st.selectbox("Choose a departure", range(len(options)),
                         format_func=lambda i: f"{display_time(options[i].time)} · {options[i].fastest.duration_seconds / 60:.1f} min",
                         key="departure_idx", on_change=reset_route)
option = options[selection]
fastest_index = option.routes.index(option.fastest)
route_idx = st.selectbox("Choose a route", range(len(option.routes)), index=fastest_index,
                         format_func=lambda i: f"Route {i + 1} · {option.routes[i].duration_seconds / 60:.1f} min",
                         key="route_idx")
route = option.routes[route_idx]
cols = st.columns(3)
cols[0].metric("Distance", f"{route.distance_meters / 1000:.1f} km")
cols[1].metric("Traffic delay", f"{route.delay_seconds / 60:.1f} min")
cols[2].metric("Selected arrival", display_time(option.time + timedelta(seconds=route.duration_seconds)))
if mode == "Live traffic":
    st_folium(route_map(start, end, option.routes, route_idx), use_container_width=True, height=420,
              returned_objects=[])
else:
    st.caption("No map is shown for synthetic routes.")

if len(options) > 1:
    st.subheader("Departure comparison")
    df = pd.DataFrame([{"Departure": display_time(o.time),
                        "Drive time (min)": round(o.fastest.duration_seconds / 60, 2),
                        "Traffic delay (min)": round(o.fastest.delay_seconds / 60, 2),
                        "Estimated arrival": display_time(o.arrival)} for o in options])
    st.dataframe(df, hide_index=True, use_container_width=True)
    st.line_chart(df.set_index("Departure")[["Drive time (min)", "Traffic delay (min)"]])

st.subheader("Session history")
st.caption("Saved sample values are synthetic." if mode == "Sample demo" else
           "Saved estimates stay in this browser session; they are not measured journey times.")
if "saved_estimates" not in st.session_state:
    st.session_state.saved_estimates = []
if st.button("Save selected estimate"):
    record = {"From": origin, "To": destination, "Departure": display_time(option.time),
              "Route": route_idx + 1, "Drive time (min)": round(route.duration_seconds / 60, 2)}
    if record not in st.session_state.saved_estimates:
        st.session_state.saved_estimates.append(record)
if st.session_state.saved_estimates:
    st.dataframe(pd.DataFrame(st.session_state.saved_estimates), hide_index=True, use_container_width=True)
    if st.button("Clear session history"):
        st.session_state.saved_estimates = []
        st.rerun()
