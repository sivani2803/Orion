# ORION Synthetic Demonstration Datasets

**Notice:** Every dataset in this directory is **100% synthetic** and generated programmatically by `generate_samples.py` for demonstration, evaluation, and automated testing.

Each file contains numerical, categorical, and date columns alongside intentional:
- Missing values (`NaN`)
- Exact duplicate records
- Inconsistent categorical casing/whitespace
- Statistical outliers

| File | Domain | Key Analytical Use Cases |
|---|---|---|
| `synthetic_retail_sales.csv` | Retail Sales | Time-series trends, seasonality, forecasting, multi-year comparison, revenue regression |
| `synthetic_student_performance.csv` | Education | Score regression, pass/fail classification, study-hour correlations |
| `synthetic_employee_analytics.csv` | HR / People | Attrition classification, salary drivers, department comparisons |
| `synthetic_healthcare_statistics.csv` | Healthcare | Blood pressure & cost associations, risk classification, anomaly screening |
| `synthetic_ecommerce_transactions.csv` | E-Commerce | Funnel session duration analysis, return-rate breakdown, country comparisons |

To regenerate the datasets deterministically:
```bash
python samples/generate_samples.py
```
