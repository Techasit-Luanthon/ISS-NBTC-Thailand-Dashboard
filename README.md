# ISS + NBTC Public Information Dashboard

A Python + Streamlit educational dashboard that:
- Displays the publicly available ISS latitude, longitude, altitude, and orbital speed.
- Displays quarterly fixed-broadband penetration per household from the official NBTC public data API.
- Accepts and validates a CSV dataset intended for public use.
- Locally displays open GitHub Advanced Security findings for this repository when a GitHub token is configured.

**Important:** This is not an official NASA or NBTC application. The NBTC panel uses public quarterly data, not a real-time feed, and does not connect to NBTC internal systems. The included `data/nbtc_sample.csv` is illustrative only and is not shown as official statistics.

The GitHub security panel is not affiliated with Maybank and does not monitor Maybank systems. GitHub Advanced Security findings are not proof of an active cyberattack. The panel checks the current repository while the local dashboard is open; it does not deploy to a hosted service.

## Requirements
- Windows 10/11 (64-bit recommended)
- Python 3.10 or newer
- Visual Studio Community 2026 with the Python development workload
- Internet access for the ISS and NBTC public APIs

## Open in Visual Studio Community 2026
1. Extract the ZIP file.
2. Open Visual Studio Community 2026.
3. Select **Open a local folder** and choose the extracted `ISS-NBTC-Dashboard` folder.
4. Install the **Python development** workload through Visual Studio Installer if Python tools are unavailable.
5. Open a terminal in the project folder (View > Terminal, if available).

## Create environment and install packages

In PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks environment activation, use Command Prompt:

```bat
.venv\Scripts\activate.bat
```

## Run

```powershell
streamlit run app.py
```

Open the local address shown in the terminal, usually `http://localhost:8501`.

## View GitHub Advanced Security findings locally

Set `GITHUB_TOKEN` in the local process environment before starting Streamlit. The token needs read access to code scanning alerts, secret scanning alerts, and Dependabot alerts for `Techasit-Luanthon/ISS-NBTC-Thailand-Dashboard`. Do not commit the token or put it in browser-side code. The panel checks every 60 seconds while the page is open and shows any unavailable alert categories explicitly; a missing category may mean that the feature is not enabled or the token lacks permission.

For example, configure the environment variable using your local secret-management method, then run `streamlit run app.py`. Without a token, the rest of the dashboard remains available and the security panel explains how to enable it.

## Project structure

```text
ISS-NBTC-Dashboard/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── modules/
│   ├── __init__.py
│   ├── iss_monitor.py
│   └── nbtc_data.py
├── data/
│   └── nbtc_sample.csv
└── assets/
```

## Use an NBTC public dataset
The NBTC panel retrieves the fixed-broadband penetration per household series directly from the NBTC CKAN datastore API. The dataset reports quarterly `YEAR`, `QUARTER`, and `VALUE` records; the dashboard displays the latest available quarter and the retrieval time. Data is cached for up to one hour, so it is not real-time.

Source resource: [NBTC fixed-broadband dataset API](https://datacatalog.nbtc.go.th/api/3/action/datastore_search?resource_id=8b5a1cad-acb1-41d7-b440-197baa7fc8ad&limit=1000).

The CSV upload remains a separate validation and download workflow. It requires these columns:

`date,topic,value,unit,source_url`

Check the dataset's publication date, licence, definitions, and methodology before reusing data. Do not describe sample, estimated, or unverified data as official.

## Upload to GitHub

Create an empty repository on GitHub. In the project folder, run:

```powershell
git init
git add .
git commit -m "Initial ISS NBTC public dashboard"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Replace the remote URL with your own repository URL.

## Data sources
- ISS position API: https://api.wheretheiss.at/v1/satellites/25544
- NBTC fixed-broadband penetration per household dataset: https://datacatalog.nbtc.go.th/api/3/action/datastore_search?resource_id=8b5a1cad-acb1-41d7-b440-197baa7fc8ad&limit=1000
- NBTC public data catalog: https://datacatalog.nbtc.go.th/
- NBTC official website: https://www.nbtc.go.th/
