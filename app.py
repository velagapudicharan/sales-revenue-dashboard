import sqlite3
from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(page_title="Sales & Revenue Analysis Dashboard", layout="wide")


@st.cache_data
def load_csv(file_obj) -> pd.DataFrame:
    return pd.read_csv(file_obj)


@st.cache_data
def load_excel(file_obj, sheet_name: str) -> pd.DataFrame:
    return pd.read_excel(file_obj, sheet_name=sheet_name)


def load_database(db_file: BytesIO, table_name: str) -> pd.DataFrame:
    temp_path = "_uploaded_temp.db"
    with open(temp_path, "wb") as f:
        f.write(db_file.getbuffer())
    conn = sqlite3.connect(temp_path)
    try:
        return pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
    finally:
        conn.close()


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    required_aliases = {
        "date": ["date", "order_date", "sales_date", "transaction_date"],
        "product": ["product", "product_name", "item", "sku"],
        "category": ["category", "segment"],
        "region": ["region", "zone", "territory"],
        "sales": ["sales", "quantity", "units_sold", "qty"],
        "revenue": ["revenue", "amount", "sales_amount", "total"],
    }

    mapped = {}
    for standard_name, options in required_aliases.items():
        for col in df.columns:
            if col in options:
                mapped[col] = standard_name
                break

    df = df.rename(columns=mapped)
    return df


def validate_and_prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df)
    required = ["date", "product", "sales", "revenue"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        st.error(
            "Missing required columns: "
            + ", ".join(missing)
            + ". Include at least date, product, sales, revenue."
        )
        st.stop()

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])

    df["sales"] = pd.to_numeric(df["sales"], errors="coerce").fillna(0)
    df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce").fillna(0)

    if "category" not in df.columns:
        df["category"] = "Uncategorized"
    if "region" not in df.columns:
        df["region"] = "Unspecified"

    return df


def sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filters / Slicers")

    min_date = df["date"].min().date()
    max_date = df["date"].max().date()
    date_range = st.sidebar.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if len(date_range) != 2:
        st.sidebar.warning("Select both start and end date.")
        st.stop()

    categories = sorted(df["category"].dropna().unique().tolist())
    selected_categories = st.sidebar.multiselect(
        "Category", categories, default=categories
    )

    regions = sorted(df["region"].dropna().unique().tolist())
    selected_regions = st.sidebar.multiselect("Region", regions, default=regions)

    products = sorted(df["product"].dropna().unique().tolist())
    selected_products = st.sidebar.multiselect(
        "Product", products, default=products[: min(15, len(products))]
    )

    filtered = df[
        (df["date"].dt.date >= date_range[0])
        & (df["date"].dt.date <= date_range[1])
        & (df["category"].isin(selected_categories))
        & (df["region"].isin(selected_regions))
        & (df["product"].isin(selected_products))
    ]
    return filtered


def kpi_cards(df: pd.DataFrame) -> None:
    total_sales = df["sales"].sum()
    total_revenue = df["revenue"].sum()
    avg_order_value = total_revenue / total_sales if total_sales else 0
    total_products = df["product"].nunique()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Sales (Units)", f"{total_sales:,.0f}")
    c2.metric("Total Revenue", f"${total_revenue:,.2f}")
    c3.metric("Avg Revenue / Unit", f"${avg_order_value:,.2f}")
    c4.metric("Active Products", f"{total_products}")


def charts(df: pd.DataFrame) -> None:
    trend = (
        df.groupby(df["date"].dt.to_period("M"))[["sales", "revenue"]]
        .sum()
        .reset_index()
    )
    trend["date"] = trend["date"].astype(str)

    top_products = (
        df.groupby("product", as_index=False)[["sales", "revenue"]]
        .sum()
        .sort_values("revenue", ascending=False)
        .head(10)
    )

    by_region = (
        df.groupby("region", as_index=False)[["revenue"]]
        .sum()
        .sort_values("revenue", ascending=False)
    )

    left, right = st.columns(2)
    with left:
        fig_trend = px.line(
            trend,
            x="date",
            y="revenue",
            markers=True,
            title="Revenue Trend by Month",
        )
        st.plotly_chart(fig_trend, use_container_width=True)

        fig_region = px.bar(
            by_region,
            x="region",
            y="revenue",
            title="Revenue by Region",
            text_auto=".2s",
        )
        st.plotly_chart(fig_region, use_container_width=True)

    with right:
        fig_top_products = px.bar(
            top_products,
            x="revenue",
            y="product",
            orientation="h",
            title="Top 10 Products by Revenue",
            text_auto=".2s",
        )
        st.plotly_chart(fig_top_products, use_container_width=True)

        fig_scatter = px.scatter(
            df,
            x="sales",
            y="revenue",
            color="category",
            hover_data=["product", "region"],
            title="Sales vs Revenue Distribution",
        )
        st.plotly_chart(fig_scatter, use_container_width=True)


def show_table(df: pd.DataFrame) -> None:
    st.subheader("Filtered Data")
    st.dataframe(df.sort_values("date", ascending=False), use_container_width=True)
    st.download_button(
        "Download filtered data (CSV)",
        df.to_csv(index=False).encode("utf-8"),
        file_name="filtered_sales_data.csv",
        mime="text/csv",
    )


def main() -> None:
    st.title("Sales & Revenue Analysis Dashboard")
    st.caption(
        "Import data from CSV, Excel, or SQLite database to track KPIs and generate business insights."
    )

    source = st.radio("Data Source", ["CSV", "Excel", "SQLite DB"], horizontal=True)
    df = None

    if source == "CSV":
        uploaded = st.file_uploader("Upload CSV file", type=["csv"])
        if uploaded:
            df = load_csv(uploaded)
    elif source == "Excel":
        uploaded = st.file_uploader("Upload Excel file", type=["xlsx", "xls"])
        if uploaded:
            xls = pd.ExcelFile(uploaded)
            sheet = st.selectbox("Select sheet", xls.sheet_names)
            df = load_excel(uploaded, sheet)
    else:
        uploaded = st.file_uploader("Upload SQLite .db file", type=["db", "sqlite"])
        if uploaded:
            temp_path = "_uploaded_temp.db"
            with open(temp_path, "wb") as f:
                f.write(uploaded.getbuffer())
            conn = sqlite3.connect(temp_path)
            tables = pd.read_sql_query(
                "SELECT name FROM sqlite_master WHERE type='table';", conn
            )["name"].tolist()
            conn.close()
            if not tables:
                st.error("No tables found in uploaded database.")
                st.stop()
            table = st.selectbox("Select table", tables)
            df = load_database(uploaded, table)

    if df is None:
        st.info("Upload a dataset to start analysis.")
        st.stop()

    prepared = validate_and_prepare(df)
    filtered = sidebar_filters(prepared)

    if filtered.empty:
        st.warning("No data available for current filters.")
        st.stop()

    kpi_cards(filtered)
    charts(filtered)
    show_table(filtered)


if __name__ == "__main__":
    main()
