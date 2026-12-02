from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def main() -> None:
    plots_dir = Path("results/plots")
    plots_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv("results/bench.csv")

    df["policy"] = df.apply(
        lambda r: f"rr(q={int(r['quantum'])})" if r["algo"] == "rr" and pd.notna(r["quantum"]) else str(r["algo"]),
        axis=1,
    )

    wt_stats = df.groupby(["workload", "policy"])["avg_wt"].agg(["mean", "std", "count"]).reset_index()
    wt_stats["ci95"] = 1.96 * wt_stats["std"] / np.sqrt(wt_stats["count"].clip(lower=1))

    fig, ax = plt.subplots(figsize=(11, 5))
    for w_name, sub in wt_stats.groupby("workload"):
        ax.errorbar(sub["policy"], sub["mean"], yerr=sub["ci95"], marker="o", capsize=4, label=w_name)
    ax.set_title("Mean Average Waiting Time by Policy and Workload (95% CI)")
    ax.set_xlabel("Scheduling Policy")
    ax.set_ylabel("Average Waiting Time (ticks)")
    ax.tick_params(axis="x", rotation=35)
    ax.legend(title="Workload")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(plots_dir / "avg_wt_95ci.png", dpi=150)
    plt.close(fig)

    rr_df = df[df["algo"] == "rr"].groupby(["workload", "quantum"])[["avg_wt", "switches"]].mean().reset_index()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))
    for w_name, sub in rr_df.groupby("workload"):
        sub = sub.sort_values("quantum")
        ax1.plot(sub["quantum"], sub["avg_wt"], marker="o", label=w_name)
        ax2.plot(sub["quantum"], sub["switches"], marker="s", label=w_name)
    ax1.set_title("RR Quantum vs. Average Waiting Time")
    ax1.set_xlabel("Quantum (ticks)")
    ax1.set_ylabel("Mean Average Waiting Time (ticks)")
    ax1.legend(title="Workload")
    ax1.grid(True, alpha=0.3)

    ax2.set_title("RR Quantum vs. Context Switches")
    ax2.set_xlabel("Quantum (ticks)")
    ax2.set_ylabel("Mean Switches (count)")
    ax2.legend(title="Workload")
    ax2.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(plots_dir / "rr_quantum_vs_wt_switches.png", dpi=150)
    plt.close(fig)

    rt_stats = df.groupby(["workload", "policy"])["avg_rt"].agg(["mean", "std", "count"]).reset_index()
    rt_stats["ci95"] = 1.96 * rt_stats["std"] / np.sqrt(rt_stats["count"].clip(lower=1))

    fig, ax = plt.subplots(figsize=(11, 5))
    for w_name, sub in rt_stats.groupby("workload"):
        ax.errorbar(sub["policy"], sub["mean"], yerr=sub["ci95"], marker="^", capsize=4, label=w_name)
    ax.set_title("Mean Average Response Time Across Workloads (95% CI)")
    ax.set_xlabel("Scheduling Policy")
    ax.set_ylabel("Average Response Time (ticks)")
    ax.tick_params(axis="x", rotation=35)
    ax.legend(title="Workload")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(plots_dir / "avg_rt_comparison.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
