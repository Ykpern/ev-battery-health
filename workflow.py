"""Summarize estimated capacity fade across battery observations, integrate trip energy and calculate energy-per-distance for a synthetic trip."""
from app import health, energy

def run(data):
    nominal = data['nominal_kwh']
    history = [{'cycle': r['cycle'], 'soh': health(nominal, r['measured_kwh'])} for r in sorted(data['capacity_history'], key=lambda x: x['cycle'])]
    if not history or data['distance_km'] <= 0:
        raise ValueError('Capacity measurements and positive distance required')
    kwh = energy([(r['voltage'], r['current']) for r in data['telemetry']], data['interval_seconds'])
    return {'health': history, 'capacity_fade_percent': round(history[0]['soh'] - history[-1]['soh'], 2), 'trip_kwh': kwh, 'kwh_per_100_km': round(kwh * 100 / data['distance_km'], 2)}
