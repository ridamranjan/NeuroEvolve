import json

import pytest

from neuroevolve.__main__ import main
from neuroevolve.core.config import SimulationConfig
from neuroevolve.core.engine import Engine


def test_cli(capsys, tmp_path):
    path = tmp_path / "config.toml"
    path.write_text("[simulation]\n[traits]\nspeed = [30,30]")
    assert Engine(SimulationConfig.from_toml(path)).creatures[0].genome.speed == 30
    main(["--config", str(path), "--headless", "--population", "3", "--ticks", "15", "--seed", "0"])
    result = json.loads(capsys.readouterr().out)
    assert result["population"] == 3 and result["ticks"] == 15
    with pytest.raises(SystemExit, match="2"):
        main(["--headless", "--seed", "-1"])
