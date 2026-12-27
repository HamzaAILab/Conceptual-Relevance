"""Run experiments I and II. No model fitting is involved."""

import argparse
import hashlib
import json
import logging
import platform
import sys
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
import yaml
from .dataset import load, dummy, partition
from .model import Lattice

ROOT = Path(__file__).resolve().parents[1]


def save(path, doc):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, indent=2, allow_nan=False), encoding="utf8")
    tmp.replace(path)


def run(cfg, data, out, synthetic=False, resume=False, selected=None):
    out.mkdir(parents=True, exist_ok=True)
    env = dict(
        os=platform.platform(),
        cpu=platform.processor() or platform.machine(),
        python=sys.version,
        packages={k: version(k) for k in ("numpy", "scipy", "matplotlib", "PyYAML")},
    )
    if (
        cfg["activation"] != "arithmetic"
        or cfg["timing_passes"] < 1
        or not {"cr", "stability_in"} <= set(cfg["methods"])
    ):
        raise ValueError(
            "Require arithmetic CR, stability_in and positive timing_passes"
        )
    manifest = dict(
        environment=env, config=cfg, synthetic=synthetic, completed=[], missing=[]
    )
    for name, spec in cfg["datasets"].items():
        if selected and name not in selected:
            continue
        start = perf_counter()
        path = data / spec["file"]
        if not synthetic and not path.exists():
            manifest["missing"].append(name)
            logging.warning("Missing %s", path)
            continue
        ctx = (
            dummy(spec["shape"], cfg["seed"], cfg["dummy_patterns"])
            if synthetic
            else load(path)
        )
        if list(ctx.matrix.shape) != spec["shape"]:
            raise ValueError(f"{name}: unexpected matrix shape {ctx.matrix.shape}")
        saved = data / spec["split"] if not synthetic and spec.get("split") else None
        parts = partition(ctx, cfg["seed"], cfg["reference_fraction"], saved)
        split = dict(reference=parts[0].objects, test=parts[1].objects)
        digest = hashlib.sha256(
            ctx.matrix.tobytes() if synthetic else path.read_bytes()
        ).hexdigest()
        source = b"".join(p.read_bytes() for p in sorted((ROOT / "src").glob("*.py")))
        key = hashlib.sha256(
            source
            + json.dumps([env, cfg, digest, synthetic, split], sort_keys=True).encode()
        ).hexdigest()
        folder = out / name
        folder.mkdir(exist_ok=True)
        save(folder / "split.json", split)
        full = len(Lattice(ctx, cfg["max_concepts"]).intents)
        left, right = [Lattice(c, cfg["max_concepts"]) for c in parts]
        shared = sorted(left.intents & right.intents)
        meta = dict(
            name=name,
            key=key,
            sha256=digest,
            shape=ctx.matrix.shape,
            full=full,
            n=len(shared),
            attribute_order=ctx.attributes,
            source="synthetic" if synthetic else path.name,
            split_mode="saved" if saved else "permutation",
            intents=shared,
            reference_sizes=[left.extents[b].bit_count() for b in shared],
            test_sizes=[right.extents[b].bit_count() for b in shared],
        )
        logging.info("%s | lattice %d | shared %d", name, full, len(shared))
        for method in cfg["methods"]:
            dest = folder / (method + ".json")
            if resume and dest.exists() and json.loads(dest.read_text())["key"] == key:
                logging.info("Resuming: %s already complete", method)
                continue
            result = dict(key=key)
            for side, lat in zip(("reference", "test"), (left, right)):
                score = lat.scorer(method)
                values = [score(b) for b in shared]
                timings = []
                for _ in range(cfg["timing_passes"]):
                    fresh = lat.scorer(method)
                    elapsed = []
                    for b, expected in zip(shared, values):
                        t = perf_counter()
                        actual = fresh(b)
                        elapsed.append(perf_counter() - t)
                        if actual != expected:
                            raise ArithmeticError("Inconsistent score across passes")
                    timings.append(elapsed)
                result[side] = dict(values=values, seconds=timings)
            save(dest, result)
        meta["execution_seconds"] = perf_counter() - start
        save(folder / "context.json", meta)
        manifest["completed"].append(name)
        save(out / "manifest.json", manifest)
    save(out / "manifest.json", manifest)
    if not manifest["completed"]:
        raise ValueError("No inputs available. Check --data or use --dummy.")
    return manifest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=ROOT / "config.yaml")
    p.add_argument("--data", type=Path, default=ROOT / "data")
    p.add_argument("--out", type=Path)
    p.add_argument("--dummy", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--only", nargs="+")
    args = p.parse_args()
    cfg = yaml.safe_load(args.config.read_text())
    if set(args.only or []) - set(cfg["datasets"]):
        p.error("Unknown dataset name")
    out = args.out or ROOT / "outputs" / ("dummy" if args.dummy else "public")
    out.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        handlers=[logging.StreamHandler(), logging.FileHandler(out / "run.log")],
    )
    run(cfg, args.data, out, args.dummy, args.resume, args.only)
    from .evaluate import evaluate

    evaluate(out)
