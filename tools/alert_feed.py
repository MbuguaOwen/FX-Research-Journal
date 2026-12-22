"""Local, read-only HTML alert feed. No broker, forecast engine or trial database."""
from pathlib import Path
from datetime import datetime, timedelta, timezone
from collections import Counter
import argparse
import csv
import hashlib
import json
import os
import tempfile

HERE = Path(__file__).resolve().parent
PROJECTS = HERE.parents[1]
BASE = PROJECTS / "Expansion Review and Shadow"
HOLD = BASE / "TRIAL_HOLD_20261221"
RUN = BASE / "Shadow_trial" / "run"
SITE = PROJECTS / "FX Research Journal"
PRIVATE = SITE / "private"
UTC = timezone.utc
SYMBOLS = ("EURUSD", "USDCAD", "XAUUSD")
MODEL = "473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087"
RECOVERED = BASE / "JOURNAL_FORECASTS" / "recovered"
MISSED_AFTER_SECONDS = 20 * 60
CUTOFFS = {"EURUSD": 0.59737045915335, "USDCAD": 0.652816576808851, "XAUUSD": 0.5757000593169241}
TYPES = {
    "london": "London heartbeat", "two_missed": "Two missed hours",
    "recovery": "Recording resumed", "collector_recovery": "Collector recovery",
    "hold-late": "Recorder silent for two hours", "operations": "Health notice"
}

def parse(text):
    d = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("Time must have a UTC offset")
    return d.astimezone(UTC)

def iso(d):
    return d.astimezone(UTC).isoformat(timespec="seconds")

def save(filename, name, data):
    if SITE.resolve() != SITE or not (SITE / "index.html").is_file():
        raise ValueError("Journal is unavailable")
    PRIVATE.mkdir(exist_ok=True)
    if PRIVATE.resolve() != PRIVATE or PRIVATE.is_symlink():
        raise ValueError("Invalid local destination")
    js = "window." + name + "=" + json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + ";\n"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=PRIVATE, delete=False, newline="\n") as f:
        f.write(js)
    try:
        os.replace(f.name, PRIVATE / filename)
    finally:
        Path(f.name).unlink(missing_ok=True)

def clean(row, source):
    stamp = iso(parse(row["utc"]))
    kind = str(row.get("kind", ""))
    key = str(row.get("key", ""))
    if key.startswith("hold-london-"):
        kind = "london"
    elif key.startswith("hold-late-"):
        kind = "hold-late"
    label = TYPES.get(kind, TYPES["operations"])
    symbol = row.get("instrument")
    symbol = symbol if symbol in SYMBOLS else None
    trial_test = row.get("test") is True
    status = ("Confirmed" if row["confirmed"] else "Unconfirmed") if type(row.get("confirmed")) is bool else "Log only"
    fingerprint = json.dumps([source, stamp, kind, symbol, trial_test, status, row.get("id", key)])
    return dict(id=hashlib.sha256(fingerprint.encode()).hexdigest()[:24], time=stamp, title=label,
                test=trial_test, symbol=symbol, status=status, source=source)


def monitoring_gaps():
    path = HOLD / "journal.jsonl"
    if not path.is_file():
        return []
    snapshots = {}
    with path.open(encoding="utf8") as lines:
        for line in lines:
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row.get("time"), str):
                continue
            stamp_value = iso(parse(row["time"]))
            snapshots[stamp_value] = row
    ordered = sorted(((parse(stamp_value), row) for stamp_value, row in snapshots.items()),
                     key=lambda item: item[0])
    result = []
    for (before, _), (after, _) in zip(ordered, ordered[1:]):
        seconds = int((after - before).total_seconds())
        if seconds <= MISSED_AFTER_SECONDS:
            continue
        left, right = iso(before), iso(after)
        fingerprint = json.dumps(["monitor-gap", left, right], separators=(",", ":"))
        result.append(dict(
            id=hashlib.sha256(fingerprint.encode()).hexdigest()[:24], time=right, from_time=left,
            title="Journal refresh gap reconstructed", test=False, symbol=None,
            status=f"{seconds // 60} minutes between checks", source="Local journal history",
            reconstructed=True,
        ))
    return result


def model_recoveries():
    result = []
    if not RECOVERED.is_dir():
        return result
    for path in sorted(RECOVERED.glob("????????T??Z_*.json")):
        row = json.loads(path.read_text(encoding="utf8"))
        if (row.get("scope") != "Display-only reconstruction. Never an on-time issue or trial observation."
                or row.get("model") != MODEL or row.get("kind") != "reconstructed"
                or row.get("original_kind") != "missed" or row.get("source") not in ("MT5", "Dukascopy")
                or row.get("symbol") not in SYMBOLS):
            raise ValueError("Invalid recovered model row")
        if row["high"] is not True:
            continue
        score, cutoff = row.get("score"), row.get("cutoff")
        if (type(score) not in (float, int) or type(cutoff) not in (float, int)
                or not 0 <= score <= 1 or cutoff != CUTOFFS[row["symbol"]] or score < cutoff
                or row["high"] != (score >= cutoff)):
            raise ValueError("Invalid recovered crossing")
        start = parse(row["start"])
        if (start.minute or start.second or parse(row["end"]) != start + timedelta(hours=6)
                or parse(row["lastBar"]) != start - timedelta(minutes=1)
                or parse(row["computed"]) < start or not isinstance(row.get("inputHash"), str)
                or len(row["inputHash"]) != 64):
            raise ValueError("Recovered crossing has invalid timestamps or provenance")
        fingerprint = json.dumps([row["symbol"], row["start"], row["source"],
                                  row["inputHash"], row["score"]], separators=(",", ":"))
        result.append(dict(
            id=hashlib.sha256(fingerprint.encode()).hexdigest()[:24], time=row["start"],
            recovered_at=row["computed"], start=row["start"], end=row["end"],
            title="Recovered high-score window", test=False, symbol=row["symbol"],
            status="Reconstructed · " + row["source"], source=row["source"],
            score=score, cutoff=cutoff, benchmark=row["benchmark"], reconstructed=True,
        ))
    return sorted(result, key=lambda event: (event["time"], event["id"]), reverse=True)


def live():
    # A display task only. Never consume a trial score, order, account record or price file.
    if any(p.exists() for p in (HOLD/"STOP_JOURNAL", HOLD/"STOP_ALERTS", HOLD/"STOP", RUN/"STOP", RUN/"start.json")):
        return
    now = datetime.now(UTC)
    health_time, good = None, None
    try:
        h = json.loads((HOLD/"health.json").read_text(encoding="utf8"))
        if h["scope"] == "health only" and type(h["recorder_healthy"]) is bool:
            health_time = iso(parse(h["checked_utc"]))
            good = h["recorder_healthy"]
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        pass
    notices, invalid, missing = {}, 0, 0
    for p, name in ((RUN/"health.jsonl", "Commissioning"), (HOLD/"health.jsonl", "Hold monitor")):
        try:
            with p.open(encoding="utf8") as lines:
                for line in lines:
                    if not line.strip():
                        continue
                    try:
                        event = clean(json.loads(line), name)
                        notices[event["id"]] = event
                    except (KeyError, ValueError, TypeError, AttributeError):
                        invalid += 1
        except (OSError, UnicodeError):
            missing += 1
    history = sorted(notices.values(), key=lambda x: (x["time"], x["id"]), reverse=True)
    history.extend(monitoring_gaps())
    history.sort(key=lambda x: (x["time"], x["id"]), reverse=True)
    save("alerts.js", "FX_ALERTS", dict(schema=1, exported=iso(now), checked=health_time,
         healthy=good, missing=missing, invalid=invalid, events=history,
         recoveries=model_recoveries(), mode="health-only"))

def verified(p, digest):
    data = p.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Archive changed. Check the historical source before rebuilding.")
    return data.decode("utf-8-sig")

def archive():
    # Separate manual build, using only archived projections. Never called by the minute task.
    review = BASE / "Review_v2"
    replays = BASE / "RETROSPECTIVE_REPLAY"
    frozen = json.loads(verified(review/"thresholds.json",
        "2791588d5c712cd6f892348f52b283b8d9d0bd48763d90cac51fafab796a670a"))
    limits = {s: frozen["instruments"][s]["cutoff"] for s in SYMBOLS}
    past = verified(review/"replay_2025.csv", "6a77e6142777990e5676f3a04e828f15e417244fe3e43ecbcb341c4b7542ff16")
    dec = verified(replays/"hourly_replay.csv", "05089e8128b2cd88f7d6aa8e7823abbe740a08d9d0bcb306a721fb73a269d728")
    count = Counter()
    seen, selected = set(), []
    for row in csv.DictReader(past.splitlines()):
        s, t = row["instrument"], parse(row["anchor_utc"])
        score, cutoff = float(row["fixed"]), float(row["threshold"])
        if (s,t) in seen or s not in limits or t.year != 2025 or not 0 <= score <= 1 or cutoff != limits[s]:
            raise ValueError("Invalid archive key, score or threshold")
        seen.add((s,t))
        if int(row["fired"]) != int(score >= cutoff):
            raise ValueError("Threshold comparison disagrees with archive")
        if score < cutoff:
            continue
        bench = float(row["schedule"])
        if not 0 <= bench <= 1:
            raise ValueError("Invalid hour benchmark")
        selected.append(dict(symbol=s, start=iso(t), end=iso(t+timedelta(hours=6)),
            score=score, threshold=cutoff, benchmark=bench))
        count[s] += 1
    recorded = [r for r in csv.DictReader(dec.splitlines()) if r["would_alert"] != ""]
    if len(recorded) != 693 or any(int(r["would_alert"]) for r in recorded):
        raise ValueError("December replay changed")
    if len(seen) != 12804 or count != {"EURUSD":182, "USDCAD":292, "XAUUSD":285}:
        raise ValueError("Incomplete historical archive")
    selected.sort(key=lambda x: (-parse(x["start"]).timestamp(), x["symbol"]))
    save("crossings.js","FX_CROSSINGS",dict(schema=1, mode="replay-only", limits=limits,
         history=selected, decForecasts=len(recorded), decCrossings=0))
    print("Verified 759 replay crossings. The December replay has zero.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true", help="Rebuild the private, historical crossing list only")
    if parser.parse_args().history:
        archive()
    else:
        live()

if __name__ == "__main__":
    main()
