# Sales & Revenue Analysis Dashboard

Interactive dashboard built with Streamlit to analyze sales performance and revenue trends.

## Features

- Import data from:
  - CSV files
  - Excel files (`.xlsx`, `.xls`)
  - SQLite database files (`.db`, `.sqlite`)
- KPI tracking:
  - Total Sales (Units)
  - Total Revenue
  - Average Revenue per Unit
  - Active Products
- Visual analytics:
  - Monthly revenue trend
  - Top-performing products
  - Revenue by region
  - Sales vs revenue distribution
- Interactive filters/slicers:
  - Date range
  - Category
  - Region
  - Product
- Download filtered dataset as CSV.

## Expected Input Columns

Required columns (or equivalent aliases):

- `date`
- `product`
- `sales`
- `revenue`

Optional:

- `category`
- `region`

## Run Locally

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Start dashboard:

```bash
streamlit run app.py
```

3. Open the local URL shown in terminal (usually `http://localhost:8501`).

## Learning Outcomes

This project helps you practice:

- Data visualization and storytelling
- KPI monitoring for business decisions
- Interactive analysis with filters and slicers
- Identifying business insights from multi-dimensional sales data
