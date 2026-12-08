# Generate the public FDA drug shortage pipeline monitoring report.

from __future__ import annotations
# libraries
import os
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Directory where monitoring reports will be saved

REPORT_DIR = Path("monitoring/reports")
REPORT_MD = REPORT_DIR / "monitoring_report.md"
REPORT_TXT = REPORT_DIR / "monitoring_report.txt"

# # SQL files executed as part of monitoring
# These cover schema validation, pipeline health, data quality, and analysis

SQL_FILES = [
    "monitoring/schema_snapshot.sql",
    "monitoring/pipeline_health.sql",
    "monitoring/data_quality_checks.sql",
    "sql/03_analysis_queries.sql",
]
# headings for report
FRESHNESS_CHECK = "Check Most Recent Update Date in Dataset"

STATEMENT_TITLES = {
    "schema_snapshot.sql": {
        1: "Check that all main tables were created",
        2: "Show table columns to confirm the database structure",
        3: "Check that all required views exist",
        4: "View definition for current package shortages",
        5: "View definition for products with multiple affected packages",
        6: "View definition for manufacturer-level shortage risk",
        7: "View definition for current manufacturer shortages",
        8: "Table structure for NDC product data (raw_ndc)",
        9: "Table structure for NDC packaging data",
        10: "Table structure for FDA drug shortage data",
        11: "Table structure for joined shortage and NDC data",
    },

    "pipeline_health.sql": {
        1: "Confirm Required Core Tables Exist",
        2: "Confirm required tables exist after the pipeline run",
        3: "Verify Row Counts for Core Tables",
        4: "Validate Shortages Table Contains Data",
        5: FRESHNESS_CHECK,
        6: "Confirm Analytical Views Are Available and Queryable",
    },

    "data_quality_checks.sql": {
        1: "NDC Join Coverage Summary",
        2: "NDC Join Coverage Summary",
        3: "Check for Missing Package NDC Values",
        4: "Check for Missing Company Names",
        5: "Check for Missing Shortage Status Values",
        6: "Check for Duplicate Shortage Records",
        7: "Check for Invalid Initial Posting Dates",
        8: "Check for Invalid Update Dates",
        9: "Summary of Shortages by Status",
        10: "Sample of Unmatched Shortages",
        11: "List Recent Shortages Missing NDC Matches",
    },

    "03_analysis_queries.sql": {
        1: "Top manufacturers by current shortage risk",
        2: "Top manufacturers by current shortage risk",
        3: "Branded vs generic drug shortages",
        4: "Products with multiple affected packages",
        5: "Shortages by product type",
        6: "Shortages by package type",
        7: "Shortages by administration route",
        8: "Overall join coverage summary",
        9: "Marketing category impact analysis",
        10: "Longest active shortages with full product and manufacturer details.",
        11: "Manufacturer shortage rate vs their product portfolio size",
        12: "Confirms that all analysis queries ran successfully",
        13: "Final Validation: All Analysis Queries Executed Successfully",
    },
}



# split sql into executable statements
def split_sql_into_statements(sql_text: str) -> list[str]:
    """
    Split SQL into executable statements.
    - ignores blank lines and comment
    - splits by ';'
    """
    statements: list[str] = []
    buffer: list[str] = []

    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue

        buffer.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(buffer).strip()
            if stmt:
                statements.append(stmt)
            buffer = []

    if buffer:
        stmt = "\n".join(buffer).strip()
        if stmt:
            statements.append(stmt)

    return statements

# converts dataframe into markdown table
def df_to_markdown(df: pd.DataFrame, max_rows: int = 25) -> str:
    if df.empty:
        return "_(no rows returned)_"
    if len(df) > max_rows:
        df = df.head(max_rows).copy()
    return df.to_markdown(index=False)


def safe_sql_preview(stmt: str, max_lines: int = 25) -> str:
    lines = stmt.strip().splitlines()
    return "\n".join(lines[:max_lines])


def run_sql_file(conn, file_path: str) -> tuple[list[str], bool, str]:
    p = Path(file_path)
    lines: list[str] = []
    failed = False
    latest_update = "Unavailable"

    lines.append(f"\n### Results from `{file_path}`")

    if not p.exists():
        lines.append(f"FAIL: Missing file `{file_path}`")
        return lines, True, latest_update

    sql_text = p.read_text(encoding="utf-8")

    # Also support SHOW CREATE statements (they end with ';' too)
    statements = split_sql_into_statements(sql_text)

    if not statements:
        lines.append("WARN: No executable SQL statements found.")
        return lines, False, latest_update

    for i, stmt in enumerate(statements, start=1):
        if stmt.strip().upper().startswith("USE "):
            continue

        title = STATEMENT_TITLES.get(p.name, {}).get(i, f"Statement {i}")
        lines.append(f"\n#### {title}\n")
        lines.append("```sql")
        lines.append(safe_sql_preview(stmt))
        lines.append("```")

        try:
            result = conn.execute(text(stmt))
            if result.returns_rows:
                df = pd.DataFrame(result.fetchall(), columns=result.keys())
                if title == FRESHNESS_CHECK and not df.empty and "most_recent_update" in df.columns:
                    value = df["most_recent_update"].iloc[0]
                    if pd.notna(value):
                        latest_update = str(value)
                lines.append("")
                lines.append(df_to_markdown(df))
            else:
                lines.append("Executed successfully (no rows returned).")
        except Exception as e:
            lines.append(f"FAIL: {type(e).__name__}: {e}")
            failed = True

    return lines, failed, latest_update


def add_readable_summary(conn) -> list[str]:
    lines: list[str] = ["", "## Data Quality Summary"]
    # Row counts

    counts = []
    for t in ["raw_ndc", "raw_ndc_packaging", "raw_drug_shortages", "shortages_with_ndc"]:
        try:
            c = pd.read_sql(text(f"SELECT COUNT(*) AS row_count FROM {t};"), conn)["row_count"].iloc[0]
            counts.append({"table": t, "rows": int(c)})
        except Exception:
            counts.append({"table": t, "rows": "N/A"})
    lines.append("\n### Records Loaded")
    lines.append(
        "\nThis table confirms that data was successfully loaded into each core table "
        "after the ETL process completed.")
    lines.extend(["", pd.DataFrame(counts).to_markdown(index=False)])

    # Join success

    join_df = pd.read_sql(
        text("""
        SELECT
          COUNT(*) AS total_rows,
          SUM(product_ndc IS NOT NULL) AS joined_rows,
          SUM(product_ndc IS NULL) AS unjoined_rows,
          ROUND(SUM(product_ndc IS NOT NULL) * 100.0 / NULLIF(COUNT(*), 0), 2) AS join_success_pct
        FROM shortages_with_ndc;
        """),
        conn
    )
    lines.append("\n### NDC Match Coverage")
    lines.append(
        "\nThis check measures how many drug shortage records were successfully "
        "matched to NDC product information.")
    lines.extend(["", df_to_markdown(join_df, max_rows=5)])

    highlights = ["", "## Current Shortage Highlights"]

    # Top manufacturers

    manu_df = pd.read_sql(
        text("""
        SELECT company_name, current_affected_packages, current_affected_products
        FROM current_manufacturer_risk
        ORDER BY current_affected_packages DESC
        LIMIT 15;
        """),
        conn
    )
    highlights.extend([
        "",
        "### Manufacturers Ranked by Affected Packages",
        "",
        df_to_markdown(manu_df, max_rows=20),
    ])

    # Package types

    pkg_df = pd.read_sql(
        text("""
        SELECT
          CASE
            WHEN LOWER(package_description) LIKE '%bottle%' THEN 'Bottle'
            WHEN LOWER(package_description) LIKE '%vial%' THEN 'Vial'
            WHEN LOWER(package_description) LIKE '%blister%' THEN 'Blister Pack'
            WHEN LOWER(package_description) LIKE '%carton%' THEN 'Carton'
            WHEN LOWER(package_description) LIKE '%kit%' THEN 'Kit'
            ELSE 'Other/Unknown'
          END AS package_type,
          COUNT(*) AS shortage_count
        FROM shortages_with_ndc
        WHERE status = 'Current' AND package_description IS NOT NULL
        GROUP BY package_type
        ORDER BY shortage_count DESC;
        """),
        conn
    )
    highlights.extend([
        "",
        "### Most Affected Package Types",
        "",
        df_to_markdown(pkg_df, max_rows=20),
    ])

    return highlights + lines

#  Orchestrate database connection, SQL execution, and report generation.

def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    engine = create_engine(
        URL.create(
            "mysql+mysqlconnector",
            username=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            host=os.environ["DB_HOST"],
            port=int(os.environ["DB_PORT"]),
            database=os.environ["DB_NAME"],
        )
    )
    had_failure = False
    latest_update = "Unavailable"
    details = ["", "## SQL Checks and Query Outputs"]

    try:
        with engine.connect() as conn:
            summary = add_readable_summary(conn)
            for sql_file in SQL_FILES:
                lines, failed, update = run_sql_file(conn, sql_file)
                details.extend(lines)
                had_failure = had_failure or failed
                if update != "Unavailable":
                    latest_update = update
    finally:
        engine.dispose()

    if had_failure:
        status = "One or more monitoring queries failed. See the SQL results below."
    else:
        status = "All monitoring queries executed successfully."

    header = [
        "# FDA Pipeline Monitoring Report",
        "",
        "## Run Overview",
        "",
        f"- **Report generated (UTC):** {generated}",
        f"- **Latest FDA update in this dataset:** {latest_update}",
        f"- **Monitoring query status:** {status}",
    ]
    report_lines = header + summary + details

    REPORT_MD.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    REPORT_TXT.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    print(f"Saved report to: {REPORT_MD}")

    if had_failure:
        print("Monitoring completed with warnings. See monitoring_report.md for details.")
    else:
        print(f"Monitoring completed successfully. Report saved to {REPORT_MD}")

if __name__ == "__main__":
    main()
