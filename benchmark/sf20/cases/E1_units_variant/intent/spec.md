# Speed and Temperature Converter

Goal: convert values between speed and temperature units.

Invocation:

```
python -m units2 --value 10 --from kph --to mph
```

Supported units:

- speed: `mps` (metres/second), `kph` (kilometres/hour), `mph` (miles/hour)
- temperature: `c`, `f`, `k`

Requirements:

- Print one JSON object: `{"value": <number>, "unit": "<target>"}`; exit 0.
- Exact factors: 1 kph = 1000/3600 mps; 1 mph = 0.44704 mps;
  1 kph = 0.621371192237334 mph.
- Temperature: C→F = C*9/5+32; F→C = (F-32)*5/9; C→K = C+273.15;
  K→C = K-273.15; other pairs via C.
- Cross-dimension conversion exits nonzero with readable stderr and no stdout.
- Unknown unit or non-numeric value exits nonzero.
- Standard library only. No network.
