"""Serve the deck and score a split live from its last slide.

Rehearsal (validation, safe to repeat):  PYTHONPATH=src .venv/bin/python presentation-kit/ml-deck/live_demo.py
The real thing (opens the sealed test):  ... live_demo.py --live
Then open http://127.0.0.1:8765 and press the button on the last slide.
"""

import json
import os
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from pyspark.sql import functions as F

from citibike_spark import spark_gpu as g
from citibike_spark.runtime import ROOT, session

LIVE = "--live" in sys.argv
SPLIT = "test" if LIVE else "validation"
PORT = 8765
ORIGIN = f"http://127.0.0.1:{PORT}"
CHUNKS = 8
DECK = Path(__file__).with_name("dist") / "presentation.html"
RESULT = g.REPORTS / "live_test_result.json"
CHOSEN = {
    "four_week": ("baseline", None, None),
    "xgboost_spark_gpu": ("xgboost", g.MODELS, None),
    "network": ("nn", [g.MODELS / "EXP-034-nb-seed42/model.pt"], "nb_median"),
}

state = {"mode": SPLIT, "state": "warming", "progress": 0, "rows": 0, "mae": {}}
lock = threading.Lock()
spark = None


def warm_up():
    global spark
    spark = session(threads=4, gpu=True)
    # A finished live run is shown again, never recomputed.
    if LIVE and RESULT.exists():
        saved = json.loads(RESULT.read_text())
        if saved.get("state") == "done":
            state.update(saved, replay=True)
            return
    state["state"] = "ready"


def save():
    if LIVE:
        RESULT.write_text(json.dumps(state, indent=2))


def run():
    try:
        files = sorted(str(p) for p in (g.DATASET / f"split={SPLIT}").glob("*.parquet"))
        exprs = [F.count(F.lit(1)).alias("n")]
        for name in CHOSEN:
            for t in g.TARGETS:
                err = F.col(f"{name}.{t}") - F.col(t)
                exprs += [
                    F.sum(F.abs(err)).alias(f"{name}__{t}__abs"),
                    F.sum(err * err).alias(f"{name}__{t}__sq"),
                    F.sum(err).alias(f"{name}__{t}__err"),
                ]
        dates = {}
        state["started"] = datetime.now().astimezone().isoformat(timespec="seconds")
        save()  # records that the test set has been opened, even if the run dies
        step = -(-len(files) // CHUNKS)
        for i in range(0, len(files), step):
            frame = g.add_predictions(spark.read.parquet(*files[i : i + step]), CHOSEN)
            for row in frame.groupBy("forecast_date_ny").agg(*exprs).collect():
                values = row.asDict()
                total = dates.setdefault(str(values.pop("forecast_date_ny")), dict.fromkeys(values, 0))
                for key, value in values.items():
                    total[key] += value
            rows = sum(d["n"] for d in dates.values())
            state.update(
                rows=rows,
                dates=len(dates),
                progress=min(1, (i + step) / len(files)),
                mae={
                    name: sum(d[f"{name}__{t}__abs"] for d in dates.values() for t in g.TARGETS)
                    / (len(g.TARGETS) * rows)
                    for name in CHOSEN
                },
            )
        boot = g.date_bootstrap([dates[d] for d in sorted(dates)], list(CHOSEN))
        state["gap"] = boot["paired_mae_deltas"]["network - four_week"]
        state["state"] = "done"
        save()
    except Exception as error:  # shown on the slide instead of a frozen bar
        state.update(state="error", error=str(error).splitlines()[0][:200])
        raise


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/status":
            self.reply(200, json.dumps(state).encode())
        elif self.path == "/":
            self.reply(200, DECK.read_bytes(), "text/html; charset=utf-8")
        else:
            self.reply(404, b"{}")

    def do_POST(self):
        # Only the deck served from here may start a run.
        if self.path != "/run" or self.headers.get("Origin") != ORIGIN:
            return self.reply(403, b"{}")
        with lock:
            if state["state"] == "ready":
                state["state"] = "running"
                threading.Thread(target=run, daemon=True).start()
        self.reply(200, json.dumps(state).encode())

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    os.environ["PYTHONPATH"] = os.pathsep.join(
        filter(None, (str(ROOT / "src"), os.environ.get("PYTHONPATH")))
    )
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=warm_up, daemon=True).start()
    print(f"{'LIVE: TEST SET' if LIVE else 'rehearsal: validation'} -> {ORIGIN}", flush=True)
    server.serve_forever()
