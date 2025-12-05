# plots.py

import matplotlib.pyplot as plt

def plot_results(spot_avg, perp_avg, spot_pnl, perp_pnl):
    plt.rcParams.update({
        "font.size": 14,
        "axes.titlesize": 18,
        "axes.labelsize": 16,
        "xtick.labelsize": 14,
        "ytick.labelsize": 14,
        "legend.fontsize": 14
    })

    fig, axes = plt.subplots(3, 1, figsize=(14, 12), sharex=True)

    axes[0].plot(spot_avg, label="Spot Avg")
    axes[0].plot(perp_avg, label="Perp Avg")
    axes[0].set_title("Spot vs Perp Average Prices")
    axes[0].legend()
    axes[0].grid(True)

    axes[1].plot(spot_pnl, marker="o", label="Spot PnL")
    axes[1].set_title("Spot PnL per Cycle")
    axes[1].legend()
    axes[1].grid(True)

    axes[2].plot(perp_pnl, marker="s", label="Perp Funding PnL")
    axes[2].set_title("Perp PnL")
    axes[2].legend()
    axes[2].grid(True)

    plt.tight_layout()
    plt.show()

