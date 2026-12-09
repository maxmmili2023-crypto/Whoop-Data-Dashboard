# WHOOP Health & Performance Dashboard

A Streamlit dashboard for exploring personal WHOOP health and performance data.

## Required Packages
- python (installed on terminal)
- streamlit
- pandas
- numpy
- plotly

## Setup

1. Make sure your WHOOP CSV export files are in the `data/` folder:
   `physiological_cycles.csv`, `sleeps.csv`, `workouts.csv`, `journal_entries.csv`

2. Open the porject folder in the computer terminal

3. Create a virtual environment and install dependencies (skip this step if
   you already have a working environment).

   **Mac / Linux:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install streamlit pandas plotly numpy
   ```

   **Windows (Command Prompt or PowerShell):** (OPEN POWERSHELL IN PROJECT FOLDER: RIGHT CLICK IN FOLDER AND SELECT OPEN IN TERMINAL)
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   pip install streamlit pandas plotly numpy
   ```

   **Issue: When activating the Python virtual enviroment in PowerShell, Windows may display this error:** Activate.ps1 cannot be loaded because running scripts is disabled on this system. PSSecurityExecmption: UnathorizedAccess
      **Recommended solution:**
      ```bash
      Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
      .\.venv\Scripts\Activate.ps1
      pip install streamlit pandas plotly numpy
      ```

## Running the app

**Mac / Linux:**
```bash
source .venv/bin/activate
streamlit run app.py
```

**Windows:**
```bash
.venv\Scripts\activate #skip if resolved with issue above
streamlit run app.py
```

Your browser will open automatically to `http://localhost:8501` with the
dashboard. Stop the server with `Ctrl+C` in the terminal when you're done.

## Project files

- `app.py` — the Streamlit dashboard (5 sections: Overview, Historical
  Trends, Custom Chart Builder, Metric Comparison, Data Explorer)
- `data_loader.py` — loads, cleans, and merges the WHOOP CSVs
- `data/` — your raw WHOOP export (not modified by the app)



## Running on my personal laptop: FILE PATH (MAC)
- Open blank terminal, open folder in terminal:
```bash
cd "/Users/maxmilian/Library/CloudStorage/OneDrive-american.edu/CSC-124/Final Project"
```
- Create enviroment and run:
```bash
source .venv/bin/activate
streamlit run app.py
```
