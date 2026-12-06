# Unit Conversion CLI

Goal: convert a numeric value between supported units.

Invocation:

```
python -m units --value 1 --from km --to m
```

Supported units:

- length: `m`, `km`, `cm`, `mi`, `ft`, `in`
- mass: `kg`, `g`, `lb`, `oz`
- temperature: `c`, `f`, `k`

Requirements:

- Print exactly one JSON object to stdout and exit 0:
  `{"value": <converted number>, "unit": "<target unit>"}`.
- Use these exact factors:
  - 1 km = 1000 m; 1 m = 100 cm; 1 mi = 1609.344 m;
    1 ft = 0.3048 m; 1 in = 0.0254 m.
  - 1 kg = 1000 g; 1 lb = 0.45359237 kg; 1 oz = 0.028349523125 kg.
- Temperature conversion must account for offsets:
  C→F = C*9/5+32; F→C = (F-32)*5/9; C→K = C+273.15;
  K→C = K-273.15; F→K and K→F via C.
- Only convert within the same dimension. Cross-dimension conversion
  (for example km to kg) MUST exit nonzero with a readable stderr message and
  no stdout JSON.
- An unknown unit or non-numeric `--value` MUST exit nonzero with a readable
  stderr message and no stdout JSON.
- Standard library only. No network.
