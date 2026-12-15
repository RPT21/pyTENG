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


if __name__ == "__main__":
    logger.setLevel(logging.INFO)
    logger.info("Please select the Cycles_list.pkl file to load.")

    root = tk.Tk()
    root.withdraw()
    root.lift()
    root.attributes("-topmost", True)
    cycles_path = filedialog.askopenfilename(
        title="Select Cycles_list.pkl",
        filetypes=[("Pickle files", "*.pkl"), ("All files", "*.*")]
    )

    if cycles_path:
        cycles_path = os.path.normpath(cycles_path)
        with open(cycles_path, "rb") as file:
            cycles_list = pickle.load(file)

        if not cycles_list:
            raise ValueError("The selected cycles list is empty.")

        # Merge the resistance (voltage divider) into every cycle
        for cycle in cycles_list:
            # resistance = R_FIXED * cycle["Voltage"] / (VIN - cycle["Voltage"]) # Rx GND
            resistance = R_FIXED * (VIN - cycle["Voltage"]) / cycle["Voltage"]  # Rx VCC
            cycle["Resistance"] = resistance.replace([np.inf, -np.inf], np.nan)
            cycle["Resistance_kOhm"] = cycle["Resistance"] / 1000

        # Reduce each cycle individually to its mean and its std, using only
        # the second half (in time) of the cycle
        cycle_means = []
        cycle_stds = []
        for cycle in cycles_list:
            t_start = cycle["Time"].iloc[0]
            t_half = t_start + 0.5 * (cycle["Time"].iloc[-1] - t_start)
            window = cycle[cycle["Time"] >= t_half]
            cycle_means.append(window.mean(numeric_only=True).to_frame().T)
            cycle_stds.append(window.std(numeric_only=True).to_frame().T)

        average_cycle = pd.concat(cycle_means, ignore_index=True)
        std_cycle = pd.concat(cycle_stds, ignore_index=True)

        y_col = "Resistance_kOhm"
        valid = average_cycle["Force"].notna() & average_cycle[y_col].notna()
        order = average_cycle.loc[valid, "Force"].sort_values().index

        # Logarithmic fit: R = a * ln(Force) + b (requires Force > 0)
        fit_mask = valid & (average_cycle["Force"] > 0)
        force_fit = average_cycle.loc[fit_mask, "Force"].to_numpy()
        y_fit = average_cycle.loc[fit_mask, y_col].to_numpy()
        fit_available = len(np.unique(force_fit)) >= 2
        if fit_available:
            a, b = np.polyfit(np.log(force_fit), y_fit, 1)
            y_pred = a * np.log(force_fit) + b
            ss_res = np.sum((y_fit - y_pred) ** 2)
            ss_tot = np.sum((y_fit - y_fit.mean()) ** 2)
            r2 = 1 - ss_res / ss_tot if ss_tot > 0 else np.nan
            logger.info(f"Log fit: R = {a:.4g} * ln(F) + {b:.4g} kOhm  (R² = {r2:.4f})")
            force_curve = np.linspace(force_fit.min(), force_fit.max(), 200)
            y_curve = a * np.log(force_curve) + b
            fit_label = f"Log fit: R = {a:.3g}·ln(F) + {b:.3g}  (R² = {r2:.3f})"
        else:
            logger.warning("Not enough points with positive Force for the log fit.")

        # Power-law fit: R = k * F^n, linear in log-log (requires Force > 0 and R > 0)
        pow_mask = fit_mask & (average_cycle[y_col] > 0)
        force_pow = average_cycle.loc[pow_mask, "Force"].to_numpy()
        y_pow = average_cycle.loc[pow_mask, y_col].to_numpy()
        pow_available = len(np.unique(force_pow)) >= 2
        if pow_available:
            n_exp, ln_k = np.polyfit(np.log(force_pow), np.log(y_pow), 1)
            k = np.exp(ln_k)
            y_pow_pred = k * force_pow ** n_exp
            ss_res = np.sum((y_pow - y_pow_pred) ** 2)
            ss_tot = np.sum((y_pow - y_pow.mean()) ** 2)
            r2_pow = 1 - ss_res / ss_tot if ss_tot > 0 else np.nan
            logger.info(f"Power fit: R = {k:.4g} * F^{n_exp:.4g} kOhm  (R² = {r2_pow:.4f})")
            force_pow_curve = np.linspace(force_pow.min(), force_pow.max(), 200)
            y_pow_curve = k * force_pow_curve ** n_exp
            pow_label = f"Power fit: R = {k:.3g}·F^{n_exp:.3g}  (R² = {r2_pow:.3f})"
        else:
            logger.warning("Not enough points with positive Force and Resistance "
                           "for the power-law fit.")

        plt.figure(figsize=(12, 6))
        plt.errorbar(average_cycle.loc[order, "Force"],
                     average_cycle.loc[order, y_col],
                     xerr=std_cycle.loc[order, "Force"],
                     yerr=std_cycle.loc[order, y_col],
                     fmt="-", capsize=3,
                     label="Cycle average", color="purple")
        if fit_available:
            plt.plot(force_curve, y_curve, "--", color="black", label=fit_label)
        if pow_available:
            plt.plot(force_pow_curve, y_pow_curve, "-.", color="tab:orange",
                     label=pow_label)
        plt.xlabel("Force (N)")
        plt.ylabel("Resistance (kOhm)")
        plt.title("Average Resistance vs Force")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()

        # Log-log plot: only points with positive Force and Resistance can be shown
        positive = valid & (average_cycle["Force"] > 0) & (average_cycle[y_col] > 0)
        n_dropped = (~positive).sum()
        if n_dropped:
            logger.warning(f"{n_dropped} cycles with invalid or non-positive Force or "
                           f"Resistance were excluded from the log-log plot.")
        order_log = [idx for idx in order if positive[idx]]

        plt.figure(figsize=(12, 6))
        plt.errorbar(average_cycle.loc[order_log, "Force"],
                     average_cycle.loc[order_log, y_col],
                     xerr=std_cycle.loc[order_log, "Force"],
                     yerr=std_cycle.loc[order_log, y_col],
                     fmt="-", capsize=3,
                     label="Cycle average", color="purple")
        if fit_available:
            curve_positive = y_curve > 0
            plt.plot(force_curve[curve_positive], y_curve[curve_positive],
                     "--", color="black", label=fit_label)
        if pow_available:
            plt.plot(force_pow_curve, y_pow_curve, "-.", color="tab:orange",
                     label=pow_label)
        plt.xscale("log")
        plt.yscale("log")
        plt.xlabel("Force (N)")
        plt.ylabel("Resistance (kOhm)")
        plt.title("Average Resistance vs Force (log-log)")
        plt.grid(True, which="both")
        plt.legend()
        plt.tight_layout()

        plt.show()
    else:
        logger.info("No files were selected. Operation canceled.")
