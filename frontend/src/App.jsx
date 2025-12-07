import {useEffect, useState} from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000";

function useEnergyData() {
    const [battery, setBattery] = useState(null);
    const [pv, setPv] = useState(null);
    const [grid, setGrid] = useState(null);
    const [load, setLoad] = useState(null);
    const [system, setSystem] = useState(null);
    const [timestamp, setTimestamp] = useState(null);
    const [loading, setLoading] = useState(false);

    async function fetchAll() {
        setLoading(true);
        try {
            const [lastDataRes, btRes, pvRes, gdRes, ldRes, syRes] = await Promise.all([
                fetch(`${API_BASE}/last-data`),
                fetch(`${API_BASE}/battery`),
                fetch(`${API_BASE}/pv`),
                fetch(`${API_BASE}/grid`),
                fetch(`${API_BASE}/load`),
                fetch(`${API_BASE}/system`),
            ]);

            const lastData = await lastDataRes.json();
            setTimestamp(lastData?.dat?.gts ?? null);

            setBattery(await btRes.json());
            setPv(await pvRes.json());
            setGrid(await gdRes.json());
            setLoad(await ldRes.json());
            setSystem(await syRes.json());
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        fetchAll();
    }, []);

    return {battery, pv, grid, load, system, timestamp, loading, fetchAll};
}

function SunIcon() {
    return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
            <circle cx="12" cy="12" r="4"/>
            <path
                d="M12 2v2M12 20v2M4 12H2M22 12h-2M5.6 5.6L4.2 4.2M19.8 19.8l-1.4-1.4M18.4 5.6l1.4-1.4M4.2 19.8l1.4-1.4"/>
        </svg>
    );
}

function BatteryIcon() {
    return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
            <rect x="3" y="7" width="16" height="10" rx="2"/>
            <path d="M19 10h1a1 1 0 0 1 1 1v2a1 1 0 0 1-1 1h-1"/>
            <path d="M10 10v4M8 12h4"/>
        </svg>
    );
}

function HouseIcon() {
    return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
            <path d="M4 11L12 4l8 7"/>
            <path d="M5 10v9h14v-9"/>
            <path d="M10 19v-4h4v4"/>
        </svg>
    );
}


function FlowCard({pv, battery, load, grid}) {
    const fmt = (v, unit) => (v != null ? `${v} ${unit}` : "–");

    const pvPower = pv?.power_w ? Number(pv.power_w) : 0;
    const loadPower = load?.active_power_w ? Number(load.active_power_w) : 0;
    const battCurrent = battery?.current_a ? Number(battery.current_a) : 0;
    const gridPower = grid?.power_w ? Number(grid.power_w) : 0;

    const battCharging = battCurrent > 0;
    const battDischarging = battCurrent < 0;

    return (
        <div className="flow">
            <div className="flow-row">
                {/* PV */}
                <div className="node pv">
                    <div className="node-header">
                        <div className="icon-circle">
                            <SunIcon/>
                        </div>
                        <div className="node-header-text">
                            <div className="node-title">PV</div>
                            <div className="node-subtitle">
                                {fmt(pv?.power_w, "W")}
                            </div>
                        </div>
                    </div>
                    <div className="node-value">
                        {fmt(pv?.voltage_v, "V")}
                    </div>
                    <div className="node-sub">{fmt(pv?.current_a, "A")}</div>
                </div>

                {/* Arrow PV -> Battery */}
                <div className="arrow">
                    <span className={pvPower > 0 ? "arrow-line active" : "arrow-line"}/>
                    <span className="arrow-head">→</span>
                </div>

                {/* Battery */}
                <div
                    className={
                        "node battery" +
                        (battCharging ? " charging" : "") +
                        (battDischarging ? " discharging" : "")
                    }
                >
                    <div className="node-header">
                        <div className="icon-circle">
                            <BatteryIcon/>
                        </div>
                        <div className="node-header-text">
                            <div className="node-title">Battery</div>
                            <div className="node-subtitle">
                                {battCharging
                                    ? "Charging"
                                    : battDischarging
                                        ? "Discharging"
                                        : "Idle"}
                            </div>
                        </div>
                    </div>
                    <div className="node-value">
                        {fmt(battery?.voltage_v, "V")}
                    </div>
                    <div className="node-sub">{fmt(battery?.current_a, "A")}</div>
                </div>

                {/* Arrow Battery -> House */}
                <div className="arrow">
                    <span className={loadPower > 0 ? "arrow-line active" : "arrow-line"}/>
                    <span className="arrow-head">→</span>
                </div>

                {/* House / Load */}
                <div className="node house">
                    <div className="node-header">
                        <div className="icon-circle">
                            <HouseIcon/>
                        </div>
                        <div className="node-header-text">
                            <div className="node-title">House</div>
                            <div className="node-subtitle">
                                {fmt(load?.active_power_w, "W")}
                            </div>
                        </div>
                    </div>
                    <div className="node-value">
                        {fmt(load?.output_voltage_v, "V")}
                    </div>
                    <div className="node-sub">
                        {fmt(load?.load_percent, "%")} load
                    </div>
                </div>
            </div>

        </div>
    );
}

function App() {
    const {battery, pv, grid, load, system, timestamp, loading, fetchAll} =
        useEnergyData();

    return (
        <div className="app">
            <div className="card">
                <h1>Solar Inverter Monitor</h1>
                <h2>
                    {timestamp
                        ? `Last update: ${timestamp}`
                        : loading
                            ? "Loading data..."
                            : "No data"}
                </h2>

                <FlowCard pv={pv} battery={battery} load={load} grid={grid}/>

                <div className="small">
                    {system
                        ? `Mode: ${system.mode} • Output: ${system.output_priority} • Charger: ${system.charger_priority}`
                        : "System info loading..."}
                </div>

                <button onClick={fetchAll} disabled={loading}>
                    {loading ? "Refreshing..." : "Refresh now"}
                </button>
            </div>
        </div>
    );
}

export default App;
