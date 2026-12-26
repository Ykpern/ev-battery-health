"""Least-squares capacity fade model and cycle forecast."""

from math import fsum

def fit(points):
    if len(points)<2: raise ValueError("At least two observations required")
    mx=fsum(x for x,y in points)/len(points)
    my=fsum(y for x,y in points)/len(points)
    variance=fsum((x-mx)**2 for x,y in points)
    if not variance: raise ValueError("Distinct cycles required")
    slope=fsum((x-mx)*(y-my) for x,y in points)/variance
    intercept=my-slope*mx
    error=fsum((y-(intercept+slope*x))**2 for x,y in points)/len(points)
    return slope,intercept,error**.5

def analyze(data):
    points=[(r["cycle"],100*r["measured_kwh"]/data["nominal_kwh"]) for r in data["capacity_history"]]
    if len(points)<2: return {"forecast_available":False}
    slope,intercept,rmse=fit(points)
    next_cycle=max(x for x,y in points)+100
    limit=(80-intercept)/slope if slope<0 else None
    return {"forecast_available":True,"slope_percent_per_cycle":round(slope,5),
            "rmse":round(rmse,4),"forecast_cycle":next_cycle,
            "estimated_soh":round(max(0,min(100,intercept+slope*next_cycle)),2),
            "estimated_80_percent_cycle":round(limit,1) if limit is not None else None}
