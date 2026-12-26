"""Summarize estimated capacity fade across battery observations, integrate trip energy and calculate energy-per-distance for a synthetic trip."""
from battery_model import health, energy

def base_run(data):
    nominal = data['nominal_kwh']
    history = [{'cycle': r['cycle'], 'soh': health(nominal, r['measured_kwh'])} for r in sorted(data['capacity_history'], key=lambda x: x['cycle'])]
    if not history or data['distance_km'] <= 0:
        raise ValueError('Capacity measurements and positive distance required')
    kwh = energy([(r['voltage'], r['current']) for r in data['telemetry']], data['interval_seconds'])
    return {'health': history, 'capacity_fade_percent': round(history[0]['soh'] - history[-1]['soh'], 2), 'trip_kwh': kwh, 'kwh_per_100_km': round(kwh * 100 / data['distance_km'], 2)}


from degradation_forecast import analyze as engineering_analysis
from telemetry_energy import analyze as timed_energy

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    report={**report, "engineering_analysis": engineering_analysis(data)}
    if 'timed_telemetry' in data:
        report['timed_energy']=timed_energy(data['timed_telemetry'],data.get('max_gap_seconds',120))
    return report
