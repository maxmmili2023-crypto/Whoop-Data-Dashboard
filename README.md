# WHOOP Health & Performance Dashboard

A Streamlit dashboard for exploring personal WHOOP health and performance data.

## Required Packages
- python (installed on terminal)
- streamlit
- pandas
- numpy
- plotly
- anthropic (only needed for the "Ask Your Data" chatbot tab)

## Setup

1. Get the code onto your computer. Two options:

   **With git installed:**
   ```bash
   git clone https://github.com/maxmmili2023-crypto/Whoop-Data-Dashboard.git
   cd Whoop-Data-Dashboard
   ```

   **Without git (download as ZIP):**
   - Go to the GitHub page, click the green **Code** button, then **Download ZIP**.
   - Unzip it (Mac: double-click the ZIP. Windows: right-click it → **Extract All**).
   - Open the extracted folder in your terminal:
     - **Mac:** right-click the folder → **New Terminal at Folder** (or open Terminal and `cd` into it).
     - **Windows:** open the folder in File Explorer, right-click inside it → **Open in Terminal**.

2. Create a virtual environment and install dependencies (skip this step if
   you already have a working environment).

   **Mac / Linux:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install streamlit pandas plotly numpy anthropic
   ```

   **Windows (Command Prompt or PowerShell):** (OPEN POWERSHELL IN PROJECT FOLDER: RIGHT CLICK IN FOLDER AND SELECT OPEN IN TERMINAL)
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   pip install streamlit pandas plotly numpy anthropic
   ```

   **Issue: When activating the Python virtual enviroment in PowerShell, Windows may display this error:** Activate.ps1 cannot be loaded because running scripts is disabled on this system. PSSecurityExecmption: UnathorizedAccess
      **Recommended solution:**
      ```bash
      Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
      .\.venv\Scripts\Activate.ps1
      pip install streamlit pandas plotly numpy anthropic
      ```

3. (Optional) To use the "Ask Your Data" chatbot tab, set an Anthropic API
   key as an environment variable before running the app. Without it, that
   tab just shows setup instructions and the rest of the dashboard works
   normally.

   **Mac / Linux:**
   ```bash
   export ANTHROPIC_API_KEY="your-key-here"
   ```

   **Windows (PowerShell):**
   ```bash
   $env:ANTHROPIC_API_KEY="your-key-here"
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

- `app.py` — the Streamlit dashboard (6 sections: Overview, Historical
  Trends, Custom Chart Builder, Metric Comparison, Data Explorer, Ask Your Data)
- `data_loader.py` — loads, cleans, and merges the WHOOP CSVs
- `data/` — the WHOOP export data (included in the repo)
