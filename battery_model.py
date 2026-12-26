def health(nominal, measured):
    if nominal <= 0 or measured < 0:
        raise ValueError('Invalid capacity')
    return round(100 * measured / nominal, 2)

def energy(samples, seconds):
    if seconds <= 0:
        raise ValueError('Positive sampling interval')
    return round(sum((v * a for v, a in samples)) * seconds / 3600000, 4)
if __name__ == '__main__':
    print({'soh_percent': health(75, 68), 'energy_kwh': energy([(400, 50)] * 60, 60)})
