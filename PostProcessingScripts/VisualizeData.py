import os
import logging
import pickle

import pandas as pd
import matplotlib.pyplot as plt
import tkinter as tk
from tkinter import filedialog
from utils.ImportantFunctions import merge_DAQ_data, synchronize_dataframes
# %% --------------------------------------------------------------------------
# INITIAL CONFIGURATION
# -----------------------------------------------------------------------------

logging.basicConfig(level=logging.ERROR,
                    format="%(levelname)s: %(message)s"
)

REQ_LEVEL = 25
logging.addLevelName(REQ_LEVEL, "REQ")

def req(self, message, *args, **kwargs):
    if self.isEnabledFor(REQ_LEVEL):
        self._log(REQ_LEVEL, message, args, **kwargs)

logging.Logger.req = req
logger0 = logging.getLogger(__name__)

# Set to False to hide the dashed vertical lines that separate cycles
SHOW_CYCLE_LINES = True

if __name__ == "__main__":
    logger0.setLevel(logging.INFO)

    debug = False
    if debug:
        ExpPath = r""
    else:
        logger0.req('Please select the data files to load.')
        root = tk.Tk()
        root.withdraw()
        root.lift()
        root.attributes('-topmost', True)
        ExpPath = filedialog.askopenfilename(title="Select Experiment folder")

    if ExpPath:
        ExpPath = os.path.normpath(ExpPath)
        # dfData_all = pd.read_pickle(ExpPath)

        with open(ExpPath, 'rb') as f:
            Cycles_list = pickle.load(f)

        dfData_all = pd.concat(Cycles_list, ignore_index=True)

        if dfData_all is not None:
            plt.figure(figsize=(12, 6))

            # Plot Position vs Time
            plt.subplot(4, 1, 1)
            plt.plot(dfData_all['Time'], dfData_all['Position'],
                     label='Position', color='blue')
            plt.xlabel('Time (s)')
            plt.ylabel('Position (mm)')
            plt.title('Position vs Time')
            plt.grid(True)
            plt.legend()

            # Plot Voltage vs Time
            plt.subplot(4, 1, 2)
            plt.plot(dfData_all['Time'], dfData_all['Voltage'],
                     label='Voltage', color='red')
            plt.xlabel('Time (s)')
            plt.ylabel('Voltage (V)')
            plt.title('Voltage vs Time')
            plt.grid(True)
            plt.legend()

            # Plot Measured Force vs Time
            plt.subplot(4, 1, 3)
            plt.plot(dfData_all['Time'], dfData_all['Force'],
                     label='Force', color='green')
            plt.xlabel('Time (s)')
            plt.ylabel('Force (N)')
            plt.title('Force vs Time')
            plt.grid(True)
            plt.legend()

            # Plot Signal vs Time
            plt.subplot(4, 1, 4)
            plt.plot(dfData_all['Time'], dfData_all['Bool2'],
                     label='Force', color='green')
            plt.xlabel('Time (s)')
            plt.ylabel('Force (N)')
            plt.title('Force vs Time')
            plt.grid(True)
            plt.legend()

            if SHOW_CYCLE_LINES:
                cycle_starts = [cycle['Time'].iloc[0] for cycle in Cycles_list
                                if len(cycle) > 0]
                for ax in plt.gcf().axes:
                    for t in cycle_starts:
                        ax.axvline(x=t, color='gray', linestyle='--',
                                   linewidth=0.8, alpha=0.7)

            plt.tight_layout()
            plt.show()

    else:
        logger0.info('No files were selected. Operation canceled.')