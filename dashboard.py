"""Conceptual Relevance • HAMZA AI local research dashboard."""

import argparse
import json
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_hex(24)
MAX_BODY = 150000
import math
import yaml
import numpy as np
from src.dataset import load, dummy, partition
from src.model import Lattice
from src.evaluate import pearson, tau

CFG = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf8"))
DATA = json.loads(
    (ROOT / "dashboard.html")
    .read_text(encoding="utf8")
    .split('<script id="catalog" type="application/json">')[1]
    .split("</script>")[0]
)
DEFAULTS = DATA["defaults"]
PAPER = DATA["paper"]


def path_for(name):
    return ROOT / "data" / CFG["datasets"][name]["file"]


def html_page():
    template = (ROOT / "dashboard.html").read_text(encoding="utf8")
    available = [n for n in PAPER if n in CFG["datasets"] and path_for(n).is_file()]
    return template.replace("token='';", "token='" + TOKEN + "';").replace(
        "available=[];", "available=" + json.dumps(available) + ";"
    )


def display_indices(values):
    """Affine visualization of [-1,1]. This is not accuracy."""
    return [None if v is None else 85 + 4.5 * (1 + v) for v in values]


def run(q):
    name = q["dataset"]
    item = PAPER[name]
    p = {k: q[k] for k in DEFAULTS}
    if p == DEFAULTS:
        return dict(
            source="paper", params=q, **{k: v for k, v in item.items() if k != "images"}
        )
    if p["source"] not in ("local", "dummy") or p["method"] not in ("in", "ex"):
        raise ValueError("Unknown input or baseline.")
    for k, lo, hi in [
        ("seed", 0, 4294967295),
        ("fraction", 10, 90),
        ("weight", 0, 100),
    ]:
        if type(p[k]) is not int or not lo <= p[k] <= hi:
            raise ValueError(f"Invalid {k}")
    synthetic = p["source"] == "dummy"
    if synthetic:
        ctx = dummy(item["shape"], p["seed"], CFG["dummy_patterns"])
    else:
        path = path_for(name)
        if not path.is_file():
            raise ValueError(f"Add {path.name} in data or choose a synthetic fixture.")
        ctx = load(path)
        if list(ctx.matrix.shape) != item["shape"]:
            raise ValueError("Input dimensions differ from Table 1.")
    a, b = partition(ctx, p["seed"], p["fraction"] / 100)
    sides = [Lattice(c, CFG["max_concepts"]) for c in (a, b)]
    shared = sorted(sides[0].intents & sides[1].intents)
    if not shared:
        raise ValueError("No shared intents. Try another split.")
    w = p["weight"] / 100

    def scorer(lat, key):
        fn = lat.scorer(key)
        if key == "cr" and w != 0.5:

            def weighted(intent):
                _, alpha, beta, _ = fn(intent)
                return w * alpha + (1 - w) * beta

            return weighted
        return lambda intent: fn(intent)[0]

    scores = []
    times = []
    points = []
    for key in ("cr", "stability_" + p["method"]):
        pairs = []
        durations = []
        for lat in sides:
            fn = scorer(lat, key)
            pairs.append([fn(i) for i in shared])
            fn = scorer(lat, key)
            seconds = []
            for i in shared:
                start = perf_counter()
                fn(i)
                seconds.append(perf_counter() - start)
            durations.append(seconds)
        r = pearson(*map(np.array, pairs))
        scores.append(float(r) if math.isfinite(r) else None)
        times.append(1000 * tau(*durations))
        points.append(list(zip(*pairs)))
    return dict(
        source=p["source"],
        params=q,
        shape=item["shape"],
        n=len(shared),
        lattice=len(Lattice(ctx, CFG["max_concepts"]).intents),
        scores=scores,
        times=times,
        points=points,
        indices=display_indices(scores),
        intents=[hex(i) for i in shared],
        attributes=ctx.attributes,
        partition=[c.objects for c in (a, b)],
    )


class Handler(BaseHTTPRequestHandler):
    """CR's localhost, no-store, anti-CSRF request architecture retained."""

    def reply(self, data, kind="application/json", code=200):
        body = data.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; "
            "style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host or self.path != "/":
            return self.send_error(404)
        self.reply(html_page(), "text/html")

    def do_POST(self):
        if (
            self.path != "/run"
            or self.headers.get("Host") != self.server.host
            or self.headers.get("X-CR") != TOKEN
        ):
            return self.send_error(403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                raise ValueError("Invalid request length.")
            output = run(json.loads(self.rfile.read(length)))
            self.reply(json.dumps(output, allow_nan=False))
        except Exception as exc:
            self.reply(json.dumps({"error": str(exc)}), code=400)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.host = "127.0.0.1:" + str(server.server_port)
        url = "http://" + server.host + "/"
        print("CR dashboard", url, "\nPress Ctrl+C to stop.", flush=True)
        if not args.no_browser:
            threading.Timer(0.4, webbrowser.open, args=[url]).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
