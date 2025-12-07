from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import requests
from urllib.parse import urlencode

import json
from pathlib import Path
from datetime import datetime

import plotly.graph_objects as go  # or plotly.express as px

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE = "https://web.dessmonitor.com/public/"

COMMON = {
    "sign": "d2a9e8638b98af6e23efdec6b321163b49237cc7",
    "salt": "1764877708956",
    "token": "CN1d554f6e-5f5b-40b8-b22d-b4736db25079",
    "source": "1",
    "devcode": "2376",
    "pn": "E50000252370091312",
    "devaddr": "1",
    "sn": "E50000252370091312094801",
    "i18n": "en_US",
}

BASE_DIR = Path("data")  # adjust as needed


def find_val(items: list[dict], item_id: str):
    for item in items:
        if item.get("id") == item_id:
            return item.get("val")
    return None


def create_html_graphs(payload: dict, html_path: Path, now: datetime) -> None:
    try:
        dat = payload.get("dat") or {}
        pars = dat.get("pars") or {}

        bt = pars.get("bt_", [])
        pv = pars.get("pv_", [])
        gd = pars.get("gd_", [])
        bc = pars.get("bc_", [])
        sy = pars.get("sy_", [])

        # Reuse helper for clarity
        def fv(items: list[dict], item_id: str):
            return find_val(items, item_id)

        # Extract a few key values for a quick snapshot
        battery_voltage = fv(bt, "bt_eybond_read_28")
        battery_current = fv(bt, "bt_eybond_read_29")
        pv_power = fv(pv, "pv_output_power")
        grid_power = fv(gd, "gd_grid_active_power")
        load_power = fv(bc, "bc_load_active_power")

        labels = ["Battery V", "Battery A", "PV W", "Grid W", "Load W"]
        values = [
            battery_voltage,
            battery_current,
            pv_power,
            grid_power,
            load_power,
        ]

        labels_clean = [l for l, v in zip(labels, values) if v is not None]
        values_clean = [v for v in values if v is not None]

        if not values_clean:
            fig = go.Figure()
            fig.update_layout(
                title=f"No numeric values to plot at {now.isoformat()}",
                template="plotly_white",
            )
        else:
            fig = go.Figure(
                data=[go.Bar(x=labels_clean, y=values_clean, name="Current snapshot")]
            )
            fig.update_layout(
                title=f"DESS snapshot at {now.isoformat()}",
                xaxis_title="Metric",
                yaxis_title="Value",
                template="plotly_white",
            )

        # Ensure parent directory exists (defensive)
        html_path.parent.mkdir(parents=True, exist_ok=True)
        fig.write_html(str(html_path), include_plotlyjs="cdn", full_html=True)
    except Exception as e:
        # Optional: basic error logging to inspect later
        err_path = html_path.with_suffix(".log")
        err_path.write_text(f"Error creating HTML: {e}")


def save_last_data(payload: dict) -> None:
    now = datetime.now()
    year_dir = BASE_DIR / f"{now.year}"
    month_dir = year_dir / f"{now.month:02d}"
    day_dir = month_dir / f"{now.day:02d}"
    day_dir.mkdir(parents=True, exist_ok=True)

    ts = now.strftime("%Y%m%d_%H%M%S")
    json_path = day_dir / f"last_data_{ts}.json"
    txt_path = day_dir / f"last_data_{ts}.txt"
    html_path = day_dir / f"last_data_{ts}.html"

    # Raw JSON
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # Human-readable text
    lines = [
        f"Timestamp: {now.isoformat()}",
        f"Path: {year_dir.name}/{month_dir.name}/{day_dir.name}",
        "",
        "Top-level keys:",
    ]
    lines.extend(f"- {k}: {type(v).__name__}" for k, v in payload.items())
    lines.extend(
        [
            "",
            "Full JSON (pretty):",
            json.dumps(payload, ensure_ascii=False, indent=2),
        ]
    )

    with txt_path.open("w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # HTML graph(s)
    create_html_graphs(payload, html_path, now)


def call_dess(action: str):
    params = {**COMMON, "action": action}
    url = BASE + "?" + urlencode(params)
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    save_last_data(data)
    return data


@app.get("/last-data")
async def last_data():
    return call_dess("querySPDeviceLastData")


@app.get("/battery")
async def battery():
    data = call_dess("querySPDeviceLastData")
    pars = data["dat"]["pars"]
    bt = pars["bt_"]
    return {
        "voltage_v": find_val(bt, "bt_eybond_read_28"),
        "current_a": find_val(bt, "bt_eybond_read_29"),
    }


@app.get("/pv")
async def pv():
    data = call_dess("querySPDeviceLastData")
    pars = data["dat"]["pars"]
    pv = pars["pv_"]
    return {
        "voltage_v": find_val(pv, "pv_eybond_read_32"),
        "current_a": find_val(pv, "pv_eybond_read_33"),
        "power_w": find_val(pv, "pv_output_power"),
    }


@app.get("/grid")
async def grid():
    data = call_dess("querySPDeviceLastData")
    pars = data["dat"]["pars"]
    gd = pars["gd_"]
    return {
        "voltage_v": find_val(gd, "gd_eybond_read_15"),
        "frequency_hz": find_val(gd, "gd_eybond_read_16"),
        "power_w": find_val(gd, "gd_grid_active_power"),
    }


@app.get("/load")
async def load():
    data = call_dess("querySPDeviceLastData")
    pars = data["dat"]["pars"]
    bc = pars["bc_"]
    return {
        "output_voltage_v": find_val(bc, "bc_eybond_read_23"),
        "output_current_a": find_val(bc, "bc_eybond_read_24"),
        "output_freq_hz": find_val(bc, "bc_eybond_read_25"),
        "active_power_w": find_val(bc, "bc_load_active_power"),
        "apparent_power_va": find_val(bc, "bc_eybond_read_27"),
        "load_percent": find_val(bc, "bc_eybond_read_37"),
    }


@app.get("/system")
async def system():
    data = call_dess("querySPDeviceLastData")
    pars = data["dat"]["pars"]
    sy = pars["sy_"]
    return {
        "mode": find_val(sy, "sy_eybond_read_14"),
        "dc_temp_c": find_val(sy, "sy_eybond_read_38"),
        "inv_temp_c": find_val(sy, "sy_eybond_read_39"),
        "output_priority": find_val(sy, "sy_eybond_read_49"),
        "charger_priority": find_val(sy, "sy_eybond_read_75"),
    }
