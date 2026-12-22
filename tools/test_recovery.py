import json
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import alert_feed
import backfill_history
import recover_forecasts

UTC = timezone.utc
MODEL = recover_forecasts.MODEL
SCOPE = recover_forecasts.SCOPE
CUTOFFS = {"EURUSD": 0.59737045915335, "USDCAD": 0.652816576808851, "XAUUSD": 0.5757000593169241}


class FakeWorker:
    def __init__(self):
        self.stopped_state = False

    def stopped(self):
        return self.stopped_state

    def calculate(self, model, symbol, start, bars):
        return dict(symbol=symbol, start=recover_forecasts.stamp(start),
                    end=recover_forecasts.stamp(start + 21600), score=.72, cutoff=CUTOFFS[symbol],
                    high=True, benchmark=.25, bid=1.08, move=.004, vol=.002,
                    events={"CPI": 0, "FOMC": 0, "payrolls": 0},
                    lastBar=recover_forecasts.stamp(start - 60), inputHash="a" * 64)

    @staticmethod
    def safe_write(path, text, once=False):
        path.parent.mkdir(parents=True, exist_ok=True)
        if once and path.exists():
            raise FileExistsError(path)
        path.write_text(text, encoding="utf8")


class ForecastRecoveryTests(unittest.TestCase):
    def test_dukascopy_reachability_failure_is_reported_without_raising(self):
        with patch.object(backfill_history.socket, "create_connection",
                          side_effect=TimeoutError):
            self.assertEqual(backfill_history.duka_connection(), (False, "TimeoutError"))

    def test_recovery_adds_sidecar_without_changing_missed_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            runtime, private = root / "runtime", root / "private"
            (runtime / "hours").mkdir(parents=True)
            config = dict(scope=recover_forecasts.JOURNAL_SCOPE, model=MODEL,
                          firstLiveHour="2026-12-21T14:00:00+00:00")
            (runtime / "journal_scope.json").write_text(json.dumps(config), encoding="utf8")
            start = int(datetime(2026, 12, 22, 10, tzinfo=UTC).timestamp())
            issue_path = runtime / "hours" / "20261222T10Z.json"
            original = dict(scope=config["scope"], model=MODEL, registration="reg", rows=[
                dict(symbol="EURUSD", start=recover_forecasts.stamp(start),
                     end=recover_forecasts.stamp(start + 21600), kind="missed",
                     computed=recover_forecasts.stamp(start + 120), reason="Outage"),
            ])
            issue_path.write_text(json.dumps(original), encoding="utf8")

            class ReadOnlyConnect:
                @contextmanager
                def __call__(self):
                    yield dict(demo=True, investor=True, account_trading=False, algo_trading=False), \
                        lambda symbol, first, last: {last: dict(open=1.08, high=1.081, low=1.079,
                                                                 close=1.08, spread_points=2, valid=True)}

            worker = FakeWorker()
            with patch.object(recover_forecasts, "RUNTIME", runtime), \
                 patch.object(recover_forecasts, "PRIVATE", private), \
                 patch.object(recover_forecasts, "RECOVERED", runtime / "recovered"):
                result = recover_forecasts.run(worker, ReadOnlyConnect(), object())
                saved = json.loads(issue_path.read_text(encoding="utf8"))
                rec_path = runtime / "recovered" / "20261222T10Z_EURUSD.json"
                recovered = json.loads(rec_path.read_text(encoding="utf8"))
                export = (private / "recovered_forecasts.js").read_text(encoding="utf8")

            self.assertEqual(result["recovered"], 1)
            self.assertEqual(saved["rows"][0]["kind"], "missed")
            self.assertEqual(recovered["kind"], "reconstructed")
            self.assertEqual(recovered["original_kind"], "missed")
            self.assertEqual(recovered["source"], "MT5")
            self.assertIn("window.FX_RECOVERED_FORECASTS=", export)

    def test_recovery_includes_misses_within_90_days_but_ignores_older_misses(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            runtime, private = root / "runtime", root / "private"
            (runtime / "hours").mkdir(parents=True)
            now = datetime(2026, 12, 22, 12, tzinfo=UTC)
            recent_start = int((now - timedelta(days=50)).replace(minute=0, second=0).timestamp())
            old_start = int((now - timedelta(days=91)).replace(minute=0, second=0).timestamp())
            first_live = recover_forecasts.stamp(old_start)
            config = dict(scope=recover_forecasts.JOURNAL_SCOPE, model=MODEL, firstLiveHour=first_live)
            (runtime / "journal_scope.json").write_text(json.dumps(config), encoding="utf8")
            for start in (recent_start, old_start):
                hour_file = runtime / "hours" / (
                    datetime.fromtimestamp(start, UTC).strftime("%Y%m%dT%HZ") + ".json")
                row = dict(symbol="EURUSD", start=recover_forecasts.stamp(start),
                           end=recover_forecasts.stamp(start + 21600), kind="missed",
                           computed=recover_forecasts.stamp(start + 120), reason="Outage")
                hour_file.write_text(json.dumps(dict(
                    scope=config["scope"], model=MODEL, rows=[row])), encoding="utf8")

            class FrozenDateTime(datetime):
                @classmethod
                def now(cls, tz=None):
                    return now if tz else now.replace(tzinfo=None)

            class ReadOnlyConnect:
                @contextmanager
                def __call__(self):
                    bars = {start - 60: dict(open=1.08, high=1.081, low=1.079,
                                             close=1.08, spread_points=2, valid=True)
                            for start in (recent_start, old_start)}
                    yield dict(demo=True, investor=True, account_trading=False, algo_trading=False), \
                        lambda symbol, first, last: bars

            worker = FakeWorker()
            with patch.object(recover_forecasts, "datetime", FrozenDateTime), \
                 patch.object(recover_forecasts, "RUNTIME", runtime), \
                 patch.object(recover_forecasts, "PRIVATE", private), \
                 patch.object(recover_forecasts, "RECOVERED", runtime / "recovered"):
                result = recover_forecasts.run(worker, ReadOnlyConnect(), object())

            self.assertEqual(result["recovered"], 1)
            self.assertEqual(result["unavailable"], 0)
            self.assertEqual(result["older_missed_ignored"], 1)

    def test_only_gaps_longer_than_two_check_intervals_are_reconstructed(self):
        with tempfile.TemporaryDirectory() as td:
            hold = Path(td)
            t0 = int(datetime(2026, 12, 22, 0, tzinfo=UTC).timestamp())
            rows = [{"time": recover_forecasts.stamp(t0 + seconds)} for seconds in (0, 600, 2400)]
            (hold / "journal.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in rows), encoding="utf8")
            with patch.object(alert_feed, "HOLD", hold):
                events = alert_feed.monitoring_gaps()
            self.assertEqual(len(events), 1)
            self.assertTrue(events[0]["reconstructed"])
            self.assertEqual(events[0]["from_time"], recover_forecasts.stamp(t0 + 600))
            self.assertEqual(events[0]["time"], recover_forecasts.stamp(t0 + 2400))

    def test_only_valid_crossings_are_published_as_recovered_model_alerts(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            start = int(datetime(2026, 12, 22, 10, tzinfo=UTC).timestamp())
            rows = []
            for symbol, high in (("EURUSD", True), ("USDCAD", False)):
                cutoff = CUTOFFS[symbol]
                score = cutoff + .01 if high else cutoff - .01
                rows.append(dict(
                    scope=SCOPE, model=MODEL, kind="reconstructed", original_kind="missed",
                    source="MT5", symbol=symbol, start=recover_forecasts.stamp(start),
                    end=recover_forecasts.stamp(start + 21600),
                    lastBar=recover_forecasts.stamp(start - 60),
                    computed=recover_forecasts.stamp(start + 86400),
                    inputHash="a" * 64, score=score, cutoff=cutoff, high=high, benchmark=.25,
                ))
            for index, row in enumerate(rows):
                (folder / f"20261222T10Z_{row['symbol']}.json").write_text(
                    json.dumps(row), encoding="utf8")
            with patch.object(alert_feed, "RECOVERED", folder):
                events = alert_feed.model_recoveries()
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["symbol"], "EURUSD")
            self.assertEqual(events[0]["source"], "MT5")


if __name__ == "__main__":
    unittest.main()
