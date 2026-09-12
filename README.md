
# **FDA Drug Shortage Analysis Pipeline**


![FDA Drug Shortage Dashboard](dashboard/FDA.gif)




FDA Drug Shortage Analysis Pipeline to integrate fragmented regulatory datasets and enable manufacturer risk monitoring.

---

# 1. Project Overview

This project builds an end-to-end ETL/ELT pipeline that integrates FDA National Drug Code (NDC) data with FDA Drug Shortage data. The goal is to transform fragmented regulatory datasets into a structured MySQL database and provide analytical views and a dashboard for monitoring active shortages and manufacturer risk.

---

# 2. Business Problem

The FDA publishes drug product data and shortage data separately, making it difficult to assess shortage impact at the manufacturer, package, or product level. Without integration, healthcare supply chain teams and analysts lack visibility into which drug categories and manufacturers are most vulnerable to shortages.

---

# 3. Project Objectives

* Integrate FDA NDC and Drug Shortage datasets
* Build a reproducible ETL/ELT pipeline using Python and MySQL
* Create SQL-based analytical views for manufacturer risk analysis
* Develop a dashboard for interactive shortage monitoring

---

# 4. Dataset Description

| Feature             | Description                        |
| ------------------- | ---------------------------------- |
| product_ndc         | Unique drug product identifier     |
| package_ndc         | Unique packaging identifier        |
| labeler_name        | Manufacturer name                  |
| dosage_form         | Tablet, injection, etc.            |
| route               | Route of administration            |
| status              | Shortage status (Current/Resolved) |
| shortage_start_date | Shortage start date                |

Dataset details:

* Source: openFDA API
* Records: ~128,999 products, 254,093 packages, 1,740 shortages
* Type: Semi-structured JSON transformed into structured relational tables
* Update Frequency: Daily

- **FDA NDC Database:** https://open.fda.gov/apis/drug/ndc/
- **FDA Drug Shortages:** https://open.fda.gov/apis/drug/drugshortages/

---

# 5. Methodology
<img width="907" height="506" alt="image" src="https://github.com/user-attachments/assets/ee1b792c-fef3-4e54-82ff-2bcb7f5952b3" />

<img width="938" height="528" alt="image" src="https://github.com/user-attachments/assets/ab030555-aad1-4261-8e12-b9a03175f7a0" />


### 1. Data Extraction

Downloaded JSON datasets from openFDA API.

### 2. Data Cleaning

* Standardized date formats
* Normalized fields
* Handled missing NDC references

### 3. Data Transformation

* Parsed JSON into CSV files
* Loaded data into normalized MySQL tables
* Performed SQL joins and aggregations

### 4. Analytical Layer

Created views such as:

* manufacturer_risk_analysis
* current_package_shortages
* current_manufacturer_risk

### 5. Monitoring

* Validated row counts
* Measured join coverage (~90%)
* Generated monitoring reports

### 6. Visualization

Built a Streamlit dashboard for real-time filtering and reporting.

---

# 6. Tools and Technologies

* Python (pandas, requests)
* MySQL
* SQL (joins, aggregations, views)
* Streamlit
* GitHub & GitHub Actions (CI/CD)
* Ruff (linting)
* Playwright

---

# 7. Results

* Successfully linked ~90% of shortage records to product metadata
* Identified manufacturers with highest shortage exposure
* Detected high-risk package types (e.g., injectables, vials)
* Centralized fragmented FDA datasets into a unified analytical database

---

# 8. Business Impact

The system enables:

* Improved visibility into manufacturer shortage risk
* Faster identification of vulnerable drug categories
* Reduced manual data merging effort
* Enhanced operational monitoring for healthcare supply chain teams



---

# 9. Future Improvements

* Implement incremental loading
* Add automated alerting (Slack/email)
* Introduce unit testing
* Schedule daily automated runs
* Migrate to cloud-managed database for scalability

---
# Repository Structure
![Repository Structure](docs/repo_structure.png)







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

## 6) Run monitoring checks 

```powershell
python .\monitoring\run_monitoring.py

```

**Expected result:** Running this script generates monitoring reports and saves them to the `monitoring/reports/` folder.

  
 `monitoring/reports/monitoring_report.txt`

---

## 7) Run the Streamlit dashboard (local)

### Set DB environment variables (PowerShell)

```powershell
$env:DB_USER="root"
$env:DB_PASSWORD="**YOUR_MYSQL_PASSWORD**"
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="3306"
$env:DB_NAME="fda_shortage_db"
```

### Start the dashboard

```powershell
python -m streamlit run dashboard/app.py

```
---

# **Automated Pipeline Execution and Monitoring via GitHub Actions**

 This project uses GitHub Actions to run the full ETL pipeline and generate monitoring reports automatically.

### Step 1: Trigger the Pipeline
- Go to the GitHub repository
- Click the Actions tab [![Run Pipeline](https://img.shields.io/badge/GitHub%20Actions-Run%20Pipeline-blue)](https://github.com/SheshmaJ/FDA-Drug-Shortage-Analysis-ETL-Pipeline/actions/workflows/pipeline_monitoring.yml)
- Select **Pipeline Monitoring**
- Click **Run workflow**
- Keep all default options and click **Run workflow**

  This triggers raw data ingestion, data processing, loading into MySQL, SQL transformation and monitoring checks in one click.

  ### Step 2: View Monitoring Results and Download Monitoring Artifacts

  After the automated pipeline completes, monitoring outputs are provided as GitHub Actions artifacts.
  
- Open the latest **Pipeline Monitoring** workflow 
- Navigate to the **Summary**
- Scroll down to the **Artifacts section** in the workflow summary
- Download the **pipeline-artifact** report
- Extract the ZIP file locally

  Included files:
  monitoring_report.md -monitoring summary
  monitoring_report.txt – plain text report
  pipeline.log – execution logs
  streamlit_dashboard.png – dashboard screenshot
  
  




See `data/DATA_SOURCE.md` for detailed documentation.

---

## License

Final project for ADS-507 at University of San Diego
