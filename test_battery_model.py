from battery_model import health, energy
assert health(80, 72) == 90
assert energy([(400, 25)] * 60, 60) == 10
print('Battery tests passed')
