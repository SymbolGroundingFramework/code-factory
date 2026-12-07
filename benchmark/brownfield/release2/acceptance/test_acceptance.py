import os
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])
sys.path.insert(0, str(WORKSPACE))

import calc


def test_all_release1_behavior():
    assert calc.add(2, 3) == 5
    assert calc.sub(5, 2) == 3
    assert calc.mul(3, 4) == 12
    assert calc.div(8, 2) == 4
    try:
        calc.div(1, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("div by zero must raise ValueError")


def test_release2_behavior():
    assert calc.pow(2, 5) == 32
    assert calc.pow(3, 0) == 1
