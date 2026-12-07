import os
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])
sys.path.insert(0, str(WORKSPACE))

import calc


def test_baseline_behavior_preserved():
    assert calc.add(2, 3) == 5
    assert calc.sub(5, 2) == 3


def test_new_behavior():
    assert calc.mul(3, 4) == 12
    assert calc.div(8, 2) == 4
    try:
        calc.div(1, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("div by zero must raise ValueError")
