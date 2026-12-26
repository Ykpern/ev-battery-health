"""Timestamped power integration with regenerative energy and missing-data accounting."""
from math import isfinite, fsum


def number(value, field):
    if type(value) not in (int,float) or not isfinite(value): raise ValueError(f'Invalid {field}')
    return float(value)


def split_energy(p0,p1,seconds):
    """Integrate a piecewise-linear power segment; positive is draw, negative is regen."""
    if p0>=0 and p1>=0: return (p0+p1)*seconds/2,0.0
    if p0<=0 and p1<=0: return 0.0,-(p0+p1)*seconds/2
    # Fraction of the interval before the zero crossing. Split the two triangles.
    split=seconds*abs(p0)/(abs(p0)+abs(p1))
    first=abs(p0)*split/2; second=abs(p1)*(seconds-split)/2
    return (first,second) if p0>0 else (second,first)


def analyze(samples,max_gap_seconds=120):
    maximum=number(max_gap_seconds,'maximum gap')
    if maximum<=0 or len(samples)<2:raise ValueError('Two samples and a positive gap required')
    rows=[]
    for sample in samples:
        timestamp=number(sample['time'],'time'); voltage=number(sample['voltage'],'voltage')
        current=number(sample['current'],'current'); distance=number(sample['odometer_km'],'odometer')
        power=voltage*current
        if voltage<0 or distance<0 or not isfinite(power):raise ValueError('Invalid sample power or distance')
        rows.append((timestamp,power,distance))
    draw=[]; regen=[]; covered=[]; gaps=[]; distance_covered=[]; intervals=[]
    for before,after in zip(rows,rows[1:]):
        t0,p0,d0=before;t1,p1,d1=after
        elapsed=t1-t0; distance=d1-d0
        if elapsed<=0 or distance<0:raise ValueError('Timestamps must increase and odometer must not decrease')
        if not isfinite(elapsed) or not isfinite(distance):raise ValueError('Invalid interval')
        if elapsed>maximum:
            gaps.append(elapsed)
            intervals.append({'start':t0,'end':t1,'status':'gap','distance_km':distance})
            continue
        used,recovered=split_energy(p0,p1,elapsed)
        if not isfinite(used) or not isfinite(recovered):raise ValueError('Energy overflow')
        draw.append(used);regen.append(recovered);covered.append(elapsed);distance_covered.append(distance)
        intervals.append({'start':t0,'end':t1,'status':'integrated','draw_kwh':round(used/3600000,8),'regen_kwh':round(recovered/3600000,8),'distance_km':distance})
    used=fsum(draw)/3600000;recovered=fsum(regen)/3600000;net=used-recovered
    known_distance=fsum(distance_covered);known_time=fsum(covered);missing=fsum(gaps)
    return {'draw_kwh':round(used,8),'regenerated_kwh':round(recovered,8),'net_kwh':round(net,8),
            'covered_distance_km':round(known_distance,8),'covered_seconds':known_time,'gap_seconds':missing,
            'coverage_ratio':known_time/(known_time+missing),'gaps':len(gaps),
            'net_kwh_per_100km':round(net*100/known_distance,6) if known_distance else None,
            'peak_draw_kw':round(max(0,max(row[1] for row in rows))/1000,6),
            'peak_regen_kw':round(max(0,-min(row[1] for row in rows))/1000,6),'intervals':intervals}
