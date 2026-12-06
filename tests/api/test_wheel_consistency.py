import re
from datetime import UTC, datetime

import pytest

pytestmark = pytest.mark.svg


@pytest.mark.parametrize("lat", [40.123457, 70.0])
def test_aspectos_rueda_igual_json(lat):
    from app.chart import compute_chart
    from app.svg import render_wheel

    c = compute_chart(datetime(1975, 3, 12, 5, 30, tzinfo=UTC), lat, -3.987653)
    n_json = len(c.body["aspects"])
    assert n_json == len(list(c.chart_data.aspects))
    svg = render_wheel(c, "classic", False)
    assert len(re.findall(r"<g kr:node='Aspect'", svg)) == n_json
    pares = {(a["a"], a["b"], a["type"]) for a in c.body["aspects"]}
    assert len(pares) == n_json
