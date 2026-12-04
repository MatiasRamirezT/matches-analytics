from unittest.mock import Mock

import pytest
from sqlalchemy import text

from app.core.config import settings
from scripts.benchmark_analytics import measure, run


@pytest.mark.parametrize("host", ["db", "db_test"])
def test_benchmark_refuses_other_databases(monkeypatch, host):
    monkeypatch.setattr(settings, "DB_HOST", host)
    with pytest.raises(ValueError, match="db_bench"):
        run(128, 3)


def test_benchmark_summarizes_each_execution_without_double_counting_child_buffers():
    conn = Mock()
    conn.execute.return_value = [(1, "HOME", 0), (2, "AWAY", 3)]
    conn.scalar.side_effect = [
        [{"Execution Time": ms, "Plan": {"Shared Hit Blocks": hit, "Shared Read Blocks": read,
                                         "Plans": [{"Shared Hit Blocks": 7, "Shared Read Blocks": 1}]}}]
        for ms, hit, read in [(11, 20, 2), (3, 12, 40), (4, 7, 1)]
    ]
    params = {"team": 1}
    report, rows = measure(conn, {"historial": (text("SELECT :team"), params)}, 3)
    case = report["historial"]
    assert rows["historial"] == [(1, "HOME", 0), (2, "AWAY", 3)]
    assert (case["filas"], case["mediana_ms"], case["mediana_bloques_compartidos"]) == (2, 4, 22)
    assert len(case["planes"]) == 3
    for call in conn.scalar.call_args_list:
        query, bound = call.args
        assert str(query) == "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) SELECT :team"
        assert bound == params
