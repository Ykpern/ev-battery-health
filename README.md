# EV Battery Health Estimator

Capacity history and trip energy describe different aspects of battery behaviour. This project keeps those calculations separate, then fits a simple degradation trend to the measured capacity samples.

[![Tests](https://github.com/Ykpern/ev-battery-health/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/ev-battery-health/actions/workflows/tests.yml)

## Energy accounting and a two-point trend

The sample starts at 80 kWh nominal capacity and measures 76 kWh after 100 cycles. Two one-minute telemetry readings integrate to about 0.6667 kWh. The two-point trend extrapolates 90% SOH after another 100 cycles.

| Measurement | Result | Report field |
| --- | --- | --- |
| Energy integrated from sample measurements | `0.6667` | `trip_kwh` |
| Modelled future SOH percentage | `90.0` | `engineering_analysis.estimated_soh` |
| Residual error of the fitted history | `0.0` | `engineering_analysis.rmse` |

`nominal_kwh` and `capacity_history` describe capacity measurements; `telemetry` has volts and amps with `interval_seconds`; `distance_km` normalizes trip energy.

Fixture: [`examples/scenario.json`](examples/scenario.json). Fields — `nominal_kwh`: integer; `capacity_history`: array (2 items; object); `distance_km`: integer; `interval_seconds`: integer; `telemetry`: array (2 items; object).

## Do not confuse fit error with prediction quality

The battery model calculates state of health as measured capacity divided by nominal capacity and integrates voltage-current samples over time for kWh. The forecast module fits a least-squares line over cycle index and SOH, reports fit error and extrapolates a sample 100 cycles beyond the latest observation.

A line fits two points exactly, so zero RMSE here is unsurprising. Capacity ratio and integrated trip energy are arithmetic quantities; extrapolated SOH is a deliberately simple model, not a battery warranty forecast.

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

## Irregular samples and regenerative energy

The original equal-interval calculation remains useful for fixed-rate telemetry. [`telemetry_energy.py`](telemetry_energy.py) accepts strictly increasing timestamps, voltage, signed current and a nondecreasing odometer. Power is `voltage * current`. It linearly interpolates power between adjacent readings and integrates the trapezoid; when power crosses zero, the interval is split into two triangles so positive draw and negative regenerative energy are both retained instead of cancelling before measurement.

```sh
python report_cli.py --input examples/irregular-telemetry.json
```

The [synthetic irregular telemetry](examples/irregular-telemetry.json) includes one 140-second gap above the configured 60-second maximum. The engine marks it missing rather than inventing energy consumption. It integrates 90 seconds across 1.5 km of valid intervals:

| Quantity | Result |
| --- | ---: |
| Draw | 0.25 kWh |
| Regenerated | 0.04166667 kWh |
| Net | 0.20833333 kWh |
| Coverage | 39.13% of observed duration |
| Net energy per 100 km (covered distance only) | 13.888889 kWh |

The report includes each interval, gap count, sampled peak draw/regen power and coverage. `net_kwh_per_100km` is `null` when covered distance is zero. Timestamp and odometer checks, bidirectional zero crossings and gap behavior are tested. These are numerical demonstration inputs and an assumed linear power interpolation, not calibrated battery or vehicle safety measurements.

## Interpretation limits

The linear extrapolation is not a validated battery-health prediction. Temperature, chemistry, load profiles, uncertainty and calibration are outside this model.

## Repeat the experiment

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/ev-battery-health.git
cd ev-battery-health
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Implementation entry points

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`battery_model.py`](battery_model.py) | Calculate SOH and trip energy | `health`, `energy` |
| [`battery_report.py`](battery_report.py) | Energy and capacity forecast (scenario orchestration) | `base_run`, `run` |
| [`degradation_forecast.py`](degradation_forecast.py) | Fit cycle degradation trend | `fit`, `analyze` |

## Follow-up experiment

Change one historical capacity point or the sampling interval and observe which outputs are affected.

<details>
<summary>Run multiple inputs — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>

## Reproduce the checks

[`test_degradation_forecast.py`](test_degradation_forecast.py) checks the sample invariants, including:

```python
self.assertEqual(report['estimated_soh'], 90)
self.assertEqual(report['estimated_80_percent_cycle'], 400)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_battery_model.py
python test_battery_report.py
python test_server.py
python test_degradation_forecast.py
python test_client.py
python test_batch_runner.py
python test_timed_energy.py
```
