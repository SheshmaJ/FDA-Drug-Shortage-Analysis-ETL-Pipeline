# ADS-507 Final Team Project
## FDA Drug Shortage Analysis Pipeline

### Team Members
- Mark Villanueva
- Nancy Walker
- Sheshma Jaganathan

---
## Run the pipeline (one click)

[![Run Pipeline](https://img.shields.io/badge/GitHub%20Actions-Run%20Pipeline-blue)](https://github.com/SheshmaJ/test123/actions/workflows/pipeline_monitoring.yml)

[![Run Pipeline](https://img.shields.io/badge/GitHub%20Actions-Run%20Pipeline-blue)](https://github.com/ngwalker93/ADS-507-Final-Team-Project/actions/workflows/pipeline_monitoring.yml)

[View Dashboard Screenshot](https://github.com/SheshmaJ/test123/actions/workflows/pipeline_monitoring.yml)

[View Dashboard Screenshot](https://github.com/ngwalker93/ADS-507-Final-Team-Project/actions/workflows/pipeline_monitoring.yml)


## Project Overview

This project builds a MySQL-based data pipeline that combines two FDA datasets (National Drug Code database and Drug Shortages) to enable enriched analysis. By joining these datasets, we can answer questions that aren't possible with either dataset alone, such as:
- Which manufacturers have the highest shortage risk?
- Do branded drugs have longer shortage durations than generics?
- Which package types are most vulnerable to shortages?

---

## Repository Structure
```
ADS-507-Final-Team-Project/
├── data/                      # Local data storage (not committed to GitHub)
│   └── DATA_SOURCE.md         # Data source documentation
├── docs/                      # Documentation and diagrams
├── scripts/                   # Python automation scripts
│   ├── download_data.py       # Downloads FDA datasets
│   ├── process_data.py        # Cleans and processes data
│   └── load_to_mysql.py       # Loads data into MySQL
├── sql/                       # SQL scripts
│   ├── 01_create_tables.sql   # Creates database structure
│   ├── 02_transformations.sql # Joins datasets (required SQL transformation)
│   └── 03_analysis_queries.sql# Analytical queries
├── .gitignore                 # Prevents committing large files
└── requirements.txt           # Python dependencies
```

---
[![Run Pipeline](...)](pipeline_monitoring.yml)


## Prerequisites

Before running the pipeline, ensure you have:

1. **Python 3.8+** installed
   - Check: `python --version`
   - Download: https://www.python.org/downloads/

2. **MySQL Server** installed and running
   - MySQL Workbench (recommended for running SQL scripts)
   - Download: https://dev.mysql.com/downloads/

3. **Git** (for cloning repository)
   - Download: https://git-scm.com/downloads

---

## Setup Instructions

### Step 1: Clone the Repository
```bash
git clone https://github.com/ngwalker93/ADS-507-Final-Team-Project.git
cd ADS-507-Final-Team-Project
```


## 1) Create and activate a virtual environment

### Create venv
```powershell
python -m venv .venv
````

### Activate venv (PowerShell)

> If activation is blocked, run the ExecutionPolicy command first.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

---

## 2) Install Python dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```
### 3)Create the MySQL Database
```powershell
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS fda_shortage_db;"
```
## 3) Create database tables

```powershell
Get-Content .\sql\01_create_tables.sql | mysql -u root -p fda_shortage_db;"
```


**Expected result:** Tables created (example)

* `raw_ndc`
* `raw_ndc_packaging`
* `raw_drug_shortages`
* `shortage_contacts`
* (and any additional raw tables you defined)



## 4) Run the pipeline (in order)

### Phase 1: Download raw FDA data

```powershell
python .\scripts\download_data.py

```

**Expected files (examples):**

* `data/drug-ndc-0001-of-0001.json`
* `data/drug_shortages_raw.json`

### Phase 2: Process and clean data (creates CSVs)

```powershell
python .\scripts\process_data.py

```

**Expected output CSVs:**

* `data/ndc_core.csv`
* `data/ndc_packaging.csv`
* `data/drug_shortages_core.csv`
* `data/shortage_contacts.csv`

### Phase 3: Load CSVs into MySQL

```powershell
python scripts/load_to_mysql.py
```

**Expected result:** rows inserted into raw tables and row-count checks printed.

### Phase 4: Run SQL transformations (creates enriched table/views)

```powershell
Get-Content .\sql\02_transformations.sql | mysql -u root -p fda_shortage_db

```

**Expected result:** `shortages_with_ndc` table and views like:

* `current_package_shortages`
* `multi_package_shortages`
* `manufacturer_risk_analysis`
* `current_manufacturer_risk`

---

## 6) Run monitoring checks (optional but recommended)

```powershell
python .\monitoring\run_monitoring.py

```

**Expected result:** a report file created (example):

* `monitoring/reports/monitoring_report.txt`

---

## 7) Run the Streamlit dashboard (local)

### Set DB environment variables (PowerShell)

```powershell
$env:DB_USER="root"
$env:DB_PASSWORD="YOUR_MYSQL_PASSWORD"
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="3306"
$env:DB_NAME="fda_shortage_db"
```

### Start the dashboard

```powershell
python -m streamlit run dashboard/app.py

```



---

## Common fixes

### A) “running scripts is disabled” (PowerShell)

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### B) Confirm you’re using the venv Python
````md
# Local Pipeline Execution Guide (Windows / PowerShell)

This guide shows how to run the FDA pipeline **locally** from your terminal using **PowerShell**.

---

## 1) Create and activate a virtual environment

### Create venv
```powershell
python -m venv .venv
````

### Activate venv (PowerShell)

> If activation is blocked, run the ExecutionPolicy command first.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

---

## 2) Install Python dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Quick check (optional)

```powershell
python -c "import pandas, sqlalchemy; print('deps ok')"
```

---

## 3) Create the MySQL database

```powershell
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS fda_shortage_db;"
```

---

## 4) Create schema tables

```powershell
mysql -u root -p fda_shortage_db < sql/01_create_tables.sql
```

**Expected result:** Tables created (example)

* `raw_ndc`
* `raw_ndc_packaging`
* `raw_drug_shortages`
* `shortage_contacts`
* (and any additional raw tables you defined)

---

## 5) Run the pipeline (in order)

### Phase 1: Download raw FDA data

```powershell
python scripts/download_data.py
```

**Expected files (examples):**

* `data/drug-ndc-0001-of-0001.json`
* `data/drug_shortages_raw.json`

### Phase 2: Process and clean data (creates CSVs)

```powershell
python scripts/process_data.py
```

**Expected output CSVs:**

* `data/ndc_core.csv`
* `data/ndc_packaging.csv`
* `data/drug_shortages_core.csv`
* `data/shortage_contacts.csv`

### Phase 3: Load CSVs into MySQL

```powershell
python scripts/load_to_mysql.py
```

**Expected result:** rows inserted into raw tables + row-count checks printed.

### Phase 4: Run SQL transformations (creates enriched table/views)

```powershell
mysql -u root -p fda_shortage_db < sql/02_transformations.sql
```

**Expected result:** `shortages_with_ndc` table + views like:

* `current_package_shortages`
* `multi_package_shortages`
* `manufacturer_risk_analysis`
* `current_manufacturer_risk`

---

## 6) Run monitoring checks (optional but recommended)

```powershell
python monitoring/run_monitoring.py
```

**Expected result:** a report file created (example):

* `monitoring/reports/monitoring_report.txt`

---

## 7) Run the Streamlit dashboard (local)

### Set DB environment variables (PowerShell)

```powershell
$env:DB_USER="root"
$env:DB_PASSWORD="YOUR_MYSQL_PASSWORD"
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="3306"
$env:DB_NAME="fda_shortage_db"
```

### Start the dashboard

```powershell
python -m streamlit run dashboard/app.py
```

> If you get: `streamlit is not recognized`, it usually means:
>
> * Streamlit is not installed in your venv, or
> * Your venv is not activated.
>
> Fix:

```powershell
python -m pip install streamlit
python -m streamlit --version
```

---

## Common fixes

### A) “running scripts is disabled” (PowerShell)

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### B) Confirm you’re using the venv Python

```powershell
where python
python --version
```

### C) Confirm MySQL is reachable

```powershell
mysql -u root -p -e "SELECT VERSION();"
```

```
```

```powershell
where python
python --version
```

### C) Confirm MySQL is reachable

```powershell
mysql -u root -p -e "SELECT VERSION();"
```

```
```

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

---

## 2) Install Python dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Quick check (optional)

```powershell
python -c "import pandas, sqlalchemy; print('deps ok')"
```

---

## 3) Create the MySQL database

```powershell
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS fda_shortage_db;"
```

---

## 4) Create schema tables

```powershell
mysql -u root -p fda_shortage_db < sql/01_create_tables.sql
```

**Expected result:** Tables created (example)

* `raw_ndc`
* `raw_ndc_packaging`
* `raw_drug_shortages`
* `shortage_contacts`
* (and any additional raw tables you defined)

---

## 5) Run the pipeline (in order)

### Phase 1: Download raw FDA data

```powershell
python scripts/download_data.py
```

**Expected files (examples):**

* `data/drug-ndc-0001-of-0001.json`
* `data/drug_shortages_raw.json`

### Phase 2: Process and clean data (creates CSVs)

```powershell
python scripts/process_data.py
```

**Expected output CSVs:**

* `data/ndc_core.csv`
* `data/ndc_packaging.csv`
* `data/drug_shortages_core.csv`
* `data/shortage_contacts.csv`

### Phase 3: Load CSVs into MySQL

```powershell
python scripts/load_to_mysql.py
```

**Expected result:** rows inserted into raw tables + row-count checks printed.

### Phase 4: Run SQL transformations (creates enriched table/views)

```powershell
mysql -u root -p fda_shortage_db < sql/02_transformations.sql
```

**Expected result:** `shortages_with_ndc` table + views like:

* `current_package_shortages`
* `multi_package_shortages`
* `manufacturer_risk_analysis`
* `current_manufacturer_risk`

---

## 6) Run monitoring checks (optional but recommended)

```powershell
python monitoring/run_monitoring.py
```

**Expected result:** a report file created (example):

* `monitoring/reports/monitoring_report.txt`

---

## 7) Run the Streamlit dashboard (local)

### Set DB environment variables (PowerShell)

```powershell
$env:DB_USER="root"
$env:DB_PASSWORD="YOUR_MYSQL_PASSWORD"
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="3306"
$env:DB_NAME="fda_shortage_db"
```

### Start the dashboard

```powershell
python -m streamlit run dashboard/app.py
```




---

## Data Sources

- **FDA NDC Database:** https://open.fda.gov/apis/drug/ndc/
- **FDA Drug Shortages:** https://open.fda.gov/apis/drug/drugshortages/

See `data/DATA_SOURCE.md` for detailed documentation.

---

## License

Final project for ADS-507 at University of San Diego
