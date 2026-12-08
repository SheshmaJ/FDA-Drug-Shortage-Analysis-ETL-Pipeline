"""Render the shortage dashboard or export its data during GitHub Actions."""

import os
import sys
from io import BytesIO
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pandas as pd

PAGES_URL = (
    "https://sheshmaj.github.io/FDA-Drug-Shortage-Analysis-ETL-Pipeline/"
)

MANUFACTURERS_SQL = """
SELECT company_name, current_affected_packages, current_affected_products
FROM current_manufacturer_risk
ORDER BY current_affected_packages DESC, company_name
LIMIT 15
"""

BRAND_SQL = """
SELECT
    CASE WHEN brand_name IS NOT NULL AND brand_name <> '' THEN 'Branded'
         ELSE 'Generic/Unbranded' END AS drug_type,
    COUNT(*) AS shortage_count,
    ROUND(AVG(DATEDIFF(CURDATE(), initial_posting_date_dt)), 1) AS avg_days_active
FROM shortages_with_ndc
WHERE (:only_current = 0 OR status = 'Current')
  AND initial_posting_date IS NOT NULL
GROUP BY drug_type
ORDER BY drug_type
"""

PACKAGE_SQL = """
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
WHERE (:only_current = 0 OR status = 'Current')
  AND package_description IS NOT NULL
GROUP BY package_type
ORDER BY shortage_count DESC, package_type
"""


def export_dashboard_data(output_dir: Path) -> None:
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import URL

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
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        with engine.connect() as conn:
            manufacturers = pd.read_sql(text(MANUFACTURERS_SQL), conn)
            manufacturers.to_csv(output_dir / "manufacturers.csv", index=False)
            for only_current, suffix in ((1, "current"), (0, "all")):
                for name, query in (("brand", BRAND_SQL), ("package", PACKAGE_SQL)):
                    data = pd.read_sql(
                        text(query), conn, params={"only_current": only_current}
                    )
                    data.to_csv(output_dir / f"{name}_{suffix}.csv", index=False)
    finally:
        engine.dispose()


def render_dashboard() -> None:
    import streamlit as st

    st.set_page_config(page_title="FDA Shortage Dashboard", layout="wide")
    local_data_dir = os.environ.get("DASHBOARD_DATA_DIR")

    @st.cache_data(ttl=300, show_spinner=False)
    def read_published_file(filename: str) -> bytes:
        with urlopen(f"{PAGES_URL}{filename}", timeout=15) as response:
            return response.read()

    def read_csv(filename: str) -> pd.DataFrame:
        if local_data_dir:
            return pd.read_csv(Path(local_data_dir) / filename)
        return pd.read_csv(BytesIO(read_published_file(filename)))

    page = st.sidebar.radio("Page", ["Dashboard", "Pipeline Report"])
    only_current = True
    if page == "Dashboard":
        only_current = st.sidebar.checkbox("Only Current shortages", value=True)

    with st.sidebar:
        st.divider()
        st.subheader("Technical Report")
        if local_data_dir:
            report_path = Path("monitoring/reports/monitoring_report.md")
            report = report_path.read_bytes() if report_path.is_file() else None
        else:
            try:
                report = read_published_file("monitoring_report.md")
            except (URLError, TimeoutError):
                report = None

        if report:
            st.download_button(
                "Download Technical Report",
                data=report,
                file_name="FDA_Pipeline_Technical_Report.md",
                mime="text/markdown",
            )
        else:
            st.caption("The technical report is temporarily unavailable.")

    if page == "Pipeline Report":
        st.title("FDA Pipeline Monitoring Report")
        if report:
            st.markdown(report.decode("utf-8"))
        else:
            st.error("The latest pipeline report is temporarily unavailable.")
        return

    st.title("FDA Drug Shortage Monitoring Dashboard")
    st.caption("Shows data from the latest published pipeline run.")
    suffix = "current" if only_current else "all"

    try:
        manufacturers = read_csv("manufacturers.csv")
        branded = read_csv(f"brand_{suffix}.csv")
        packages = read_csv(f"package_{suffix}.csv")
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError):
        st.error(
            "Dashboard data is temporarily unavailable. "
            "Check that the latest Pipeline Monitoring run published the CSV files."
        )
        return

    sections = [
        ("Manufacturers with highest shortage risk", manufacturers,
         "company_name", "current_affected_packages"),
        ("Branded vs. generic: average days active (proxy)", branded,
         "drug_type", "avg_days_active"),
        ("Package types most vulnerable to shortages", packages,
         "package_type", "shortage_count"),
    ]
    for heading, data, category, metric in sections:
        st.subheader(heading)
        if data.empty:
            st.info("No records for this selection.")
        else:
            st.dataframe(data, use_container_width=True)
            numeric = data.assign(**{metric: pd.to_numeric(data[metric], errors="coerce")})
            chart_data = numeric.dropna(subset=[metric]).set_index(category)[[metric]]
            if not chart_data.empty:
                st.bar_chart(chart_data)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--export":
        export_dashboard_data(Path(sys.argv[2]))
    else:
        render_dashboard()
