import logging
import os
import pickle

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tkinter as tk
from tkinter import filedialog


logging.basicConfig(level=logging.ERROR,
                    format="%(levelname)s: %(message)s"
)

logger = logging.getLogger(__name__)

# Voltage divider parameters used to compute the resistance
R_FIXED = 100000  # 100 kOhm
VIN = 5.0  # V

# Number of files to compare and the colors used for each curve
N_FILES = 2
COLORS = ["purple", "tab:green", "tab:blue", "tab:red"]

Y_COL = "Resistance_kOhm"


def load_cycles(path):
    with open(path, "rb") as file:
        cycles_list = pickle.load(file)
    if not cycles_list:
        raise ValueError(f"The cycles list in {path} is empty.")
    return cycles_list


def reduce_cycles(cycles_list):
    """Returns one row per cycle with the mean of the second half."""
    cycle_means = []
    for cycle in cycles_list:
        cycle = cycle.copy()
        # resistance = R_FIXED * cycle["Voltage"] / (VIN - cycle["Voltage"]) # Rx GND
        resistance = R_FIXED * (VIN - cycle["Voltage"]) / cycle["Voltage"]  # Rx VCC
        cycle["Resistance"] = resistance.replace([np.inf, -np.inf], np.nan)
        cycle["Resistance_kOhm"] = cycle["Resistance"] / 1000

        t_start = cycle["Time"].iloc[0]
        t_half = t_start + 0.5 * (cycle["Time"].iloc[-1] - t_start)
        window = cycle[cycle["Time"] >= t_half]
        cycle_means.append(window.mean(numeric_only=True).to_frame().T)

    return pd.concat(cycle_means, ignore_index=True)


def select_files():
    root = tk.Tk()
    root.withdraw()
    root.lift()
    root.attributes("-topmost", True)

    paths = []
    for idx in range(N_FILES):
        logger.info(f"Please select Cycles_list.pkl file {idx + 1} of {N_FILES}.")
        path = filedialog.askopenfilename(
            title=f"Select Cycles_list.pkl ({idx + 1}/{N_FILES})",
            filetypes=[("Pickle files", "*.pkl"), ("All files", "*.*")]
        )
        if not path:
            return []
        paths.append(os.path.normpath(path))
    root.destroy()
    return paths


if __name__ == "__main__":
    logger.setLevel(logging.INFO)

    paths = select_files()
    if not paths:
        logger.info("File selection canceled.")
    else:
        fig_lin, ax_lin = plt.subplots(figsize=(12, 6))
        fig_log, ax_log = plt.subplots(figsize=(12, 6))

        for idx, path in enumerate(paths):
            color = COLORS[idx % len(COLORS)]
            # Use the experiment folder name as label
            label = os.path.basename(os.path.dirname(path)) or os.path.basename(path)

            average_cycle = reduce_cycles(load_cycles(path))

            missing = {"Force", Y_COL}.difference(average_cycle.columns)
            if missing:
                logger.error(f"{path}: missing columns {', '.join(sorted(missing))}.")
                continue

            valid = average_cycle["Force"].notna() & average_cycle[Y_COL].notna()
            order = average_cycle.loc[valid, "Force"].sort_values().index
            positive = valid & (average_cycle["Force"] > 0) & (average_cycle[Y_COL] > 0)
            order_log = [i for i in order if positive[i]]
            n_dropped = valid.sum() - len(order_log)
            if n_dropped:
                logger.warning(f"{label}: {n_dropped} cycles with non-positive Force "
                               f"or Resistance excluded from the log-log plot.")

            for ax, rows in ((ax_lin, order), (ax_log, order_log)):
                ax.plot(average_cycle.loc[rows, "Force"],
                        average_cycle.loc[rows, Y_COL],
                        "-o", markersize=4, color=color, label=label)

        ax_lin.set_title("Average Resistance vs Force - comparison")
        ax_lin.grid(True)

        ax_log.set_xscale("log")
        ax_log.set_yscale("log")
        ax_log.set_title("Average Resistance vs Force - comparison (log-log)")
        ax_log.grid(True, which="both")

        for fig, ax in ((fig_lin, ax_lin), (fig_log, ax_log)):
            ax.set_xlabel("Force (N)")
            ax.set_ylabel("Resistance (kOhm)")
            ax.legend()
            fig.tight_layout()

        plt.show()
