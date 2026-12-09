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
            records = pd.read_sql(text("""
                SELECT shortage_generic_name, ndc_generic_name, brand_name,
                       company_name, status, package_ndc, product_ndc, route,
                       shortage_dosage_form, therapeutic_category, package_description,
                       update_date_dt, initial_posting_date_dt,
                       DATEDIFF(CURDATE(), initial_posting_date_dt) AS days_active
                FROM shortages_with_ndc
            """), conn)
            records.to_csv(output_dir / "shortage_records.csv", index=False)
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

    page = st.sidebar.radio("Page", ["Dashboard", "Pipeline Report"])
    if page == "Dashboard":
        records = load_shortage_records(local_data_dir, read_published_file)
        if records is not None:
            st.sidebar.header("Filters")
            only_current = st.sidebar.checkbox("Only current shortages", value=True)
            selected = {}
            for label, column in [
                ("Manufacturer", "company_name"),
                ("Route", "route"),
                ("Dosage form", "shortage_dosage_form"),
                ("Therapeutic category", "therapeutic_category"),
            ]:
                selected[column] = st.sidebar.selectbox(
                    label, [None, *choices(records[column])], format_func=option_label
                )
            limit_rows = st.sidebar.slider("Detail rows", 50, 1000, 200, 50)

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
    if records is None:
        st.info("Run Pipeline Monitoring to publish the data for the dashboard.")
        return

    scoped = records
    for column, value in selected.items():
        if value is not None:
            scoped = scoped.loc[scoped[column].eq(value).fillna(False)]
    is_current = scoped["status"].eq("Current").fillna(False)
    filtered = scoped.loc[is_current] if only_current else scoped

    cards = st.columns(4)
    cards[0].metric("Total shortage records", f"{len(scoped):,}")
    cards[1].metric("Current shortage records", f"{int(is_current.sum()):,}")
    cards[2].metric("Manufacturers in view", f"{filtered['company_name'].nunique():,}")
    cards[3].metric("Affected packages in view", f"{filtered['package_ndc'].nunique():,}")
    if filtered.empty:
        st.info("No shortage records match these filters.")
        return

    records_tab, manufacturer_tab, package_tab, brand_tab = st.tabs(
        ["**Shortage Records**", "**Manufacturers**", "**Package Types**", "**Branded vs. Generic**"]
    )
    with manufacturer_tab:
        st.subheader("Manufacturer Impact")
        manufacturers = (
            filtered.groupby("company_name", sort=False)
            .agg(**{"Affected packages": ("package_ndc", "nunique"),
                    "Affected products": ("product_ndc", "nunique")})
            .rename_axis("Manufacturer")
            .reset_index()
            .sort_values(["Affected packages", "Manufacturer"], ascending=[False, True])
            .head(25)
        )
        show_analysis(st, manufacturers, "Manufacturer", "Affected packages")

    with brand_tab:
        st.subheader("Average Days Since Initial Posting")
        st.caption("Calculated for records with a valid posting date.")
        dated = filtered.dropna(subset=["days_active"])
        drug_type = dated["brand_name"].fillna("").str.strip().ne("").map(
            {True: "Branded", False: "Generic/Unbranded"}
        ).rename("Drug type")
        branded = (
            dated.groupby(drug_type)["days_active"]
            .agg(["size", "mean"])
            .reset_index()
            .rename(columns={"size": "Shortage records", "mean": "Average days"})
        )
        branded["Average days"] = branded["Average days"].round(1)
        show_analysis(st, branded, "Drug type", "Average days")

    with package_tab:
        st.subheader("Most Affected Package Types")
        descriptions = filtered["package_description"].dropna().str.lower()
        package_type = pd.Series("Other/Unknown", index=descriptions.index)
        # Earlier matches take precedence, matching the SQL CASE order.
        for keyword, label in reversed([
            ("bottle", "Bottle"), ("vial", "Vial"), ("blister", "Blister Pack"),
            ("carton", "Carton"), ("kit", "Kit"),
        ]):
            package_type.loc[descriptions.str.contains(keyword, regex=False)] = label
        packages = package_type.value_counts().rename_axis("Package type").reset_index(
            name="Shortage records"
        )
        show_analysis(st, packages, "Package type", "Shortage records")

    with records_tab:
        st.subheader("Detailed Shortage Records")
        drill_fields = {
            "Manufacturer": "company_name",
            "Generic name": "generic_name",
            "Package NDC": "package_ndc",
        }
        mode = st.selectbox("Drill by", [None, *drill_fields], format_func=option_label)
        detail = filtered
        if mode is not None:
            column = drill_fields[mode]
            value = st.selectbox(
                f"Select {mode.lower()}", [None, *choices(filtered[column])],
                format_func=option_label, key=f"drill_{column}"
            )
            if value is not None:
                detail = detail.loc[detail[column].eq(value).fillna(False)]
        labels = {
            "generic_name": "Generic name", "brand_name": "Brand name",
            "company_name": "Manufacturer", "status": "Status", "package_ndc": "Package NDC",
            "route": "Route", "shortage_dosage_form": "Dosage form",
            "therapeutic_category": "Therapeutic category",
            "package_description": "Package description",
            "initial_posting_date_dt": "Initial posting date", "update_date_dt": "Last updated",
        }
        visible = (
            detail.sort_values("update_date_dt", ascending=False, na_position="last")
            .head(limit_rows)[list(labels)]
            .rename(columns=labels)
        )
        st.caption(f"Showing {len(visible):,} of {len(detail):,} matching records.")
        st.dataframe(visible, hide_index=True, use_container_width=True)


def load_shortage_records(local_data_dir, read_published_file):
    try:
        source = (
            Path(local_data_dir) / "shortage_records.csv"
            if local_data_dir else BytesIO(read_published_file("shortage_records.csv"))
        )
        records = pd.read_csv(source, dtype="string", keep_default_na=False, na_values=[""])
        records["days_active"] = pd.to_numeric(records["days_active"], errors="coerce")
        records["generic_name"] = records["shortage_generic_name"].fillna(
            records["ndc_generic_name"]
        )
        return records
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError, KeyError):
        return None


def option_label(value):
    return "All" if value is None else value


def choices(series: pd.Series) -> list[str]:
    return sorted(series.dropna().unique(), key=str.casefold)


def show_analysis(st, data: pd.DataFrame, category: str, metric: str) -> None:
    if data.empty:
        st.info("No records are available for this analysis.")
        return
    table, chart = st.columns(2)
    table.dataframe(data, hide_index=True, use_container_width=True)
    chart.bar_chart(data.set_index(category)[[metric]])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--export":
        export_dashboard_data(Path(sys.argv[2]))
    else:
        render_dashboard()
