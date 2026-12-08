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
    engine = get_engine()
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

