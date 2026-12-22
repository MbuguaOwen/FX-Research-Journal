"""Reconstruct shadow-only missed forecasts from verified MT5 history, then Dukascopy."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ROOT.parent
BASE = PROJECTS / "Expansion Review and Shadow"
RUNTIME = BASE / "JOURNAL_FORECASTS"
TRIAL = BASE / "Shadow_trial"
REPLAY = BASE / "RETROSPECTIVE_REPLAY"
PRIVATE = ROOT / "private"
RECOVERED = RUNTIME / "recovered"
UTC = timezone.utc
MODEL = "473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087"
JOURNAL_SCOPE = "Independent research display only. Excluded from the held trial."
SCOPE = "Display-only reconstruction. Never an on-time issue or trial observation."
SYMBOLS = ("EURUSD", "USDCAD", "XAUUSD")
POINT = {"EURUSD": 0.00001, "USDCAD": 0.00001, "XAUUSD": 0.001}
MAX_RECOVERY_DAYS = 90


def require(value: bool, message: str) -> None:
    if not value:
        raise RuntimeError(message)


def stamp(value: int) -> str:
    return datetime.fromtimestamp(value, UTC).isoformat(timespec="seconds")


def instant(value: str) -> int:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Timestamp has no timezone")
    return int(parsed.timestamp())


def packed(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":"))


def sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf8"))


def scheduled_misses(worker) -> list[tuple[int, str, dict]]:
    config = read_json(RUNTIME / "journal_scope.json")
    require(config.get("scope") == JOURNAL_SCOPE, "Unexpected forecast scope")
    require(config.get("model") == MODEL, "Unexpected frozen model")
    first = instant(config["firstLiveHour"])
    latest = {}
    for path in sorted((RUNTIME / "hours").glob("????????T??Z.json")):
        batch = read_json(path)
        require(batch.get("scope") == JOURNAL_SCOPE and batch.get("model") == MODEL,
                "Unexpected hourly file")
        for row in batch.get("rows", []):
            start = instant(row["start"])
            require(start >= first and start % 3600 == 0 and row.get("symbol") in SYMBOLS,
                    "Invalid missed-hour key")
            if row.get("kind") == "missed":
                latest[(row["symbol"], start)] = row
    recovered = set()
    for path in RECOVERED.glob("????????T??Z_*.json"):
        row = read_json(path)
        require(row.get("scope") == SCOPE and row.get("model") == MODEL, "Invalid recovery record")
        recovered.add((row["symbol"], instant(row["start"])))
    misses = [(start, symbol, row) for (symbol, start), row in latest.items()
              if (symbol, start) not in recovered]
    return sorted(misses)


def bars_hash(bars: dict[int, dict]) -> str:
    normalized = [[key, value["open"], value["high"], value["low"], value["close"],
                   value["spread_points"], value["valid"]] for key, value in sorted(bars.items())]
    return sha(packed(normalized).encode("utf8"))


def duka_bars(symbol: str, first: int, last: int, cache: dict) -> tuple[dict[int, dict], list[dict]]:
    sys.path.insert(0, str(REPLAY))
    import dukascopy

    begin_day = datetime.fromtimestamp(first, UTC).date()
    end_day = datetime.fromtimestamp(last, UTC).date()
    bars: dict[int, dict] = {}
    receipts: list[dict] = []
    day = begin_day
    while day <= end_day:
        if day.weekday() < 5:
            series = {}
            for side in ("BID", "ASK"):
                key = (symbol, day, side)
                if key not in cache:
                    receipt, values = dukascopy.fetch(key)
                    cache[key] = (receipt, values)
                receipt, values = cache[key]
                receipts.append(dict(receipt))
                series[side] = values
            bid_rows, ask_rows = series["BID"], series["ASK"]
            midnight = int(datetime.combine(day, datetime.min.time(), UTC).timestamp())
            for minute, bid in bid_rows.items():
                ask = ask_rows.get(minute)
                key = midnight + minute
                if first <= key <= last and ask and ask[3] >= bid[3]:
                    bars[key] = dict(
                        utc=stamp(key), open=bid[0], high=bid[1], low=bid[2], close=bid[3],
                        tick_volume=bid[4], real_volume=0,
                        spread_points=round((ask[3] - bid[3]) / POINT[symbol]),
                        point=POINT[symbol], valid=True,
                    )
        day += timedelta(days=1)
    return bars, receipts


def record(worker, model, symbol: str, start: int, missed: dict, bars: dict[int, dict],
           source: str, receipts: list[dict], recovered_at: int,
           fallback_reason: str | None = None) -> dict:
    scored = worker.calculate(model, symbol, start, bars)
    require(scored["lastBar"] == stamp(start - 60), "Source does not contain the required prior minute")
    require(scored["score"] is not None and 0 <= scored["score"] <= 1, "Invalid reconstructed probability")
    first = (start // 86400 - 7) * 86400
    relevant = {key: value for key, value in bars.items() if first <= key < start}
    return dict(
        scope=SCOPE, model=MODEL, symbol=symbol, start=stamp(start), end=stamp(start + 21600),
        kind="reconstructed", original_kind="missed", original_reason=missed.get("reason"),
        computed=stamp(recovered_at), source=source, score=scored["score"], cutoff=scored["cutoff"],
        high=scored["high"], benchmark=scored["benchmark"], bid=scored["bid"], move=scored["move"],
        vol=scored["vol"], events=scored["events"], lastBar=scored["lastBar"],
        inputHash=scored["inputHash"], sourceHash=bars_hash(relevant), receipts=receipts,
        fallback_reason=fallback_reason,
    )


def run(worker, connect, model) -> dict:
    require(not worker.stopped(), "Research display recovery is stopped")
    require(RUNTIME.resolve() == RUNTIME and not RUNTIME.is_symlink(), "Invalid recovery location")
    require((ROOT / "index.html").is_file(), "Journal is unavailable")
    RECOVERED.mkdir(exist_ok=True)
    all_misses = scheduled_misses(worker)
    oldest = int(datetime.now(UTC).timestamp()) - MAX_RECOVERY_DAYS * 86400
    misses = [item for item in all_misses if item[0] >= oldest]
    if not misses:
        publish(worker)
        return {"recovered": 0, "unavailable": 0, "older_missed_ignored": len(all_misses)}

    by_symbol = {symbol: [start for start, pair, _ in misses if pair == symbol] for symbol in SYMBOLS}
    mt5 = {}
    mt5_errors = {}
    try:
        with connect() as (proof, read):
            require(proof.get("demo") and proof.get("investor") and
                    not proof.get("account_trading") and not proof.get("algo_trading"),
                    "MT5 is not a verified read-only investor session")
            for symbol, starts in by_symbol.items():
                if not starts:
                    continue
                first = (min(starts) // 86400 - 7) * 86400
                last = max(starts) - 60
                try:
                    mt5[symbol] = read(symbol, first, last)
                except Exception as error:
                    mt5_errors[symbol] = type(error).__name__
    except Exception as error:
        mt5_errors["session"] = type(error).__name__

    duka_cache = {}
    unavailable = []
    recovered = 0
    for start, symbol, missed in misses:
        if worker.stopped():
            raise RuntimeError("Recovery stopped before completion")
        source_bars = mt5.get(symbol, {})
        source = "MT5"
        receipts = []
        fallback_reason = None
        try:
            row = record(worker, model, symbol, start, missed, source_bars, source, receipts, int(datetime.now(UTC).timestamp()))
        except (RuntimeError, KeyError, ValueError) as error:
            fallback_reason = type(error).__name__
            first, last = (start // 86400 - 7) * 86400, start - 60
            try:
                source_bars, receipts = duka_bars(symbol, first, last, duka_cache)
                source = "Dukascopy"
                row = record(worker, model, symbol, start, missed, source_bars, source, receipts,
                             int(datetime.now(UTC).timestamp()), fallback_reason)
            except (RuntimeError, KeyError, ValueError, OSError) as error:
                unavailable.append(dict(symbol=symbol, start=stamp(start), reason=type(error).__name__,
                                        mt5_reason=mt5_errors.get(symbol)))
                continue
        name = datetime.fromtimestamp(start, UTC).strftime("%Y%m%dT%HZ") + "_" + symbol + ".json"
        target = RECOVERED / name
        if target.exists():
            continue
        try:
            worker.safe_write(target, packed(row), once=True)
        except FileExistsError:
            existing = read_json(target)
            require(existing.get("model") == MODEL and existing.get("symbol") == symbol and
                    existing.get("start") == row["start"] and existing.get("sourceHash") == row["sourceHash"] and
                    existing.get("inputHash") == row["inputHash"],
                    "Conflicting concurrent reconstruction")
            continue
        recovered += 1

    publish(worker)
    result = dict(recovered=recovered, unavailable=len(unavailable), unavailable_rows=unavailable,
                  mt5_errors=mt5_errors, older_missed_ignored=len(all_misses)-len(misses),
                  exported=stamp(int(datetime.now(UTC).timestamp())))
    worker.safe_write(RUNTIME / "recovery_status.json", json.dumps(result, indent=2) + "\n")
    return result


def publish(worker) -> None:
    rows = [read_json(path) for path in RECOVERED.glob("????????T??Z_*.json")]
    rows.sort(key=lambda row: (instant(row["start"]), row["symbol"]), reverse=True)
    seen = set()
    for row in rows:
        key = (row["symbol"], row["start"])
        require(key not in seen, "Duplicate reconstructed forecast")
        seen.add(key)
        require(row["kind"] == "reconstructed" and row["original_kind"] == "missed" and
                row["high"] == (row["score"] >= row["cutoff"]), "Invalid reconstructed forecast")
    PRIVATE.mkdir(exist_ok=True)
    target = PRIVATE / "recovered_forecasts.js"
    if target.is_symlink() or target.parent.resolve() != target.parent:
        raise RuntimeError("Invalid recovery export path")
    text = "window.FX_RECOVERED_FORECASTS=" + json.dumps(
        dict(schema=1, scope=SCOPE, model=MODEL, exported=stamp(int(datetime.now(UTC).timestamp())), rows=rows),
        ensure_ascii=True, allow_nan=False, separators=(",", ":"),
    ) + ";\n"
    worker.safe_write(target, text)


def main() -> None:
    sys.path.insert(0, str(RUNTIME))
    import forecast_feed as worker

    worker.guard()
    sys.path.insert(0, str(TRIAL))
    import model
    from feed import connect

    try:
        result = run(worker, connect, model)
    except Exception as error:
        log = RUNTIME / "recovery_errors.jsonl"
        with log.open("a", encoding="utf8") as stream:
            stream.write(packed(dict(utc=datetime.now(UTC).isoformat(timespec="seconds"),
                                     error=type(error).__name__)) + "\n")
        raise
    print("Recovery |", result["recovered"], "reconstructed |",
          result["unavailable"], "still unavailable")


if __name__ == "__main__":
    main()
