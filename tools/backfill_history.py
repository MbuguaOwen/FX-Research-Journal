"""Fill the pre-journal gap with clearly labeled, score-only historical forecasts."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent / "Expansion Review and Shadow"
RUNTIME = BASE / "JOURNAL_FORECASTS"
TRIAL = BASE / "Shadow_trial"
REPLAY = BASE / "RETROSPECTIVE_REPLAY"
MONTHLY = REPLAY / "MONTHLY_SIGNALS_2026_11"
OUTPUT = RUNTIME / "retrospective"
UTC = timezone.utc
MODEL = "473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087"
SCOPE = "Historical feature reconstruction only. Not an issued alert, missed observation, or trial input."
SYMBOLS = ("EURUSD", "USDCAD", "XAUUSD")
POINT = {"EURUSD": 0.00001, "USDCAD": 0.00001, "XAUUSD": 0.001}
REPLAY_START = int(datetime(2026, 11, 2, tzinfo=UTC).timestamp())
CALENDAR = (
    ("payrolls", "2026-10-02T12:30:00+00:00", "https://www.bls.gov/schedule/2026/10_sched.htm"),
    ("CPI", "2026-10-14T12:30:00+00:00", "https://www.bls.gov/schedule/2026/10_sched.htm"),
    ("FOMC", "2026-10-28T18:00:00+00:00",
     "https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm"),
)


def require(value: bool, message: str) -> None:
    if not value:
        raise RuntimeError(message)


def stamp(value: int) -> str:
    return datetime.fromtimestamp(value, UTC).isoformat(timespec="seconds")


def packed(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":"))


def calendar_hash() -> str:
    return hashlib.sha256(packed(CALENDAR).encode("utf8")).hexdigest()


def duka_connection() -> tuple[bool, str | None]:
    try:
        with socket.create_connection(("datafeed.dukascopy.com", 443), timeout=3):
            return True, None
    except OSError as error:
        return False, type(error).__name__


def existing_hours(worker) -> set[tuple[str, int]]:
    known = set()
    with (MONTHLY / "all_hours.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            require(row.get("model_sha256") == MODEL, "Unexpected monthly replay model")
            known.add((row["instrument"], int(datetime.fromisoformat(
                row["window_start_utc"].replace("Z", "+00:00")).timestamp())))

    for path in sorted((RUNTIME / "hours").glob("????????T??Z.json")):
        batch = json.loads(path.read_bytes())
        require(batch.get("scope") == worker.NOTICE and batch.get("model") == MODEL,
                "Unexpected hourly journal row")
        known.update((row["symbol"], int(datetime.fromisoformat(
            row["start"].replace("Z", "+00:00")).timestamp())) for row in batch["rows"])

    replay_path = RUNTIME / "replay.json"
    if replay_path.is_file():
        replay = json.loads(replay_path.read_bytes())
        known.update((row["symbol"], int(datetime.fromisoformat(
            row["start"].replace("Z", "+00:00")).timestamp()))
                     for batch in replay for row in batch["rows"])

    for folder in (RUNTIME / "recovered", OUTPUT):
        if folder.is_dir():
            for path in folder.glob("????????T??Z_*.json"):
                row = json.loads(path.read_bytes())
                known.add((row["symbol"], int(datetime.fromisoformat(
                    row["start"].replace("Z", "+00:00")).timestamp())))
    return known


def read_mt5(worker, connect, starts: dict[str, list[int]], first: int, last: int) -> tuple[dict, dict]:
    bars_by_symbol, errors = {}, {}
    step = 7 * 86400
    with connect() as (proof, read):
        require(proof.get("demo") and proof.get("investor") and
                not proof.get("account_trading") and not proof.get("algo_trading"),
                "MT5 is not a verified read-only investor session")
        for symbol in SYMBOLS:
            if not starts[symbol]:
                continue
            bars = {}
            try:
                chunk_first = first
                while chunk_first <= last:
                    chunk_last = min(chunk_first + step - 60, last)
                    values = read(symbol, chunk_first, chunk_last)
                    require(not (set(bars) & set(values)), "Overlapping MT5 history chunks")
                    bars.update(values)
                    chunk_first = chunk_last + 60
                bars_by_symbol[symbol] = bars
            except Exception as error:
                errors[symbol] = type(error).__name__
                bars_by_symbol[symbol] = {}
    return bars_by_symbol, errors


def score_row(worker, model, symbol: str, start: int, bars: dict,
              source: str, receipts: list[dict], computed: int, bars_hash) -> dict:
    first = (start // 86400 - 7) * 86400
    relevant = {key: value for key, value in bars.items() if first <= key < start}
    result = worker.calculate(model, symbol, start, relevant)
    require(result["lastBar"] == stamp(start - 60), "Source does not contain the required prior minute")
    require(result["score"] is not None and 0 <= result["score"] <= 1, "Invalid retrospective probability")
    return dict(
        scope=SCOPE, model=MODEL, symbol=symbol, start=stamp(start), end=stamp(start + 21600),
        kind="retrospective", original_kind="not_recorded", computed=stamp(computed),
        source=source, score=result["score"], cutoff=result["cutoff"], high=result["high"],
        benchmark=result["benchmark"], bid=result["bid"], move=result["move"], vol=result["vol"],
        events=result["events"], lastBar=result["lastBar"], inputHash=result["inputHash"],
        sourceHash=bars_hash(relevant), calendarHash=calendar_hash(),
        calendarSources=sorted({event[2] for event in CALENDAR}), receipts=receipts,
    )


def run(worker, connect, model) -> dict:
    require(not worker.stopped(), "Research display recovery is stopped")
    require(RUNTIME.resolve() == RUNTIME and not RUNTIME.is_symlink(), "Invalid recovery location")
    require(not OUTPUT.is_symlink(), "Invalid retrospective output directory")
    config = json.loads((RUNTIME / "journal_scope.json").read_bytes())
    require(config.get("scope") == worker.NOTICE and config.get("model") == MODEL,
            "Unexpected forecast registration")
    now = int(datetime.now(UTC).timestamp())
    oldest = now - 90 * 86400
    first_start = ((oldest + 3599) // 3600) * 3600
    last_start = min((now // 3600) * 3600, REPLAY_START) - 3600
    OUTPUT.mkdir(exist_ok=True)

    known = existing_hours(worker)
    candidates = {
        symbol: [start for start in range(first_start, last_start + 1, 3600)
                 if (symbol, start) not in known and model.reason(symbol, start) == "scheduled"]
        for symbol in SYMBOLS
    }
    pending = [(start, symbol) for symbol, starts in candidates.items() for start in starts]
    saved_count = len(list(OUTPUT.glob("????????T??Z_*.json")))
    status_path = RUNTIME / "retrospective_status.json"
    if not pending:
        previous = json.loads(status_path.read_bytes()) if status_path.is_file() else {}
        status = dict(reconstructed=saved_count, added_this_run=0,
                      unavailable=previous.get("unavailable", 0),
                      unavailable_rows=previous.get("unavailable_rows", []),
                      mt5_errors=previous.get("mt5_errors", {}),
                      dukascopy_available=previous.get("dukascopy_available"),
                      dukascopy_error=previous.get("dukascopy_error"),
                      oldest=stamp(first_start), latest=stamp(last_start),
                      calendar_sources=[row[2] for row in CALENDAR],
                      exported=stamp(int(datetime.now(UTC).timestamp())))
        worker.safe_write(status_path, json.dumps(status, indent=2) + "\n")
        return status

    model.CAL = [(category, int(datetime.fromisoformat(utc).timestamp()))
                 for category, utc, _ in CALENDAR]
    warmup = (min(start for start, _ in pending) // 86400 - 7) * 86400
    last = max(start for start, _ in pending) - 60
    mt5, mt5_errors = read_mt5(worker, connect, candidates, warmup, last)
    from recover_forecasts import bars_hash, duka_bars

    cache, unavailable = {}, []
    dukascopy_available = None
    dukascopy_error = None
    reconstructed = 0
    for start, symbol in pending:
        require(not worker.stopped(), "Retrospective reconstruction stopped before completion")
        bars, source, receipts = mt5.get(symbol, {}), "MT5", []
        try:
            row = score_row(worker, model, symbol, start, bars, source, receipts,
                            int(datetime.now(UTC).timestamp()), bars_hash)
        except (RuntimeError, KeyError, ValueError) as error:
            mt5_reason = type(error).__name__
            if dukascopy_available is None:
                dukascopy_available, dukascopy_error = duka_connection()
            if not dukascopy_available:
                unavailable.append(dict(symbol=symbol, start=stamp(start), reason="DukascopyUnavailable",
                                        mt5_reason=mt5_reason))
                continue
            first = (start // 86400 - 7) * 86400
            try:
                bars, receipts = duka_bars(symbol, first, start - 60, cache)
                source = "Dukascopy"
                row = score_row(worker, model, symbol, start, bars, source, receipts,
                                int(datetime.now(UTC).timestamp()), bars_hash)
            except (RuntimeError, KeyError, ValueError, OSError) as fallback_error:
                unavailable.append(dict(symbol=symbol, start=stamp(start),
                                        reason=type(fallback_error).__name__,
                                        mt5_reason=mt5_reason))
                continue
        name = datetime.fromtimestamp(start, UTC).strftime("%Y%m%dT%HZ") + "_" + symbol + ".json"
        target = OUTPUT / name
        try:
            worker.safe_write(target, packed(row), once=True)
        except FileExistsError:
            saved = json.loads(target.read_bytes())
            require(saved.get("model") == MODEL and saved.get("symbol") == symbol and
                    saved.get("start") == row["start"] and saved.get("inputHash") == row["inputHash"],
                    "Conflicting concurrent retrospective row")
            continue
        reconstructed += 1
        if reconstructed % 100 == 0:
            print("Retrospective rows written:", reconstructed, flush=True)

    status = dict(reconstructed=len(list(OUTPUT.glob("????????T??Z_*.json"))),
                  added_this_run=reconstructed,
                  unavailable=len(unavailable),
                  unavailable_rows=unavailable, mt5_errors=mt5_errors,
                  dukascopy_available=dukascopy_available, dukascopy_error=dukascopy_error,
                  oldest=stamp(first_start), latest=stamp(last_start),
                  calendar_sources=[row[2] for row in CALENDAR],
                  exported=stamp(int(datetime.now(UTC).timestamp())))
    worker.safe_write(status_path, json.dumps(status, indent=2) + "\n")
    return status


def main() -> None:
    sys.path.insert(0, str(RUNTIME))
    import forecast_feed as worker

    worker.guard()
    sys.path.insert(0, str(TRIAL))
    import model
    from feed import connect

    result = run(worker, connect, model)
    print("90-day history |", result["reconstructed"], "retrospective rows |",
          result["unavailable"], "unavailable")


if __name__ == "__main__":
    main()
