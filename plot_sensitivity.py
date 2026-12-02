"""Optional figure generator. Run note_h_stress.py before using this script."""

import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap


def main():
    directory = Path(__file__).resolve().parent / "results"
    with (directory / "issuer_sensitivity.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    recoveries = sorted({float(row["recovery_fraction"]) for row in rows}, reverse=True)
    days = sorted({int(row["settlement_day"]) for row in rows})
    gaps = {(float(row["recovery_fraction"]), int(row["settlement_day"])):
            float(row["pv_shortfall_usd"]) for row in rows}
    values = [[gaps[r, day] for day in days] for r in recoveries]
    cmap = LinearSegmentedColormap.from_list("claim_loss", ["#eff7f5", "#8ec4ba", "#166c69"])
    fig, ax = plt.subplots(figsize=(7, 2.75))
    ax.imshow(values, aspect="auto", cmap=cmap)
    ax.set_xticks(range(len(days)), [str(day) for day in days])
    ax.set_yticks(range(len(recoveries)), [f"{r:.0%}" for r in recoveries])
    for i, vals in enumerate(values):
        for j, value in enumerate(vals):
            color = "#ffffff" if i == 2 else "#132d36"
            ax.text(j, i, f"${value:,.0f}", ha="center", va="center", color=color,
                    fontweight="semibold", fontsize=12)
    ax.set_xticks([x - .5 for x in range(1, len(days))], minor=True)
    ax.set_yticks([x - .5 for x in range(1, len(recoveries))], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(axis="both", which="both", length=0, colors="#243f49", pad=6)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xlabel("Estate settlement day", fontsize=11, labelpad=3)
    ax.set_ylabel("Unsecured recovery", fontsize=11)
    ax.set_title("Present-value shortfall on the admitted claim (USD)", loc="left",
                 fontsize=13, color="#173348", fontweight="bold", pad=9)
    fig.tight_layout()
    fig.savefig(directory / "issuer_sensitivity.png", dpi=230, bbox_inches="tight", pad_inches=.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
