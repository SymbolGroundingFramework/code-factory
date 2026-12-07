# Enhance Existing Calculator

The existing `calc` module already provides `add(a, b)` and `sub(a, b)`.

Add:

- `mul(a, b)` returning the product;
- `div(a, b)` returning the quotient, raising `ValueError` when `b == 0`.

Preserve the existing `add` and `sub` public functions and their behavior.
Do not rename or remove them. Keep the module importable as `calc`.
