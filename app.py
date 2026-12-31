"""EV motorway energy analysis (Streamlit + Plotly)."""
import base64
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="EV Motorway Energy Analyzer", layout="wide")

BLUE, GREEN, RED, AMBER = "#27a9ff", "#2ee6a0", "#ff5c6c", "#ffc857"
MODES = {"Eco": 60, "Normal": 80, "Sport": 100}                 # km/h
CARS = pd.read_csv(Path(__file__).with_name("vehicles.csv")).set_index("model")
DEFAULTS = dict(car=CARS.index[0], mode="Normal", dist=250.0, preset="2 people",
                load=150.0, tmax=3.5, soci=80, socmin=10, wind=0.0,
                limit=120.0, heater=False)
PRESETS = {"2 people": 150.0, "3 people": 225.0, "4 people": 300.0}

ASSETS = Path(__file__).with_name("assets")
PHOTOS = dict(zip(CARS.index, ["mg4.png", "byd.png"]))


def b64(name):
    return base64.b64encode((ASSETS / name).read_bytes()).decode()


def photo(car, height):
    st.markdown(f"<img class='car' alt='{car}' style='height:{height}' "
                f"src='data:image/png;base64,{b64(PHOTOS[car])}'>", unsafe_allow_html=True)


st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700&display=swap');
header[data-testid="stHeader"]{{display:none}}
.block-container{{padding:.6rem 1.5rem 0!important;max-width:100%}}
.stApp{{background:radial-gradient(ellipse at top,#10284a 0,#07101f 65%)}}
.stApp::before{{content:"";position:fixed;left:50%;top:58%;width:min(70vh,90vw);height:min(70vh,90vw);
 transform:translate(-50%,-50%);border-radius:50%;opacity:.08;pointer-events:none;
 background:#fff url(data:image/png;base64,{b64('logo.png')}) center/70% no-repeat}}
[data-testid="stAppViewContainer"]{{position:relative;z-index:1;background:transparent}}
.stApp h1,.stApp p,.stApp label{{font-family:'Sora',sans-serif}}
.top{{display:flex;gap:14px;align-items:center;border-bottom:2px solid #27a9ff;padding-bottom:6px}}
.top h1{{flex:1;margin:0;padding:0;font-size:clamp(1rem,1.8vw,1.55rem);line-height:1.3}}
.top img{{width:58px;border-radius:12px;background:#fff;padding:3px}}
.team{{border-left:2px solid #2ee6a0;padding-left:12px;font-weight:600;font-size:.85rem;line-height:1.7;white-space:nowrap}}
.car{{width:100%;object-fit:cover;border-radius:16px;border:1px solid #27a9ff88;box-shadow:0 8px 28px #27a9ff44;margin-bottom:8px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}}
.card{{background:#ffffff0f;border:1px solid #27a9ff59;border-radius:14px;padding:10px 14px}}
.card:hover{{border-color:#2ee6a0}}
.card small{{color:#9fb8d4}}.card b{{display:block;font-size:1.25rem}}
.badge{{display:inline-block;padding:8px 20px;border-radius:30px;font-weight:700;color:#06101c;margin-bottom:12px}}
</style>""", unsafe_allow_html=True)


def calc(car, speed, p, wind=None, load=None, soci=None):
    """One scenario. speed in km/h, wind in m/s (negative = headwind)."""
    c = CARS.loc[car]
    wind = p["wind"] if wind is None else wind
    load = p["load"] if load is None else load
    soci = p["soci"] if soci is None else soci
    v = speed / 3.6
    fr = 0.012 * (c.kerb_kg + load) * 9.81
    fa = 0.5 * 1.2 * c.cd * c.area_m2 * (v - wind) * abs(v - wind)
    power = (fr + fa) * v / 0.95 + (1000 if p["heater"] else 210)
    hours = p["dist"] / speed
    trip = power * hours / 1000
    e100 = trip / p["dist"] * 100
    final = soci - trip / c.battery_kwh * 100
    checks = {"arrival SOC": final >= p["socmin"],
              "journey time": hours <= p["tmax"],
              "speed limit": speed <= p["limit"]}
    return dict(fr=fr, fa=fa, kw=power / 1000, e100=e100, trip=trip,
                time=hours, final=final,
                range=c.battery_kwh * soci / 100 / e100 * 100,
                usable=c.battery_kwh * max(0, soci - p["socmin"]) / 100 / e100 * 100,
                checks=checks, ok=all(checks.values()))


def show(fig, title, y, key, h=330):
    fig.update_layout(title=title, yaxis_title=y, template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.25), height=h, margin=dict(l=10, r=10, t=45, b=10))
    st.plotly_chart(fig, key=key)


def bars(x, series, title, y, key):
    fig = go.Figure([go.Bar(name=n, x=x, y=vals, marker_color=col)
                     for (n, vals), col in zip(series.items(), [BLUE, GREEN, AMBER])])
    fig.update_layout(barmode="group")
    show(fig, title, y, key)


def cards(items):
    html = "".join(f"<div class='card'><small>{k}</small><b>{v}</b></div>" for k, v in items)
    st.markdown(f"<div class='grid'>{html}</div>", unsafe_allow_html=True)


def reset():
    for k, val in DEFAULTS.items():
        st.session_state[k] = val
    st.session_state.run = dict(DEFAULTS)


def apply_preset():
    st.session_state.load = PRESETS[st.session_state.preset]


for k, val in DEFAULTS.items():
    st.session_state.setdefault(k, val)
st.session_state.setdefault("run", dict(DEFAULTS))

st.markdown(f"<div class='top'><img alt='logo' src='data:image/png;base64,{b64('logo.png')}'>"
            "<h1>Interactive Python-Based Analysis and Optimization of Electric Vehicle "
            "Energy Consumption for Motorway Driving</h1><div class='team'>"
            "2025 AU 44 Abdulrehman Shakeel<br>2025 AU 31 Abdulrehman</div></div>",
            unsafe_allow_html=True)
t_home, t_in, t_res, t_chart, t_rec = st.tabs(
    ["Home", "Inputs", "Results", "Charts", "Recommendation"])


def specs(name):
    c = CARS.loc[name]
    cards([("Usable battery", f"{c.battery_kwh} kWh"), ("Kerb mass", f"{c.kerb_kg:.0f} kg"),
           ("Drag coefficient", f"{c.cd}"), ("Frontal area", f"{c.area_m2} m²")])


with t_home:
    for col, n in zip(st.columns(2, gap="large"), CARS.index):
        with col:
            photo(n, "min(48vh,400px)")
            st.markdown(f"**{n}**")
            specs(n)

with t_in:
    a, b, d = st.columns(3, gap="large")
    with a:
        st.selectbox("Vehicle", CARS.index, key="car")
        st.radio("Driving mode", list(MODES), key="mode", horizontal=True,
                 format_func=lambda m: f"{m} ({MODES[m]} km/h)")
        st.number_input("Journey distance (km)", 1.0, 2000.0, key="dist")
        st.radio("Load preset", list(PRESETS), key="preset", horizontal=True,
                 on_change=apply_preset)
        st.number_input("Passenger + luggage mass (kg)", 0.0, 600.0, key="load")
    with b:
        st.number_input("Maximum journey time (hours)", 0.5, 24.0, key="tmax")
        st.slider("Initial battery SOC (%)", 5, 100, key="soci")
        st.slider("Minimum arrival SOC (%)", 0, 50, key="socmin")
        st.slider("Wind (m/s, negative = headwind)", -10.0, 10.0, step=0.5, key="wind")
        st.number_input("Speed limit (km/h)", 30.0, 160.0, key="limit")
        st.toggle("Heater on", key="heater")
    with d:
        photo(st.session_state.car, "min(24vh,200px)")
        specs(st.session_state.car)
        st.caption("MG4 drag coefficient is assumed. Frontal areas are estimated "
                   "as 0.85 × width × height.")
        x, y = st.columns(2)
        if x.button("Calculate", type="primary"):
            st.session_state.run = {k: st.session_state[k] for k in DEFAULTS}
            st.toast("Calculated. Open the Results tab.")
        y.button("Reset", on_click=reset)

p = st.session_state.run
car, speed = p["car"], MODES[p["mode"]]
r = calc(car, speed, p)
by_mode = {m: calc(car, s, p) for m, s in MODES.items()}
names = list(MODES)

with t_res:
    left, right = st.columns([3, 2], gap="large")
    with left:
        failed = ", ".join(k for k, ok in r["checks"].items() if not ok)
        st.markdown(f"**{car}, {p['mode']} mode**")
        st.markdown(f"<div class='badge' style='background:{GREEN if r['ok'] else RED}'>"
                    f"{'Feasible' if r['ok'] else 'Not Feasible: ' + failed}</div>",
                    unsafe_allow_html=True)
        cards([("Rolling resistance", f"{r['fr']:.1f} N"), ("Aerodynamic resistance", f"{r['fa']:.1f} N"),
               ("Battery power", f"{r['kw']:.2f} kW"), ("kWh per 100 km", f"{r['e100']:.2f}"),
               ("Trip energy", f"{r['trip']:.2f} kWh"), ("Estimated range", f"{r['range']:.0f} km"),
               ("Usable range", f"{r['usable']:.0f} km"), ("Journey time", f"{r['time']:.2f} h"),
               ("Remaining SOC", f"{r['final']:.1f} %" if r["final"] >= 0 else "Insufficient")])
    with right:
        photo(car, "min(28vh,230px)")
        gauge = go.Figure(go.Indicator(
            mode="gauge+number", value=max(0, r["final"]), number={"suffix": " %"},
            gauge={"axis": {"range": [0, 100]},
                   "bar": {"color": GREEN if r["final"] >= p["socmin"] else RED},
                   "threshold": {"value": p["socmin"], "line": {"color": AMBER, "width": 4}}}))
        show(gauge, "Battery on arrival", "", "gauge", 250)

with t_chart:
    s1, s2, s3, s4, s5 = st.tabs(["Speed", "Battery", "Modes", "Vehicles", "Conditions"])
    speeds = list(range(40, 141, 5))
    with s1:
        for col, (field, title, unit) in zip(st.columns(2), [
                ("e100", "Energy use vs speed", "kWh/100 km"),
                ("range", "Driving range vs speed", "km")]):
            with col:
                fig = go.Figure([go.Scatter(x=speeds, y=[calc(n, s, p)[field] for s in speeds],
                                            name=n, line=dict(color=c, width=3))
                                 for n, c in zip(CARS.index, [BLUE, GREEN])])
                fig.update_xaxes(title="Speed (km/h)")
                show(fig, title, unit, field)
    with s2:
        u, v = st.columns(2)
        with u:
            dist = [p["dist"] * i / 50 for i in range(51)]
            fig = go.Figure([go.Scatter(
                x=dist, name=m, line=dict(color=c, width=3),
                y=[max(0, p["soci"] - by_mode[m]["e100"] * k / CARS.loc[car].battery_kwh) for k in dist])
                for m, c in zip(MODES, [GREEN, BLUE, AMBER])])
            fig.add_hline(y=p["socmin"], line_dash="dash", line_color=RED,
                          annotation_text="Minimum SOC")
            fig.update_xaxes(title="Distance (km)")
            show(fig, "Battery SOC vs distance", "SOC (%)", "soc")
        with v:
            other = 50 if p["soci"] != 50 else 80
            bars(names, {f"Start {s}%": [max(0, calc(car, MODES[m], p, soci=s)["final"]) for m in names]
                         for s in (p["soci"], other)}, "Two starting battery levels",
                 "Arrival SOC (%)", "soc_levels")
    with s3:
        for col, (field, title, unit) in zip(st.columns(3), [
                ("trip", "Trip energy", "kWh"), ("time", "Journey time", "hours"),
                ("final", "Arrival SOC", "%")]):
            with col:
                bars(names, {car: [max(0, by_mode[m][field]) for m in names]}, title, unit, "m" + field)
    with s4:
        for col, (field, title, unit) in zip(st.columns(2), [
                ("e100", "Vehicle efficiency", "kWh/100 km"), ("range", "Vehicle range", "km")]):
            with col:
                bars(names, {n: [calc(n, MODES[m], p)[field] for m in names] for n in CARS.index},
                     title, unit, "v" + field)
    with s5:
        u, v = st.columns(2)
        head = p["wind"] if p["wind"] < 0 else -3.0
        with u:
            bars(names, {label: [calc(car, MODES[m], p, wind=w)["trip"] for m in names]
                         for label, w in [("No wind", 0.0), (f"Headwind {abs(head)} m/s", head)]},
                 "Effect of headwind", "kWh", "wind_chart")
        with v:
            bars(names, {n: [calc(car, MODES[m], p, load=kg)["trip"] for m in names]
                         for n, kg in PRESETS.items()}, "Effect of passenger load", "kWh", "loads")

with t_rec:
    left, right = st.columns([2, 3], gap="large")
    table = pd.DataFrame([{
        "Vehicle": n, "Mode": m, "kWh/100 km": round(x["e100"], 2),
        "Trip kWh": round(x["trip"], 2), "Time (h)": round(x["time"], 2),
        "Arrival SOC (%)": round(x["final"], 1) if x["final"] >= 0 else None,
        "Feasible": "Yes" if x["ok"] else "No"}
        for n in CARS.index for m, s in MODES.items() for x in [calc(n, s, p)]])
    with left:
        photo(car, "min(30vh,250px)")
        good = {m: x for m, x in by_mode.items() if x["ok"]}
        if good:
            best = min(good, key=lambda m: good[m]["trip"])
            x = good[best]
            st.success(f"Drive the {car} in {best} mode ({MODES[best]} km/h). It uses "
                       f"{x['trip']:.1f} kWh, takes {x['time']:.2f} h (limit {p['tmax']} h) and "
                       f"arrives with {x['final']:.1f}% (minimum {p['socmin']}%). This is the "
                       "lowest energy of all modes that meet every constraint.")
        else:
            fixes = []
            if all(not x["checks"]["journey time"] for x in by_mode.values()):
                fixes.append("allow more journey time")
            if any(not x["checks"]["arrival SOC"] for x in by_mode.values()):
                fixes.append("charge more before leaving or add a charging stop")
            if any(not x["checks"]["speed limit"] for x in by_mode.values()):
                fixes.append("check the speed limit entered")
            st.error("No mode meets all constraints. Try to " + "; ".join(fixes) + ".")
    with right:
        st.markdown("**All vehicle and mode options**")
        st.dataframe(table, hide_index=True)
