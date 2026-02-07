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
Get-Content .\sql\01_create_tables.sql | mysql -u root -p fda_shortage_db;"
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


### Step 2: Install Python Dependencies
```bash
pip install -r requirements.txt
```

This installs: pandas, requests, mysql-connector-python, sqlalchemy, streamlit

---

## Pipeline Execution (Sequential Order)

### **Phase 1: Download Raw Data**
```bash
python scripts/download_data.py
```

**What it does:**
- Downloads FDA NDC database (~119MB)
- Downloads FDA Drug Shortages dataset (~2MB)
- Saves raw JSON files to `data/` folder

**Expected output:**
- `data/drug-ndc-0001-of-0001.json`
- `data/drug_shortages_raw.json`

---

### **Phase 2: Process and Clean Data**
```bash
python scripts/process_data.py
```

**What it does:**
- Reads raw JSON files
- Normalizes nested structures
- Creates clean CSV tables

**Expected output:**
- `data/ndc_core.csv` (core drug products)
- `data/ndc_packaging.csv` (packaging information)
- `data/drug_shortages_core.csv` (shortage data)
- `data/shortage_contacts.csv` (contact information)

---

### **Phase 3: Create MySQL Database**

Open **MySQL Workbench** and run:
```bash
sql/01_create_tables.sql
```

**What it does:**
- Creates database: `fda_shortage_db`
- Creates 4 tables: raw_ndc, raw_ndc_packaging, raw_drug_shortages, shortage_contacts

**Expected output:**
- Database and empty tables created in MySQL

---

### **Phase 4: Load Data into MySQL**

**IMPORTANT:** Before running, update database credentials in `scripts/load_to_mysql.py`:
```python
DB_USER = 'root'              # Your MySQL username
DB_PASSWORD = 'your_password' # Your MySQL password
```

Then run:
```bash
python scripts/load_to_mysql.py
```

**What it does:**
- Connects to MySQL database
- Loads CSV files into corresponding tables
- Verifies row counts

**Expected output:**
- All 4 tables populated with data
- Verification report showing row counts

---

### **Phase 5: Run SQL Transformations**

Open **MySQL Workbench** and run:
```bash
sql/02_transformations.sql
```

**What it does:**
- Joins shortage data with NDC data (required SQL transformation)
- Creates enriched table: `shortages_with_ndc`
- Creates 4 analysis views for dashboard queries

**Expected output:**
- New table: `shortages_with_ndc`
- 4 views: current_package_shortages, multi_package_shortages, manufacturer_risk_analysis, current_manufacturer_risk

---

### **Phase 6: Run Analysis Queries**

Open **MySQL Workbench** and run:
```bash
sql/03_analysis_queries.sql
```

**What it does:**
- Executes 10 analytical queries
- Demonstrates insights only possible through joined data

**Expected output:**
- Query results showing manufacturer risk, shortage trends, etc.

---

## Verification Checklist

After completing all phases, verify:

- [ ] `data/` folder contains 4 CSV files
- [ ] MySQL database `fda_shortage_db` exists
- [ ] 4 raw tables contain data (check row counts)
- [ ] `shortages_with_ndc` table exists and has data
- [ ] 4 analysis views exist
- [ ] Analysis queries return results

---

## Data Sources

- **FDA NDC Database:** https://open.fda.gov/apis/drug/ndc/
- **FDA Drug Shortages:** https://open.fda.gov/apis/drug/drugshortages/

See `data/DATA_SOURCE.md` for detailed documentation.

---

## License

Final project for ADS-507 at University of San Diego
