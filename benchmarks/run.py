"""Compare retry policies after a 10 second slowdown, at several load levels."""
from dataclasses import replace
from pathlib import Path
from statistics import median

import matplotlib

from retrystorm import Config, simulate

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).parent.parent / "results"
POLICIES = {
    "no retries": {"retries": 0},
    "naive retries": {},
    "backoff + jitter": {"backoff": 0.5},
    "retry budget 10%": {"budget": 0.1},
    "circuit breaker": {"breaker": 0.5},
    "server drops expired": {"drop_expired": True},
}
LOADS = (50, 70, 85)
SEEDS = range(5)


def main():
    OUT.mkdir(exist_ok=True)
    lines = ["| policy | " + " | ".join(f"{r}% load: success, recovery" for r in LOADS) + " |",
             "|---" * (len(LOADS) + 1) + "|"]
    for name, change in POLICIES.items():
        cells = []
        for load in LOADS:  # capacity is 100 requests/s, so rate equals load percent
            config = replace(Config(rate=load), **change)
            runs = [simulate(config, s) for s in SEEDS]
            success = median(r.succeeded / r.offered for r in runs)
            times = [r.recovery_seconds(config) for r in runs]
            stuck = sum(t is None for t in times)
            finite = [t for t in times if t is not None]
            recovery = (f"stuck in {stuck}/{len(times)}" if stuck
                        else f"{median(finite):.0f}s")
            cells.append(f"{success:.0%}, {recovery}")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    (OUT / "benchmark.md").write_text("\n".join(lines) + "\n")

    plt.figure(figsize=(9, 4.5))
    for name, change in POLICIES.items():
        goodput = simulate(replace(Config(), **change), 0).goodput
        smooth = [sum(goodput[i:i + 3]) / 3 for i in range(len(goodput) - 2)]
        plt.plot(smooth, label=name, linestyle=(0, (4, 4)) if name == "backoff + jitter" else "-")
    plt.axvspan(30, 40, alpha=0.15, color="grey")
    plt.xlabel("seconds (grey: service 5x slower)")
    plt.ylabel("successful requests per second")
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(OUT / "goodput.png", dpi=150)
    print((OUT / "benchmark.md").read_text())


if __name__ == "__main__":
    main()
