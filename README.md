# EV Battery Health Estimator

[![Tests](https://github.com/Ykpern/ev-battery-health/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/ev-battery-health/actions/workflows/tests.yml)

Capacity history and trip energy describe different aspects of battery behaviour. This project keeps those calculations separate, then fits a simple degradation trend to the measured capacity samples.

## How it works

The battery model calculates state of health as measured capacity divided by nominal capacity and integrates voltage-current samples over time for kWh. The forecast module fits a least-squares line over cycle index and SOH, reports fit error and extrapolates a sample 100 cycles beyond the latest observation.

### Capacity trend and energy calculation

The primary report integrates trip energy; the separate regression fits SOH observations and handles insufficient or non-distinct cycle data.

```mermaid
flowchart TD
    A["Nominal capacity and sample telemetry"] --> B["Calculate SOH from measured capacity"]
    A --> C["Integrate voltage times current over seconds"]
    C --> D["Trip kWh and kWh per 100 km"]
    B --> E{"At least two capacity observations?"}
    E -->|No| F["Forecast unavailable"]
    E -->|Yes| G{"Distinct cycle indices?"}
    G -->|No| X["Reject invalid regression input"]
    G -->|Yes| H["Fit least-squares slope and intercept"]
    H --> I["Calculate residual RMSE"]
    H --> J["Forecast at last cycle plus 100"]
    H --> K{"Negative slope?"}
    K -->|Yes| L["Estimate cycle at 80 percent SOH"]
    K -->|No| M["No 80 percent crossing estimate"]
    I --> N["Degradation forecast"]
    J --> N
    L --> N
    M --> N
    F --> N
    D --> O["Combined battery report"]
    N --> O
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/ev-battery-health.git
cd ev-battery-health
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`nominal_kwh` and `capacity_history` describe capacity measurements; `telemetry` has volts and amps with `interval_seconds`; `distance_km` normalizes trip energy.

| Field | Shape in the fixture |
| --- | --- |
| `nominal_kwh` | integer |
| `capacity_history` | array (2 items; object) |
| `distance_km` | integer |
| `interval_seconds` | integer |
| `telemetry` | array (2 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "nominal_kwh": 80,
  "capacity_history": [
    {
      "cycle": 0,
      "measured_kwh": 80
    },
    {
      "cycle": 100,
      "measured_kwh": 76
    }
  ],
  "distance_km": 10,
  "interval_seconds": 60,
  "telemetry": [
    {
      "voltage": 400,
      "current": 50
    },
    {
      "voltage": 400,
      "current": 50
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `trip_kwh` | Energy integrated from sample measurements | `0.6667` |
| `engineering_analysis.estimated_soh` | Modelled future SOH percentage | `90.0` |
| `engineering_analysis.rmse` | Residual error of the fitted history | `0.0` |

The `engineering_analysis` section comes from `degradation_forecast.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Change one historical capacity point or the sampling interval and observe which outputs are affected.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`battery_model.py`](battery_model.py) | Calculate SOH and trip energy. |
| [`battery_report.py`](battery_report.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`degradation_forecast.py`](degradation_forecast.py) | Fit cycle degradation trend. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `degradation_forecast.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_degradation_forecast.py`](test_degradation_forecast.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['estimated_soh'], 90)
self.assertEqual(report['estimated_80_percent_cycle'], 400)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_battery_model.py
python test_battery_report.py
python test_server.py
python test_degradation_forecast.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

The linear extrapolation is not a validated battery-health prediction. Temperature, chemistry, load profiles, uncertainty and calibration are outside this model.
