import os
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])
sys.path.insert(0, str(WORKSPACE))

import calc


def test_all_prior_behavior():
    assert calc.add(2, 3) == 5
    assert calc.sub(5, 2) == 3
    assert calc.mul(3, 4) == 12
    assert calc.div(8, 2) == 4
    assert calc.pow(2, 5) == 32
    for fn in (calc.div, calc.mod):
        try:
            fn(1, 0)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{fn.__name__} by zero must raise ValueError")


def test_release3_behavior():
    assert calc.mod(7, 3) == 1
    assert calc.mod(8, 4) == 0
