#this script will run full FDA ETL pipeline using Github Actions
#The order follwed for ETL steps is
#dowload data
#process data
#load to MYSQL

# Run full FDA ETL pipeline (download -> process -> load -> transform)
# Used by GitHub Actions for one-click execution

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def run(cmd: str) -> None:
    print(f"Running: {cmd}")
    subprocess.run(cmd, shell=True, check=True)


def main() -> None:
    try:
        Path("monitoring/reports").mkdir(parents=True, exist_ok=True)

        # 1) Download
        run("python scripts/download_data.py")

        # 2) Process
        run("python scripts/process_data.py")

        # 3) Load to MySQL
        run("python scripts/load_to_mysql.py")

        # 4) Transformations (SQL)
        db_host = os.environ["DB_HOST"]
        db_port = os.environ["DB_PORT"]
        db_user = os.environ["DB_USER"]
        db_pass = os.environ["DB_PASSWORD"]
        db_name = os.environ["DB_NAME"]

        run(
            f"mysql -h {db_host} -P {db_port} -u {db_user} -p{db_pass} {db_name} < sql/02_transformations.sql"
        )

        print("ETL pipeline completed successfully.")

    except subprocess.CalledProcessError as e:
        print("ETL pipeline failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
