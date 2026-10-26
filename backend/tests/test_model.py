"""The server's numpy implementation of the models matches PyTorch and the definition of Shapley values."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from conftest import EXAMPLE_INPUT, MODELS
from renalsense.model import Assessor, Network, egfr_ckd_epi_2021, feature_row, feature_values, shapley

FIXTURES = MODELS.parent / "fixtures.json"
assessor = Assessor(MODELS)


@pytest.mark.skipif(not FIXTURES.exists(), reason="fixtures.json is local only (written by src.export_frontend)")
def test_networks_match_pytorch():
    models = json.loads(MODELS.read_text(encoding="utf-8"))
    for task, cases in json.loads(FIXTURES.read_text(encoding="utf-8")).items():
        net = Network.from_json(models[task])
        for c in cases:
            p = net.predict_proba(np.array([np.nan if v is None else v for v in c["features"]]))
            assert np.max(np.abs(p - c["proba"])) < 1e-5


def test_egfr_matches_python_pipeline():
    for creatinine, age, female, want in [(0.6, 30, True, 123.75786412164246), (1.0, 45, False, 94.58755818693466),
                                          (1.8, 47, True, 34.53918948989387), (3.5, 70, False, 18.006411513051432)]:
        assert egfr_ckd_epi_2021(creatinine, age, female) == pytest.approx(want, abs=1e-9)


def test_every_model_column_comes_from_the_form():
    values = feature_values(EXAMPLE_INPUT, 30)
    for net in (assessor.stage, assessor.onset, assessor.progression):
        assert all(c in values for c in net.columns)
        feature_row(net.columns, values)
    assert not any(c.startswith("egfr") for c in assessor.stage.columns), "stage model must not see eGFR (the stage's definition)"


@pytest.mark.parametrize("task", ["onset", "progression"])
def test_shap_matches_definition(task):
    """Exact Shapley values, computed directly from the definition with one model call per coalition."""
    net = getattr(assessor, task)
    typical = {c: 0.0 if c.startswith("dx_") else net.medians[j] for j, c in enumerate(net.columns)}
    row = feature_row(net.columns, feature_values(EXAMPLE_INPUT, 75 if task == "onset" else 30))
    ref = np.array([typical[c] for c in net.columns])
    groups = [[net.columns.index(c) for c in g] for g in
              (["egfr_last", "creatinine_last"], ["bun_last"], ["albumin_last"], ["sbp_mean", "dbp_mean"], ["hemoglobin_last"], ["dx_diabetes"])]
    base, full, values = shapley(net, row, ref, groups, lambda z: net.calibrated_from_logit(z[:, 0]))

    def v(mask):
        r = row.copy()
        for k, g in enumerate(groups):
            if not mask >> k & 1:
                r[g] = ref[g]
        return net.calibrate(net.predict_proba(r)[1])

    n = len(groups)
    for i in range(n):
        phi = sum(math.factorial(bin(m).count("1")) * math.factorial(n - bin(m).count("1") - 1) / math.factorial(n)
                  * (v(m | 1 << i) - v(m)) for m in range(1 << n) if not m >> i & 1)
        assert values[i] == pytest.approx(phi, abs=1e-9)
    assert full - base == pytest.approx(values.sum(), abs=1e-12)  # the contributions add up
    assert full == pytest.approx(v((1 << n) - 1), abs=1e-9)


def test_assessment_explanation_adds_up():
    for extra in ({}, {"serumCreatinine": 0.8}, {"egfr": 75}):
        r = assessor.assess({**EXAMPLE_INPUT, **extra})
        total = sum(f["contribution"] for f in r["feature_importance"])
        assert r["risk"]["probability"] == pytest.approx(r["risk"]["typical_probability"] + total, abs=1e-9)
        assert 0 <= r["risk"]["probability"] <= 1
        assert sum(r["stage_model"]["probabilities"]) == pytest.approx(1)


def test_kidney_failure_range_is_flagged():
    r = assessor.assess({**EXAMPLE_INPUT, "serumCreatinine": 6.0})
    assert r["egfr"] < 15 and "kidney failure" in r["risk"]["note"]
    assert "note" not in assessor.assess(EXAMPLE_INPUT)["risk"]
