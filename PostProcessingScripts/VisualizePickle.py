import logging
import os
import tkinter as tk
from tkinter import filedialog

import matplotlib.pyplot as plt
import pandas as pd


logger = logging.getLogger(__name__)


def load_dataframes(pickle_path):
    """Load a DataFrame or a list of cycle DataFrames from a pickle file."""
    data = pd.read_pickle(pickle_path)

    if isinstance(data, pd.DataFrame):
        dataframes = [data]
    elif isinstance(data, list) and all(
            isinstance(frame, pd.DataFrame) for frame in data):
        dataframes = data
    else:
        raise TypeError(
            "The selected pickle file must contain a pandas DataFrame "
            "or a list of pandas DataFrames."
        )

    if not dataframes:
        raise ValueError("The selected pickle file contains no data.")
    if any("Time (s)" not in frame.columns for frame in dataframes):
        raise ValueError("Every DataFrame must contain a 'Time (s)' column.")

    return dataframes


def plot_dataframes(dataframes):
    """Plot every data column against Time on a single set of axes."""
    columns = [
        column for column in dataframes[0].columns
        if column != "Time"
    ]
    if not columns:
        raise ValueError("No data columns were found to plot.")

    fig, ax = plt.subplots(figsize=(12, 8))
    for column in columns:
        label_added = False
        for frame in dataframes:
            if column not in frame.columns:
                continue
            ax.plot(
                frame["Time (s)"],
                frame[column],
                label=column if not label_added else None,
            )
            label_added = True

    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Value")
    ax.set_title("All Columns vs Time")
    ax.grid(True)
    ax.legend()
    fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    pickle_path = filedialog.askopenfilename(
        title="Select a pickle file",
        filetypes=[
            ("Pickle files", "*.pkl *.pickle"),
            ("All files", "*.*"),
        ],
    )
    root.destroy()

    if pickle_path:
        dataframes = load_dataframes(os.path.normpath(pickle_path))
        plot_dataframes(dataframes)
    else:
        logger.info("No file was selected. Operation canceled.")
