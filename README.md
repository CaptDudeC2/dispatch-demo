# Service Dispatch — Demo (Dark Shift)

The live Service Dispatch app, running on bundled fictional example data instead of
the live Dispatch workbook and Attendance Calendar. Built to show prospective
customers what the dispatch board looks like, without touching any real shop data.

## What changed vs the live app

- Data source: bundled CSVs in `demo_data/` (same table shapes as the live
  workbook tabs and Attendance Calendar month grid) instead of the Google Sheets
  export. No sheet IDs, no live links anywhere in the code.
- Title/caption and the How It Works tab say plainly this is a demo with
  invented data. Everything else — layout, tabs, board filters, per-tech
  sections, parts call list, call-outs logic — is the live app untouched.

## The example data

Fictional dealership: **Anytown USA Auto Group**. Board day: **Wednesday,
December 2, 2026**. Eight invented technicians (Marcus Bell, Tyler Reed,
Jordan Hayes, Sam Ortiz, Kyle Brennan, Devon Pierce, Aaron Cole, Miguel Ramos),
advisors David, Sarah and James, BDC Emily Torres.

- 16 appointments on the board across the six working techs, status mix of
  Scheduled / Open RO / Arrived / In Shop / Waiting / Complete.
- Marcus Bell (PTO) and Sam Ortiz (Day off) are out — same attendance notes as
  the Tech Pulse demo's card for this day — with empty boards.
- 2 carryovers, 2 parts-here jobs on tech tabs, and a 4-customer parts
  call list. All customer names, vehicles, and phone numbers are invented.

## Deploy (free — Streamlit Community Cloud)

1. Push this folder to a new public GitHub repo, e.g. `CaptDudeC2/dispatch-demo`.
2. In Streamlit Community Cloud: New app → pick that repo → main file
   `streamlit_app.py` → Deploy. No secrets needed.
3. Share the `*.streamlit.app` link. Public apps are unlimited and free;
   the app sleeps after 12 hours idle and wakes on first visit (~30–60s).

## Files

- `streamlit_app.py` — the app (forked from `dispatch-app`, demo edits only)
- `demo_data/appointments.csv`, `demo_data/parts_no_vehicle.csv` — board + call list
- `demo_data/tech_*.csv` — one file per technician (appointments / carryovers / parts)
- `demo_data/attendance_december_2026.csv`, `demo_data/closed_dates.csv` — call-outs
- `requirements.txt`, `.streamlit/config.toml` — same as the other demos
