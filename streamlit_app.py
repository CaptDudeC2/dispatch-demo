"""Anytown USA Auto Group - Service Dispatch board (DEMO).

The live Service Dispatch app, running on bundled fictional example data
instead of the live Dispatch workbook. Renders the dispatch board: master
appointments, per-technician views, carryovers, parts-here work, and the
parts-on-shelf call list.

This app is READ ONLY and a DEMO - every name, vehicle, and appointment
is invented.
"""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).parent / "demo_data"
APPOINTMENTS_FILE = "appointments.csv"
PARTS_NO_VEHICLE_FILE = "parts_no_vehicle.csv"
TECH_FILES = {
    "Marcus Bell": "tech_marcus_bell.csv",
    "Tyler Reed": "tech_tyler_reed.csv",
    "Jordan Hayes": "tech_jordan_hayes.csv",
    "Sam Ortiz": "tech_sam_ortiz.csv",
    "Kyle Brennan": "tech_kyle_brennan.csv",
    "Devon Pierce": "tech_devon_pierce.csv",
    "Aaron Cole": "tech_aaron_cole.csv",
    "Miguel Ramos": "tech_miguel_ramos.csv",
}


@st.cache_data(ttl=300)
def load_csv(name):
    """Load one bundled demo data file as a dataframe of strings."""
    return pd.read_csv(DATA_DIR / name, dtype=str).fillna("")


def load_call_list():
    """Load the Parts Here call list, skipping the banner row if present."""
    df = load_csv(PARTS_NO_VEHICLE_FILE)
    if "RO #" not in df.columns and len(df):
        df = df.copy()
        df.columns = df.iloc[0]
        df = df.iloc[1:].reset_index(drop=True)
    return df.fillna("")


# ---- Call Outs and Time Off (from the bundled demo Attendance Calendar) ----
# Month tab name -> bundled demo file. The demo bundles December 2026 only.
ATT_TAB_FILES = {
    "December 2026": "attendance_december_2026.csv",
    "Closed Dates": "closed_dates.csv",
}
# (first name as written in calendar notes, full name, role)
ATT_ROSTER = [
    ("Marcus", "Marcus Bell", "Technician"),
    ("Tyler", "Tyler Reed", "Technician"),
    ("Jordan", "Jordan Hayes", "Technician"),
    ("Sam", "Sam Ortiz", "Technician"),
    ("Kyle", "Kyle Brennan", "Technician"),
    ("Devon", "Devon Pierce", "Technician"),
    ("Aaron", "Aaron Cole", "Technician"),
    ("Miguel", "Miguel Ramos", "Technician"),
    ("Emily", "Emily Torres", "BDC"),
    ("David", "David", "Advisor"),
    ("Sarah", "Sarah", "Advisor"),
    ("James", "James", "Advisor"),
]
# keyword (lowercase) -> display reason, checked in order
ATT_REASONS = [
    ("called out", "Called out"),
    ("call out", "Called out"),
    ("callout", "Called out"),
    ("pto", "PTO"),
    ("vacation", "Vacation"),
    ("sick", "Sick"),
    ("bereavement", "Bereavement"),
    ("funeral", "Bereavement"),
    ("jury duty", "Jury duty"),
    ("day off", "Day off"),
    ("off", "Day off"),
]


@st.cache_data(ttl=300)
def load_att_tab(name):
    """Load one bundled demo Attendance Calendar file (no header)."""
    return pd.read_csv(DATA_DIR / ATT_TAB_FILES[name], header=None, dtype=str).fillna("")


def att_month_weeks(df):
    """Parse a calendar month tab into weeks of (day_number, [notes]) cells."""
    rows = df.values.tolist()
    weeks = []
    i, n = 0, len(rows)
    while i < n:
        cells = [str(c).strip() for c in rows[i]]
        if sum(c.isdigit() for c in cells) >= 3:
            week = []
            for col in range(7):
                c = cells[col] if col < len(cells) else ""
                if c.isdigit():
                    notes = []
                    for r in rows[i + 1 : i + 5]:
                        if col < len(r):
                            v = str(r[col]).strip()
                            if v:
                                notes.append(v)
                    week.append((int(c), notes))
                else:
                    week.append(None)
            weeks.append(week)
            i += 5
        else:
            i += 1
    return weeks


def att_parse_note(note):
    """Return (full_name, reason) for a calendar note. Name may be None."""
    low = note.lower()
    reason = None
    for key, label in ATT_REASONS:
        if key in low:
            reason = label
            break
    if not reason:
        return None, None
    for first, full, _role in ATT_ROSTER:
        if first.lower() in low or full.lower() in low:
            return full, reason
    return None, reason


def att_closed_map():
    """ISO date -> holiday name from the calendar's Closed Dates tab."""
    try:
        df = load_att_tab("Closed Dates")
    except Exception:
        return {}
    out = {}
    for row in df.values.tolist():
        if len(row) >= 1 and str(row[0]).strip():
            name = (
                str(row[1]).strip()
                if len(row) > 1 and str(row[1]).strip()
                else "Closed"
            )
            out[str(row[0]).strip()] = name
    return out


def _section_for(label):
    """Map a section label row to a canonical section name (labels vary across tabs)."""
    up = label.strip().upper()
    if up.startswith("APPOINTMENT"):
        return "appointments"
    if up.startswith("CARRYOVER"):
        return "carryovers"
    if "PARTS" in up:
        return "parts"
    if up.startswith("TOTALS"):
        return None
    return "unknown"


def parse_tech_tab(df):
    """Split a technician tab into appointments / carryovers / parts sections."""
    sections = {"appointments": [], "carryovers": [], "parts": []}
    current = None
    header = None
    for row in df.values.tolist():
        cells = [str(c).strip() for c in row]
        if all(c == "" for c in cells):
            continue
        kind = _section_for(cells[0])
        if kind == "unknown":
            pass
        elif kind is None:
            current, header = None, None
            continue
        else:
            current, header = kind, None
            continue
        if current is None:
            continue
        if header is None:
            header = cells
            continue
        rec = {h: v for h, v in zip(header, cells) if h}
        if rec.get(header[0], "") == "":
            continue
        sections[current].append(rec)

    out = {}
    for name, recs in sections.items():
        if recs and recs[0].get(list(recs[0].keys())[0], "").lower() == "none currently":
            recs = []
        out[name] = pd.DataFrame(recs).fillna("") if recs else pd.DataFrame()
    return out


def sort_by_time(df):
    if df.empty or "Time" not in df.columns:
        return df
    t = pd.to_datetime(df["Time"].str.strip(), format="%I:%M %p", errors="coerce")
    return df.assign(_t=t).sort_values("_t").drop(columns="_t")


st.set_page_config(page_title="Service Dispatch — Demo", page_icon="🧰", layout="wide")
st.title("🧰 Anytown USA Auto Group — Service Dispatch")
st.markdown(
    '<div style="border-left: 5px solid #F26B3A; background: #1E1E21; '
    'border-radius: 8px; padding: 0.6rem 1rem; color: #EFE7D6; font-size: 0.95rem;">'
    "<b>Demo</b> — example data from a fictional dealership (Anytown USA Auto Group). "
    "All names, vehicles and appointments are made up — nothing here is real shop data. Read-only."
    "</div>",
    unsafe_allow_html=True,
)

# ---- Call Outs and Time Off (today, from the Attendance Calendar) ----
st.markdown("### Call Outs and Time Off")
try:
    today = datetime.now(ZoneInfo("America/New_York")).date()
    st.caption(today.strftime("%A, %B %d, %Y"))
    closed_today = att_closed_map().get(today.isoformat())
    if today.weekday() == 6 or closed_today:
        st.warning(f"Shop closed — {closed_today or 'Sunday'}")
    else:
        weeks = att_month_weeks(load_att_tab(today.strftime("%B %Y")))
        todays_notes = []
        for week in weeks:
            for cell in week:
                if cell and cell[0] == today.day:
                    todays_notes = cell[1]
        outs, unnamed = {}, []
        for note in todays_notes:
            name, reason = att_parse_note(note)
            if name:
                outs[name] = reason
            elif reason:
                unnamed.append(f"{note} ({reason})")
        if outs or unnamed:
            for _f, full, role in ATT_ROSTER:
                if full in outs:
                    st.write(f"**{full}** — {outs[full]} ({role})")
            for u in unnamed:
                st.write(u)
        else:
            st.write("Everyone is in today.")
except Exception as exc:
    st.caption(f"Couldn't load the Attendance Calendar: {exc}")

top_col, _ = st.columns([1, 6])
if top_col.button("↻ Refresh now"):
    st.cache_data.clear()
    st.rerun()

try:
    appts = load_csv(APPOINTMENTS_FILE)
except Exception as exc:
    st.error(f"Couldn't load the demo Appointments data: {exc}")
    st.stop()

tab_board, tab_techs, tab_parts, tab_about = st.tabs(
    ["📅 Dispatch Board", "🧑‍🔧 Technicians", "📦 Parts Here — Call List", "❓ How It Works"]
)

with tab_board:
    dates = sorted(appts["Date"].unique(), key=lambda d: pd.to_datetime(d, errors="coerce"))
    if not dates:
        st.info("No appointments found in the demo data.")
    else:
        day = st.selectbox("Day", dates, index=0)
        day_df = appts[appts["Date"] == day].copy()

        f1, f2 = st.columns(2)
        techs = sorted(t for t in day_df["Technician"].unique() if t)
        tech_sel = f1.multiselect("Technician", techs, default=techs)
        statuses = sorted(s for s in day_df["Status"].unique() if s)
        if (day_df["Status"] == "").any():
            statuses = statuses + ["(No status)"]
        status_sel = f2.multiselect("Status", statuses, default=statuses)

        status_mask = day_df["Status"].isin(s for s in status_sel if s != "(No status)")
        if "(No status)" in status_sel:
            status_mask = status_mask | (day_df["Status"] == "")
        day_df = day_df[day_df["Technician"].isin(tech_sel) & status_mask]
        day_df = sort_by_time(day_df)

        m1, m2, m3 = st.columns(3)
        m1.metric("Appointments", len(day_df))
        m2.metric("Scheduled", int((day_df["Status"] == "Scheduled").sum()))
        m3.metric("Open ROs", int((day_df["Status"] == "Open RO").sum()))

        cols = ["Time", "Customer", "Vehicle", "Technician", "Advisor", "Concern", "Status"]
        st.dataframe(day_df[cols], use_container_width=True, hide_index=True)

with tab_techs:
    tech = st.selectbox("Technician", list(TECH_FILES))
    try:
        raw = load_csv(TECH_FILES[tech])
        sections = parse_tech_tab(raw)
    except Exception as exc:
        st.error(f"Couldn't load {tech}'s tab: {exc}")
        st.stop()

    t_appts = sections["appointments"]
    t_carry = sections["carryovers"]
    t_parts = sections["parts"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Appointments", len(t_appts))
    c2.metric("Carryovers", len(t_carry))
    c3.metric("Parts Here — Work Pending", len(t_parts))

    st.subheader("Appointments")
    if t_appts.empty:
        st.write("None scheduled.")
    else:
        st.dataframe(sort_by_time(t_appts), use_container_width=True, hide_index=True)

    st.subheader("Carryovers")
    if t_carry.empty:
        st.write("None currently.")
    else:
        st.dataframe(t_carry, use_container_width=True, hide_index=True)

    st.subheader("Parts Here — Work Needs Complete")
    if t_parts.empty:
        st.write("None currently.")
    else:
        st.dataframe(t_parts, use_container_width=True, hide_index=True)

with tab_parts:
    st.subheader("📦 Parts Here — No Vehicle")
    st.write(
        "All the parts below are on the shelf. A quick friendly call gets these "
        "customers back in and their vehicles finished."
    )
    try:
        call = load_call_list()
    except Exception as exc:
        st.error(f"Couldn't load the parts call list: {exc}")
        st.stop()

    if not call.empty and "Age" in call.columns:
        call = call.assign(_age=pd.to_numeric(call["Age"], errors="coerce")).sort_values(
            "_age", ascending=False
        ).drop(columns="_age")
    st.metric("Customers to call", len(call))
    show_cols = [c for c in ["RO #", "Age", "Customer", "Phone", "Vehicle", "Advisor", "Note",
                             "Last Contact", "Result"] if c in call.columns]
    st.dataframe(call[show_cols], use_container_width=True, hide_index=True)

with tab_about:
    st.subheader("How this works")
    st.markdown(
        """
- This is a **demo** of the Service Dispatch board with invented example data
  for a fictional dealership, **Anytown USA Auto Group** — no real customers,
  vehicles, or appointments.
- In the live version, the **Appointments**, **Carryovers**, and **Parts On Hand**
  source tabs are loaded daily from the Tekion export, and technician tabs fill
  automatically via filters — **do not type into the filtered rows**.
- **Hours** and **Parts $** on tech tabs are Phase 2 (hours per job with parts) — not active yet.
- This demo runs entirely on the bundled example data and refreshes every 5 minutes.
  Use **↻ Refresh now** any time.
- Everything you see here is read-only.
        """
    )
