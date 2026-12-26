"""Generate realistic SYNTHETIC demonstration datasets for PROJECT ORION.

All generated records are 100% synthetic and intentionally include missing values,
exact duplicate rows, inconsistent categorical casing/whitespace, and statistical
outliers to demonstrate ORION's profiling, cleaning, analytics, ML, and reporting.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SAMPLES_DIR = Path(__file__).resolve().parent


def generate_retail_sales(rng: np.random.Generator) -> pd.DataFrame:
    n = 180
    dates = pd.date_range("2024-01-05", periods=n, freq="5D")
    regions = rng.choice(["North", "South", "East", "West"], size=n, p=[0.30, 0.25, 0.25, 0.20])
    categories = rng.choice(
        ["Electronics", "Home Office", "Apparel", "Accessories"],
        size=n,
        p=[0.35, 0.25, 0.20, 0.20],
    )
    qty = rng.integers(1, 16, size=n)
    base_price = np.where(
        categories == "Electronics",
        rng.normal(320, 55, n),
        np.where(categories == "Home Office", rng.normal(180, 35, n), rng.normal(65, 18, n)),
    )
    unit_price = np.round(np.clip(base_price, 15, 650), 2)
    discount_pct = np.round(rng.choice([0.0, 0.05, 0.10, 0.15, 0.20], size=n, p=[0.4, 0.2, 0.2, 0.15, 0.05]), 2)
    seasonal_mult = 1.0 + 0.18 * np.sin(2 * np.pi * dates.month / 12.0)
    trend_mult = 1.0 + np.linspace(0.0, 0.28, n)
    revenue = np.round(unit_price * qty * (1.0 - discount_pct) * seasonal_mult * trend_mult, 2)
    profit = np.round(revenue * rng.uniform(0.14, 0.34, size=n) - discount_pct * 45.0, 2)

    df = pd.DataFrame(
        {
            "order_id": [f"SYN-ORD-{1000 + i}" for i in range(n)],
            "order_date": dates.strftime("%Y-%m-%d"),
            "region": regions,
            "product_category": categories,
            "unit_price": unit_price,
            "quantity": qty.astype(float),
            "discount_pct": discount_pct,
            "revenue": revenue,
            "profit": profit,
        }
    )

    # Inject intentional quality issues
    df.loc[[5, 22, 67, 120], "unit_price"] = np.nan
    df.loc[[14, 88], "profit"] = np.nan
    df.loc[[31, 95], "region"] = [" north ", "NORTH"]
    df.loc[40, "revenue"] = round(float(df["revenue"].max() * 3.8), 2)  # outlier
    df.loc[105, "quantity"] = 85.0  # outlier
    df = pd.concat([df, df.iloc[[3, 19, 52]]], ignore_index=True)  # duplicates
    return df


def generate_student_performance(rng: np.random.Generator) -> pd.DataFrame:
    n = 150
    dates = pd.date_range("2025-01-10", periods=n, freq="2D")
    departments = rng.choice(["Computer Science", "Data Science", "Mathematics", "Business"], size=n)
    study_mode = rng.choice(["Full-Time", "Part-Time", "Online"], size=n, p=[0.6, 0.25, 0.15])
    study_hours = np.round(np.clip(rng.normal(14, 5, n), 2, 35), 1)
    attendance = np.round(np.clip(rng.normal(82, 10, n), 45, 100), 1)
    midterm = np.round(np.clip(35 + 1.45 * study_hours + 0.30 * attendance + rng.normal(0, 6, n), 20, 100), 1)
    final_score = np.round(np.clip(0.55 * midterm + 0.9 * study_hours + 0.22 * attendance + rng.normal(0, 5, n), 25, 100), 1)
    pass_status = np.where(final_score >= 60.0, "Pass", "Fail")

    df = pd.DataFrame(
        {
            "student_id": [f"SYN-STU-{2000 + i}" for i in range(n)],
            "assessment_date": dates.strftime("%Y-%m-%d"),
            "department": departments,
            "study_mode": study_mode,
            "study_hours_weekly": study_hours,
            "attendance_pct": attendance,
            "midterm_score": midterm,
            "final_score": final_score,
            "pass_status": pass_status,
        }
    )
    df.loc[[8, 44, 102], "study_hours_weekly"] = np.nan
    df.loc[[19, 77], "attendance_pct"] = np.nan
    df.loc[[12, 64], "department"] = ["computer science", " data science "]
    df.loc[90, "study_hours_weekly"] = 68.0  # outlier
    df = pd.concat([df, df.iloc[[7, 33]]], ignore_index=True)
    return df


def generate_employee_analytics(rng: np.random.Generator) -> pd.DataFrame:
    n = 140
    hire_dates = pd.date_range("2020-02-01", periods=n, freq="12D")
    departments = rng.choice(["Engineering", "Sales", "Operations", "Analytics", "HR"], size=n)
    levels = rng.choice(["Junior", "Mid", "Senior", "Lead"], size=n, p=[0.28, 0.36, 0.24, 0.12])
    exp_years = np.round(np.clip(rng.normal(5.5, 3.2, n), 0.5, 18.0), 1)
    level_bonus = np.where(levels == "Lead", 45000, np.where(levels == "Senior", 25000, np.where(levels == "Mid", 12000, 0)))
    salary = np.round(48000 + exp_years * 4200 + level_bonus + rng.normal(0, 4500, n), 2)
    perf_rating = np.round(np.clip(3.2 + 0.05 * exp_years + rng.normal(0, 0.55, n), 1.0, 5.0), 2)
    overtime_hrs = np.round(np.clip(rng.exponential(6.0, n), 0, 35), 1)
    attrition_prob = 1.0 / (1.0 + np.exp(-(-2.2 + 0.12 * overtime_hrs - 0.65 * (perf_rating - 3.0))))
    attrition = np.where(rng.random(n) < attrition_prob, "Yes", "No")

    df = pd.DataFrame(
        {
            "employee_id": [f"SYN-EMP-{3000 + i}" for i in range(n)],
            "hire_date": hire_dates.strftime("%Y-%m-%d"),
            "department": departments,
            "role_level": levels,
            "years_experience": exp_years,
            "annual_salary": salary,
            "performance_rating": perf_rating,
            "monthly_overtime_hours": overtime_hrs,
            "attrition": attrition,
        }
    )
    df.loc[[10, 55, 111], "annual_salary"] = np.nan
    df.loc[[25, 80], "performance_rating"] = np.nan
    df.loc[48, "annual_salary"] = 310000.0  # outlier
    df.loc[[15, 70], "department"] = ["engineering", " SALES "]
    df = pd.concat([df, df.iloc[[4, 29]]], ignore_index=True)
    return df


def generate_healthcare_statistics(rng: np.random.Generator) -> pd.DataFrame:
    n = 160
    visit_dates = pd.date_range("2025-01-01", periods=n, freq="3D")
    regions = rng.choice(["Metro", "Suburban", "Rural"], size=n, p=[0.45, 0.35, 0.20])
    age = rng.integers(20, 82, size=n).astype(float)
    bmi = np.round(np.clip(rng.normal(26.5, 4.6, n), 16.5, 46.0), 1)
    systolic_bp = np.round(98 + 0.45 * age + 0.75 * bmi + rng.normal(0, 8.5, n), 1)
    cholesterol = np.round(145 + 0.65 * age + 1.1 * bmi + rng.normal(0, 18.0, n), 1)
    cost = np.round(350 + 18 * age + 25 * bmi + 6 * systolic_bp + rng.normal(0, 220, n), 2)
    risk = np.where((systolic_bp > 142) | (cholesterol > 235), "High", np.where(systolic_bp > 128, "Moderate", "Low"))

    df = pd.DataFrame(
        {
            "patient_id": [f"SYN-PAT-{4000 + i}" for i in range(n)],
            "visit_date": visit_dates.strftime("%Y-%m-%d"),
            "clinic_region": regions,
            "age": age,
            "bmi": bmi,
            "systolic_bp": systolic_bp,
            "cholesterol_mg_dl": cholesterol,
            "treatment_cost": cost,
            "risk_category": risk,
        }
    )
    df.loc[[11, 63, 119], "cholesterol_mg_dl"] = np.nan
    df.loc[[33, 87], "bmi"] = np.nan
    df.loc[72, "treatment_cost"] = 18900.0  # outlier
    df.loc[[18, 92], "clinic_region"] = ["metro ", "RURAL"]
    df = pd.concat([df, df.iloc[[6, 41]]], ignore_index=True)
    return df


def generate_ecommerce_transactions(rng: np.random.Generator) -> pd.DataFrame:
    n = 170
    tx_dates = pd.date_range("2025-02-01", periods=n, freq="2D")
    countries = rng.choice(["USA", "UK", "Germany", "Canada", "India"], size=n, p=[0.35, 0.20, 0.15, 0.15, 0.15])
    device = rng.choice(["Mobile", "Desktop", "Tablet"], size=n, p=[0.55, 0.35, 0.10])
    payment = rng.choice(["Card", "Digital Wallet", "Bank Transfer"], size=n, p=[0.55, 0.35, 0.10])
    session_sec = np.round(np.clip(rng.gamma(3.2, 95.0, n), 25, 1800), 1)
    items = rng.integers(1, 8, size=n).astype(float)
    order_value = np.round(items * rng.uniform(22, 68, n) + 0.08 * session_sec + rng.normal(0, 14, n), 2)
    order_value = np.clip(order_value, 12.0, 2000.0)
    returned = np.where(rng.random(n) < np.where(device == "Mobile", 0.18, 0.09), "True", "False")

    df = pd.DataFrame(
        {
            "transaction_id": [f"SYN-TX-{5000 + i}" for i in range(n)],
            "transaction_date": tx_dates.strftime("%Y-%m-%d"),
            "country": countries,
            "device_type": device,
            "payment_method": payment,
            "session_duration_sec": session_sec,
            "items_count": items,
            "order_value": order_value,
            "is_returned": returned,
        }
    )
    df.loc[[9, 51, 130], "session_duration_sec"] = np.nan
    df.loc[[28, 84], "payment_method"] = np.nan
    df.loc[112, "order_value"] = 2490.0  # outlier
    df.loc[[20, 60], "device_type"] = ["mobile", " Desktop "]
    df = pd.concat([df, df.iloc[[2, 47]]], ignore_index=True)
    return df


def main() -> None:
    rng = np.random.default_rng(42)
    generators = {
        "synthetic_retail_sales.csv": generate_retail_sales,
        "synthetic_student_performance.csv": generate_student_performance,
        "synthetic_employee_analytics.csv": generate_employee_analytics,
        "synthetic_healthcare_statistics.csv": generate_healthcare_statistics,
        "synthetic_ecommerce_transactions.csv": generate_ecommerce_transactions,
    }
    for filename, fn in generators.items():
        df = fn(rng)
        out_path = SAMPLES_DIR / filename
        df.to_csv(out_path, index=False, encoding="utf-8")
        print(f"Generated {out_path.name}: {df.shape[0]} rows x {df.shape[1]} cols")


if __name__ == "__main__":
    main()
