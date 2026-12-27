import json
from collections import Counter

import pytest

from neuroevolve.__main__ import main
from neuroevolve.core.config import SimulationConfig
from neuroevolve.research.evolution import evaluate, evolve, read_champion


def test_evolution_cli_and_lineage(tmp_path, capsys):
    config_path = tmp_path / "small.toml"
    config_path.write_text("""[simulation]
initial_population = 1
tick_rate = 10
[evolution]
population = 4
generations = 3
ticks = 10
efficiency_weight = 0
train_seeds = [5, 6]
test_seeds = [7]
""")
    path = tmp_path / "run.json"
    main(["--config", str(config_path), "--evolve", str(path)])
    capsys.readouterr()
    saved = json.loads(path.read_text())
    config = SimulationConfig.from_toml(config_path)
    repeat = json.loads(json.dumps(evolve(config)))
    assert len(saved.pop("timing")) == 3
    repeat.pop("timing")
    assert saved == repeat
    history = saved["history"]
    assert saved["champion_id"] == 0
    for index, row in enumerate(history):
        assert row["best_id"] == 4 * index
        assert row["evaluations"] == 8 and len(row["candidates"]) == 4
        next_gen = history[index + 1]["candidates"] if index < 2 else []
        counts = Counter(pid for child in next_gen for pid in child["parents"])
        for c in row["candidates"]:
            assert c["offspring"] == counts[c["id"]]
            assert [o["seed"] for o in c["outcomes"]] == [5, 6]
    assert set(saved["comparison"]) == {"random", "rule", "neural"}
    winner = read_champion(config, saved)
    expected = saved["comparison"]["neural"]["outcomes"][0]
    assert evaluate(config, winner, (7,))[0].distance == expected["distance"]
    main(
        [
            "--config",
            str(config_path),
            "--champion",
            str(path),
            "--headless",
            "--ticks",
            "10",
            "--seed",
            "7",
        ]
    )
    assert json.loads(capsys.readouterr().out)["distance_units"] == expected["distance"]
    saved["champion"]["layout"]["version"] = 99
    with pytest.raises(ValueError):
        read_champion(config, saved)


def test_champion_conditions(tmp_path, capsys):
    cfg = tmp_path / "original.toml"
    cfg.write_text("""[simulation]
tick_rate=8
initial_population=5
[evolution]
ticks=7
generations=1
test_seeds=[21,22]
vision_cost=0.003
""")
    path = tmp_path / "winner.json"
    saved = evolve(SimulationConfig.from_toml(cfg))
    path.write_text(json.dumps(saved))
    original = path.read_bytes()

    def run(*args):
        main(["--champion", str(path), "--headless", *args])
        return json.loads(capsys.readouterr().out)

    result = run()
    assert result["seed"] == 21 and result["initial_population"] == 1
    assert result["distance_units"] == saved["comparison"]["neural"]["outcomes"][0]["distance"]
    assert run("--seed", "22")["evaluation"]["kind"] == "reproduction"
    assert run("--ticks", "3")["evaluation"]["kind"] == "preview"
    assert run("--seed", "24")["evaluation"]["kind"] == "evaluation"
    changed = tmp_path / "changed.toml"
    changed.write_text(cfg.read_text().replace("0.003", "0.02"))
    for args in (["--config", str(changed)], ["--population", "2"]):
        with pytest.raises(SystemExit):
            run(*args)
    result = run("--config", str(changed), "--allow-environment-change")
    assert result["evaluation"]["changes"]["settings.vision_cost"] == [0.003, 0.02]
    assert path.read_bytes() == original
    changed.write_text(cfg.read_text() + "\n[controller]\nhidden=[3]")
    with pytest.raises(SystemExit):
        run("--config", str(changed), "--allow-environment-change")
    del saved["simulation"]
    path.write_text(json.dumps(saved))
    with pytest.raises(SystemExit):
        run()
    assert run("--config", str(cfg))["evaluation"]["conditions"] == "unknown"
