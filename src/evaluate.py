"""Generate Table 1, Figures 2 and 3 and a separate benchmark comparison."""

import csv
import json
import sys
from pathlib import Path
import numpy as np
from scipy.stats import pearsonr
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def pearson(x, y):
    """Eq. 9. Constant vectors have undefined correlation."""
    if len(x) < 2 or not np.ptp(x) or not np.ptp(y):
        return np.nan
    x, y = np.asarray(x), np.asarray(y)
    x, y = x - x[0], y - y[0]
    a, b = x - np.mean(x), y - np.mean(y)
    r = float((a @ b) / (np.linalg.norm(a) * np.linalg.norm(b)))
    if not np.isclose(r, pearsonr(x, y).statistic):
        raise ArithmeticError("Pearson checks disagree")
    return float(np.clip(r, -1, 1))


def tau(t1, t2):
    """Eq. 10. Average over passes, concepts and both sides."""
    return float((np.mean(t1) + np.mean(t2)) / 2) if np.size(t1) else np.nan


def write(path, header, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def evaluate(out):
    doc = read(out / "manifest.json")
    cfg = doc["config"]
    names = list(cfg["datasets"])
    label = "Synthetic fixtures" if doc["synthetic"] else "Reconstructed experiment"
    fig, axes = plt.subplots(
        len(names),
        2,
        figsize=(9, 3.15 * len(names)),
        squeeze=False,
        layout="constrained",
    )
    bar, panels = plt.subplots(
        (len(names) + 2) // 3,
        3,
        figsize=(12, 3.6 * ((len(names) + 2) // 3)),
        squeeze=False,
        layout="constrained",
    )
    fig.suptitle(label + "  |  Reference versus test")
    bar.suptitle(label + "  |  Mean seconds per concept")
    table, summary, comparison = [], [], []
    colors = ["#2353bf", "#c73340"]
    for i, name in enumerate(names):
        ax = panels.flat[i]
        if name not in doc["completed"]:
            for a in [ax, *axes[i]]:
                a.axis("off")
                a.text(0.5, 0.5, name + "\nNo run", ha="center", va="center")
            continue
        folder = out / name
        meta = read(folder / "context.json")
        n = meta["n"]
        table.append([name, *meta["shape"], meta["full"], n])
        targets = cfg["datasets"][name]["target"]
        times = []
        for method in cfg["methods"]:
            data = read(folder / (method + ".json"))
            if data["key"] != meta["key"]:
                raise ValueError("Mismatched checkpoint")
            left, right = data["reference"], data["test"]
            x, y = [np.array([v[0] for v in side["values"]]) for side in (left, right)]
            r = pearson(x, y)
            t = tau(left["seconds"], right["seconds"])
            summary.append([name, method, n, r, t, t * n * 2])
            rows = []
            for j, b in enumerate(meta["intents"]):
                attrs = [
                    s for k, s in enumerate(meta["attribute_order"]) if (b >> k) & 1
                ]
                rows.append(
                    [
                        hex(b),
                        json.dumps(attrs),
                        meta["reference_sizes"][j],
                        meta["test_sizes"][j],
                        x[j],
                        y[j],
                        *[
                            np.mean(np.array(side["seconds"])[:, j])
                            for side in (left, right)
                        ],
                    ]
                )
            write(
                folder / (method + ".csv"),
                [
                    "intent_mask",
                    "intent",
                    "reference_extent_size",
                    "test_extent_size",
                    "x",
                    "y",
                    "reference_s",
                    "test_s",
                ],
                rows,
            )
            if method not in ("cr", "stability_in"):
                continue
            col = int(method == "stability_in")
            times.append((col, t))
            if not doc["synthetic"]:
                comparison.append(
                    [
                        name,
                        method,
                        meta["full"] - targets[0],
                        n - targets[1],
                        r,
                        targets[2 + col],
                        r - targets[2 + col],
                        t * 1000,
                        targets[4 + col],
                    ]
                )
            a = axes[i, col]
            a.scatter(x, y, s=13, c=colors[col], marker="os"[1 - col], alpha=0.7)
            if np.isfinite(r):
                line = np.array([x.min(), x.max()])
                a.plot(
                    line, np.polyval(np.polyfit(x, y, 1), line), color=colors[col], lw=1
                )
            title = ["CR", "Intentional stability"][col]
            a.set(
                title=f"{name} · {title} · r = {r:.4f}",
                xlabel="Reference",
                ylabel="Test",
            )
            a.grid(alpha=0.16)
        tc, ts = [t for _, t in sorted(times)]
        ax.bar(["CR", "Stability"], [tc, ts], color=colors, width=0.55)
        ax.set(
            title=f"{name} · stability / CR = {ts/tc:.2f}×" if tc > 0 else name,
            ylabel="Seconds",
        )
        ax.grid(axis="y", alpha=0.2)
    write(
        out / "table1.csv",
        ["dataset", "objects", "attributes", "lattice", "shared"],
        table,
    )
    write(
        out / "metrics.csv",
        ["dataset", "index", "n", "pearson", "tau_seconds", "scoring_seconds_per_pass"],
        summary,
    )
    if comparison:
        write(
            out / "comparison.csv",
            [
                "dataset",
                "index",
                "lattice_delta",
                "shared_delta",
                "measured_r",
                "paper_r",
                "delta_r",
                "measured_ms",
                "paper_ms_approx",
            ],
            comparison,
        )
    for chart, file in ((fig, "figure2"), (bar, "figure3")):
        chart.savefig(out / (file + ".png"), dpi=160)
        plt.close(chart)


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]))
