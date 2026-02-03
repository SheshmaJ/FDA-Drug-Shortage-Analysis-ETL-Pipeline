#Enables pipeline monitoring through CI status check
#This file executes the monitoring process for FDA drug shortages automatically.
#Purpose is to automate pipeline healthchecks and quality after each run and fails the 
#pipeline if any issues are detected.




from __future__ import annotations

import os
from pathlib import Path
from datetime import datetime

import pandas as pd
from sqlalchemy import create_engine, text


REPORT_DIR = Path("monitoring/reports")
REPORT_MD = REPORT_DIR / "monitoring_report.md"
REPORT_TXT = REPORT_DIR / "monitoring_report.txt"

# You can include more SQL files here if you want their output in the report
SQL_FILES = [
    "monitoring/pipeline_health.sql",
    "monitoring/data_quality_checks.sql",
    # Optional: include analysis queries output in report
    "sql/03_analysis_queries.sql",
]


def get_db_engine():
    user = os.getenv("DB_USER", "pipeline_user")
    password = os.getenv("DB_PASSWORD", "pipeline_password")
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    db = os.getenv("DB_NAME", "fda_shortage_db")

    conn_str = f"mysql+mysqlconnector://{user}:{password}@{host}:{port}/{db}"
    return create_engine(conn_str, pool_pre_ping=True)


def split_sql_into_statements(sql_text: str) -> list[str]:
    """
    Split SQL into executable statements.
    - Ignores blank lines + comment lines starting with --
    - Splits only on ';' end of statement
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


def df_to_markdown(df: pd.DataFrame, max_rows: int = 30) -> str:
    if df.empty:
        return "_(no rows returned)_"
    if len(df) > max_rows:
        df = df.head(max_rows).copy()
    return df.to_markdown(index=False)


def run_sql_file(conn, file_path: str) -> tuple[list[str], bool]:
    p = Path(file_path)
    lines: list[str] = []
    failed = False

    lines.append(f"\n## Results from `{file_path}`")

    if not p.exists():
        lines.append(f" **FAIL:** Missing file `{file_path}`")
        return lines, True

    sql_text = p.read_text(encoding="utf-8")
    statements = split_sql_into_statements(sql_text)

    if not statements:
        lines.append(" **WARN:** No executable SQL statements found.")
        return lines, False

    for i, stmt in enumerate(statements, start=1):
        # Skip USE statements if present (not needed because engine already connects to DB)
        if stmt.strip().upper().startswith("USE "):
            continue

        lines.append(f"\n### Statement {i}")
        lines.append("```sql")
        # keep it short in report
        lines.append("\n".join(stmt.strip().splitlines()[:25]))
        lines.append("```")

        try:
            result = conn.execute(text(stmt))
            if result.returns_rows:
                df = pd.DataFrame(result.fetchall(), columns=result.keys())
                lines.append(df_to_markdown(df))
            else:
                lines.append(" Executed (no rows returned).")
        except Exception as e:
            lines.append(f" **FAIL:** {type(e).__name__}: {e}")
            failed = True

    return lines, failed


def schema_summary(conn) -> str:
    """Creates a readable schema summary (tables + row counts)."""
    parts = []
    parts.append("\n## Database schema summary")

    # tables
    tables = pd.read_sql(
        text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = DATABASE()
          AND table_type = 'BASE TABLE'
        ORDER BY table_name;
        """),
        conn
    )
    parts.append("### Tables")
    parts.append(df_to_markdown(tables, max_rows=200))

    # columns (short)
    cols = pd.read_sql(
        text("""
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = DATABASE()
        ORDER BY table_name, ordinal_position;
        """),
        conn
    )
    parts.append("\n### Columns (table, column, type)")
    parts.append(df_to_markdown(cols, max_rows=200))

    # row counts for important tables (safe even if missing)
    parts.append("\n### Row counts (key tables)")
    key_tables = ["raw_ndc", "raw_ndc_packaging", "raw_drug_shortages", "shortage_contacts", "shortages_with_ndc"]
    rows = []
    for t in key_tables:
        try:
            c = pd.read_sql(text(f"SELECT COUNT(*) AS row_count FROM {t};"), conn)["row_count"].iloc[0]
            rows.append({"table_name": t, "row_count": int(c)})
        except Exception:
            rows.append({"table_name": t, "row_count": "N/A"})
    parts.append(pd.DataFrame(rows).to_markdown(index=False))

    return "\n".join(parts)


def quick_insights(conn) -> str:
    """Adds a few high-value insights directly into the report."""
    parts = []
    parts.append("\n## Quick insights (easy to read)")

    # Join coverage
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
    parts.append("### Join success (shortages → NDC)")
    parts.append(df_to_markdown(join_df, max_rows=10))

    # Top manufacturers (current)
    manu_df = pd.read_sql(
        text("""
        SELECT company_name, current_affected_packages, current_affected_products
        FROM current_manufacturer_risk
        ORDER BY current_affected_packages DESC
        LIMIT 15;
        """),
        conn
    )
    parts.append("\n### Top manufacturers by current shortage risk")
    parts.append(df_to_markdown(manu_df, max_rows=20))

    return "\n".join(parts)


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    header = [
        "# FDA Pipeline Monitoring Report",
        "",
        f"**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC",
        "",
        "This report is produced automatically by GitHub Actions after the ETL run.",
        "",
        "---",
    ]

    engine = get_db_engine()
    report_lines = header
    had_failure = False

    try:
        with engine.connect() as conn:
            # Schema snapshot + key counts first
            report_lines.append(schema_summary(conn))
            report_lines.append(quick_insights(conn))

            # Run SQL files and collect output
            report_lines.append("\n---\n## SQL file outputs")
            for sql_file in SQL_FILES:
                lines, failed = run_sql_file(conn, sql_file)
                report_lines.extend(lines)
                had_failure = had_failure or failed
    finally:
        engine.dispose()

    # Write both .md and .txt (txt is plain fallback)
    REPORT_MD.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    REPORT_TXT.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    print(f"Report saved to: {REPORT_MD}")

    # Fail workflow if any SQL step failed
    if had_failure:
        raise SystemExit("Monitoring detected failures. See monitoring_report.md for details.")


if __name__ == "__main__":
    main()
