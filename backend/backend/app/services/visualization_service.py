"""Intelligent Plotly visualization generator, recommender, and Matplotlib report renderer."""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
from fastapi import HTTPException, status

from app.schemas.visualization import (
    ChartRecommendationItem,
    VisualizationFilters,
    VisualizationGenerateRequest,
)
from app.utils.dataframe_utils import (
    infer_column_semantic_type,
    is_identifier_candidate,
    make_json_safe,
)

ORION_PALETTE = [
    "#312E81",  # Deep Indigo
    "#4F46E5",  # Indigo Accent
    "#0EA5E9",  # Celestial Cyan
    "#10B981",  # Emerald
    "#F59E0B",  # Amber
    "#EC4899",  # Rose
    "#6366F1",  # Soft Indigo
    "#14B8A6",  # Teal
]


class VisualizationService:
    """Recommends, builds, filters, and explains Plotly visualizations and report images."""

    def recommend(self, df: pd.DataFrame) -> list[ChartRecommendationItem]:
        num_cols: list[str] = []
        cat_cols: list[str] = []
        dt_cols: list[str] = []

        for col in df.columns:
            sem = infer_column_semantic_type(df[col], col)
            is_id = is_identifier_candidate(df[col], col, sem)
            if sem == "datetime":
                dt_cols.append(col)
            elif sem == "numerical" and not is_id:
                num_cols.append(col)
            elif sem in ("categorical", "boolean") and not is_id:
                cat_cols.append(col)

        recs: list[ChartRecommendationItem] = []
        priority = 1

        if dt_cols and num_cols:
            recs.append(
                ChartRecommendationItem(
                    chart_type="line",
                    title=f"{num_cols[0]} Trend Over {dt_cols[0]}",
                    x_axis=dt_cols[0],
                    y_axis=num_cols[0],
                    aggregation="sum",
                    rationale="Time-series line chart highlights chronological trends and inflection points.",
                    priority=priority,
                )
            )
            priority += 1

        if cat_cols and num_cols:
            low_card = [c for c in cat_cols if 2 <= df[c].nunique(dropna=True) <= 20]
            chosen_cat = low_card[0] if low_card else cat_cols[0]
            recs.append(
                ChartRecommendationItem(
                    chart_type="bar",
                    title=f"Total {num_cols[0]} by {chosen_cat}",
                    x_axis=chosen_cat,
                    y_axis=num_cols[0],
                    aggregation="sum",
                    rationale="Bar chart compares category contributions clearly.",
                    priority=priority,
                )
            )
            priority += 1

            # Donut chart only if strictly non-negative values and <= 8 categories
            num_vals = pd.to_numeric(df[num_cols[0]], errors="coerce").dropna()
            if not num_vals.empty and (num_vals >= 0).all() and 2 <= df[chosen_cat].nunique(dropna=True) <= 8:
                recs.append(
                    ChartRecommendationItem(
                        chart_type="donut",
                        title=f"Share of {num_cols[0]} Across {chosen_cat}",
                        x_axis=chosen_cat,
                        y_axis=num_cols[0],
                        aggregation="sum",
                        rationale="Donut chart shows part-to-whole shares cleanly for compact non-negative categories.",
                        priority=priority,
                    )
                )
                priority += 1

            if len(low_card) >= 2:
                recs.append(
                    ChartRecommendationItem(
                        chart_type="grouped_bar",
                        title=f"{num_cols[0]} by {low_card[0]} and {low_card[1]}",
                        x_axis=low_card[0],
                        y_axis=num_cols[0],
                        color_by=low_card[1],
                        aggregation="sum",
                        rationale="Grouped bar chart reveals multi-dimensional segment differences.",
                        priority=priority,
                    )
                )
                priority += 1

            recs.append(
                ChartRecommendationItem(
                    chart_type="box",
                    title=f"{num_cols[0]} Distribution Across {chosen_cat}",
                    x_axis=chosen_cat,
                    y_axis=num_cols[0],
                    aggregation="none",
                    rationale="Box plot reveals median, quartiles, and category-level outliers.",
                    priority=priority,
                )
            )
            priority += 1

        if len(num_cols) >= 2:
            recs.append(
                ChartRecommendationItem(
                    chart_type="scatter",
                    title=f"{num_cols[0]} vs. {num_cols[1]}",
                    x_axis=num_cols[0],
                    y_axis=num_cols[1],
                    color_by=cat_cols[0] if cat_cols and df[cat_cols[0]].nunique(dropna=True) <= 10 else None,
                    aggregation="none",
                    rationale="Scatter plot visualizes joint distribution, clusters, and potential outliers.",
                    priority=priority,
                )
            )
            priority += 1

            recs.append(
                ChartRecommendationItem(
                    chart_type="heatmap",
                    title="Numerical Correlation Matrix Heatmap",
                    x_axis=None,
                    y_axis=None,
                    aggregation="none",
                    rationale="Correlation heatmap summarizes pairwise linear associations across metrics.",
                    priority=priority,
                )
            )
            priority += 1

        if num_cols:
            recs.append(
                ChartRecommendationItem(
                    chart_type="histogram",
                    title=f"Distribution of {num_cols[0]}",
                    x_axis=num_cols[0],
                    y_axis=None,
                    aggregation="none",
                    rationale="Histogram illustrates frequency density, spread, and skewness.",
                    priority=priority,
                )
            )

        return recs

    def generate(
        self,
        df: pd.DataFrame,
        req: VisualizationGenerateRequest,
    ) -> dict[str, Any]:
        """Filter data, validate chart semantics, build Plotly JSON figure, and explain insights."""
        filtered_df, applied_filters = self._apply_filters(df, req.filters)
        if filtered_df.empty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No rows match the requested chart filters.",
            )

        chart_type = req.chart_type
        x_col = req.x_axis
        y_col = req.y_axis
        color_col = req.color_by
        size_col = req.size_by

        for col_name in [x_col, y_col, color_col, size_col]:
            if col_name and col_name not in filtered_df.columns:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Column '{col_name}' does not exist in dataset.",
                )

        fig, data_series, axis_labels, observations, explanation, auto_title = self._build_plotly_figure(
            filtered_df,
            chart_type=chart_type,
            x_col=x_col,
            y_col=y_col,
            color_col=color_col,
            size_col=size_col,
            aggregation=req.aggregation,
            sort_by=req.sort_by,
            sort_order=req.sort_order,
            limit=req.limit,
        )

        title = (req.title or auto_title).strip()
        fig.update_layout(
            title={"text": title, "font": {"size": 17, "color": "#1E1B4B"}},
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            font={"family": "Inter, Segoe UI, sans-serif", "color": "#1F2937"},
            colorway=ORION_PALETTE,
            margin={"l": 56, "r": 28, "t": 64, "b": 56},
        )

        return make_json_safe(
            {
                "chart_title": title,
                "chart_type": chart_type,
                "axis_labels": axis_labels,
                "data_series": data_series,
                "plotly_figure": fig.to_plotly_json(),
                "chart_explanation": explanation,
                "key_observations": observations,
                "applied_filters": applied_filters,
                "aggregation_method": req.aggregation,
            }
        )

    def render_summary_charts_for_report(
        self,
        df: pd.DataFrame,
        output_dir: Path,
        prefix: str,
    ) -> list[dict[str, str]]:
        """Render clean Matplotlib/Seaborn PNG charts matching the ORION editorial theme."""
        output_dir.mkdir(parents=True, exist_ok=True)
        recs = self.recommend(df)
        rendered: list[dict[str, str]] = []
        sns.set_theme(style="whitegrid", palette=ORION_PALETTE)

        # Render up to 4 varied charts: trend/bar, distribution, scatter/correlation heatmap
        seen_types: set[str] = set()
        for idx, rec in enumerate(recs):
            if len(rendered) >= 4:
                break
            if rec.chart_type in seen_types and len(recs) > 4:
                continue
            seen_types.add(rec.chart_type)

            img_path = output_dir / f"{prefix}_chart_{idx + 1}.png"
            try:
                caption = self._render_single_matplotlib(df, rec, img_path)
                if caption and img_path.exists():
                    rendered.append(
                        {
                            "title": rec.title,
                            "chart_type": rec.chart_type,
                            "image_path": str(img_path),
                            "interpretation": caption,
                        }
                    )
            except Exception:
                continue
        return rendered

    def _render_single_matplotlib(
        self, df: pd.DataFrame, rec: ChartRecommendationItem, img_path: Path
    ) -> str | None:
        fig, ax = plt.subplots(figsize=(7.5, 4.0), dpi=160)
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#FFFFFF")

        if rec.chart_type == "line" and rec.x_axis and rec.y_axis:
            sub = df[[rec.x_axis, rec.y_axis]].copy()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                sub[rec.x_axis] = pd.to_datetime(sub[rec.x_axis], errors="coerce")
            sub[rec.y_axis] = pd.to_numeric(sub[rec.y_axis], errors="coerce")
            sub = sub.dropna().sort_values(rec.x_axis)
            if len(sub) < 2:
                plt.close(fig)
                return None
            grouped = sub.groupby(rec.x_axis)[rec.y_axis].sum()
            ax.plot(grouped.index, grouped.values, color="#312E81", linewidth=2.2, marker="o", markersize=3.5)
            ax.fill_between(grouped.index, grouped.values, color="#6366F1", alpha=0.12)
            ax.set_title(rec.title, fontsize=11, fontweight="bold", color="#1E1B4B", pad=10)
            ax.set_xlabel(rec.x_axis)
            ax.set_ylabel(f"Sum of {rec.y_axis}")
            fig.autofmt_xdate()
            caption = (
                f"Chronological trajectory of {rec.y_axis} across {len(grouped)} time points "
                f"(peak={grouped.max():.2f}, minimum={grouped.min():.2f})."
            )

        elif rec.chart_type in ("bar", "grouped_bar", "donut") and rec.x_axis and rec.y_axis:
            sub = df[[rec.x_axis, rec.y_axis]].copy()
            sub[rec.y_axis] = pd.to_numeric(sub[rec.y_axis], errors="coerce")
            sub = sub.dropna()
            if sub.empty:
                plt.close(fig)
                return None
            agg = sub.groupby(rec.x_axis)[rec.y_axis].sum().sort_values(ascending=False).head(10)
            bars = ax.bar(agg.index.astype(str), agg.values, color="#4F46E5", edgecolor="#312E81", linewidth=0.6)
            ax.set_title(rec.title, fontsize=11, fontweight="bold", color="#1E1B4B", pad=10)
            ax.set_xlabel(rec.x_axis)
            ax.set_ylabel(f"Sum of {rec.y_axis}")
            plt.xticks(rotation=30, ha="right", fontsize=8.5)
            if len(bars) > 0:
                bars[0].set_color("#1E1B4B")
            caption = (
                f"Category breakdown of {rec.y_axis} by {rec.x_axis}: '{agg.index[0]}' leads at "
                f"{agg.iloc[0]:.2f}, while '{agg.index[-1]}' is lowest at {agg.iloc[-1]:.2f}."
            )

        elif rec.chart_type == "heatmap":
            num_cols = [
                c for c in df.columns
                if infer_column_semantic_type(df[c], c) == "numerical"
                and not is_identifier_candidate(df[c], c, "numerical")
            ]
            num_df = df[num_cols].apply(pd.to_numeric, errors="coerce")
            num_df = num_df.loc[:, num_df.std(ddof=1) > 0]
            if num_df.shape[1] < 2:
                plt.close(fig)
                return None
            corr = num_df.iloc[:, :8].corr()
            sns.heatmap(
                corr,
                annot=True,
                fmt=".2f",
                cmap="RdBu_r",
                center=0,
                vmin=-1,
                vmax=1,
                ax=ax,
                annot_kws={"size": 8},
            )
            ax.set_title(rec.title, fontsize=11, fontweight="bold", color="#1E1B4B", pad=10)
            caption = f"Pairwise Pearson correlation heatmap across {corr.shape[0]} numerical variables."

        elif rec.chart_type == "histogram" and rec.x_axis:
            vals = pd.to_numeric(df[rec.x_axis], errors="coerce").dropna()
            if vals.empty:
                plt.close(fig)
                return None
            ax.hist(vals, bins=min(25, max(8, int(np.sqrt(len(vals))))), color="#4F46E5", edgecolor="#FFFFFF", alpha=0.9)
            ax.axvline(vals.mean(), color="#0EA5E9", linestyle="--", linewidth=1.5, label=f"Mean ({vals.mean():.2f})")
            ax.axvline(vals.median(), color="#10B981", linestyle=":", linewidth=1.8, label=f"Median ({vals.median():.2f})")
            ax.legend(fontsize=8)
            ax.set_title(rec.title, fontsize=11, fontweight="bold", color="#1E1B4B", pad=10)
            ax.set_xlabel(rec.x_axis)
            ax.set_ylabel("Frequency")
            caption = (
                f"Frequency distribution of {rec.x_axis} (mean={vals.mean():.2f}, median={vals.median():.2f})."
            )

        elif rec.chart_type == "scatter" and rec.x_axis and rec.y_axis:
            sub = df[[rec.x_axis, rec.y_axis]].apply(pd.to_numeric, errors="coerce").dropna()
            if len(sub) < 3:
                plt.close(fig)
                return None
            ax.scatter(sub[rec.x_axis], sub[rec.y_axis], color="#4F46E5", alpha=0.7, edgecolors="#FFFFFF", s=38)
            ax.set_title(rec.title, fontsize=11, fontweight="bold", color="#1E1B4B", pad=10)
            ax.set_xlabel(rec.x_axis)
            ax.set_ylabel(rec.y_axis)
            r_val = float(sub[rec.x_axis].corr(sub[rec.y_axis]))
            caption = f"Joint scatter distribution of {rec.x_axis} vs. {rec.y_axis} (Pearson r={r_val:.3f})."

        elif rec.chart_type == "box" and rec.y_axis:
            if rec.x_axis:
                sub = df[[rec.x_axis, rec.y_axis]].copy()
                sub[rec.y_axis] = pd.to_numeric(sub[rec.y_axis], errors="coerce")
                sub = sub.dropna()
                top_cats = sub[rec.x_axis].astype(str).value_counts().head(8).index
                sub = sub[sub[rec.x_axis].astype(str).isin(top_cats)]
                if sub.empty:
                    plt.close(fig)
                    return None
                sns.boxplot(data=sub, x=rec.x_axis, y=rec.y_axis, ax=ax, color="#6366F1")
                plt.xticks(rotation=25, ha="right", fontsize=8.5)
                caption = f"Spread and outlier comparison of {rec.y_axis} across {rec.x_axis}."
            else:
                vals = pd.to_numeric(df[rec.y_axis], errors="coerce").dropna()
                ax.boxplot(vals, vert=True)
                caption = f"Box plot summary for {rec.y_axis}."
            ax.set_title(rec.title, fontsize=11, fontweight="bold", color="#1E1B4B", pad=10)
        else:
            plt.close(fig)
            return None

        fig.tight_layout()
        fig.savefig(img_path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        return caption

    def _apply_filters(
        self, df: pd.DataFrame, filters: VisualizationFilters
    ) -> tuple[pd.DataFrame, dict[str, Any]]:
        working = df.copy()
        applied: dict[str, Any] = {}

        for cat_filter in filters.categories:
            if cat_filter.column not in working.columns:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Category filter column '{cat_filter.column}' not found.",
                )
            allowed = {str(v) for v in cat_filter.values}
            working = working[working[cat_filter.column].astype(str).isin(allowed)]
            applied.setdefault("categories", {})[cat_filter.column] = list(cat_filter.values)

        for num_filter in filters.numeric_ranges:
            if num_filter.column not in working.columns:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Numeric filter column '{num_filter.column}' not found.",
                )
            num_series = pd.to_numeric(working[num_filter.column], errors="coerce")
            if num_filter.min_value is not None:
                working = working[num_series >= num_filter.min_value]
                num_series = pd.to_numeric(working[num_filter.column], errors="coerce")
            if num_filter.max_value is not None:
                working = working[num_series <= num_filter.max_value]
            applied.setdefault("numeric_ranges", []).append(num_filter.model_dump())

        if filters.date_range:
            dr = filters.date_range
            if dr.column not in working.columns:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Date filter column '{dr.column}' not found.",
                )
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                dt_series = pd.to_datetime(working[dr.column], errors="coerce")
            if dr.start_date:
                working = working[dt_series >= pd.to_datetime(dr.start_date)]
                dt_series = pd.to_datetime(working[dr.column], errors="coerce")
            if dr.end_date:
                working = working[dt_series <= pd.to_datetime(dr.end_date)]
            applied["date_range"] = dr.model_dump()

        for col, val in filters.drill_down.items():
            if col not in working.columns:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Drill-down column '{col}' not found.",
                )
            working = working[working[col].astype(str) == str(val)]
            applied.setdefault("drill_down", {})[col] = val

        return working, applied

    def _aggregate_series(
        self,
        df: pd.DataFrame,
        x_col: str,
        y_col: str | None,
        aggregation: str,
        group_col: str | None = None,
    ) -> pd.DataFrame:
        cols = [x_col] + ([group_col] if group_col else [])
        if y_col is None or aggregation == "count":
            grouped = df.groupby(cols, dropna=False).size().reset_index(name="value")
            return grouped

        work = df[cols + [y_col]].copy()
        work[y_col] = pd.to_numeric(work[y_col], errors="coerce")
        work = work.dropna(subset=[y_col])
        if work.empty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Column '{y_col}' contains no valid numerical values.",
            )

        agg_func = aggregation if aggregation in {"sum", "mean", "median", "min", "max"} else "sum"
        grouped = work.groupby(cols, dropna=False)[y_col].agg(agg_func).reset_index(name="value")
        return grouped

    def _build_plotly_figure(
        self,
        df: pd.DataFrame,
        *,
        chart_type: str,
        x_col: str | None,
        y_col: str | None,
        color_col: str | None,
        size_col: str | None,
        aggregation: str,
        sort_by: str,
        sort_order: str,
        limit: int,
    ) -> tuple[go.Figure, list[dict[str, Any]], dict[str, str], list[str], str, str]:
        fig = go.Figure()
        observations: list[str] = []

        if chart_type == "heatmap":
            num_cols = [
                c for c in df.columns
                if infer_column_semantic_type(df[c], c) == "numerical"
                and not is_identifier_candidate(df[c], c, "numerical")
            ]
            num_df = df[num_cols].apply(pd.to_numeric, errors="coerce")
            num_df = num_df.loc[:, num_df.std(ddof=1) > 0]
            if num_df.shape[1] < 2:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Heatmap requires at least 2 non-constant numerical columns.",
                )
            corr = num_df.corr().round(3)
            z_vals = corr.values.tolist()
            labels = list(corr.columns)
            fig.add_trace(
                go.Heatmap(
                    z=z_vals,
                    x=labels,
                    y=labels,
                    colorscale="RdBu",
                    zmid=0,
                    zmin=-1,
                    zmax=1,
                    text=z_vals,
                    texttemplate="%{text}",
                )
            )
            series = [{"name": "correlation_matrix", "labels": labels, "matrix": z_vals}]
            axis_labels = {"x": "Variables", "y": "Variables"}
            observations.append(f"Computed pairwise Pearson correlation across {len(labels)} numerical columns.")
            explanation = "Correlation heatmap visualizes the direction and strength of linear relationships between numerical features."
            return fig, series, axis_labels, observations, explanation, "Correlation Heatmap"

        if chart_type == "histogram":
            target = x_col or y_col
            if not target:
                raise HTTPException(status_code=400, detail="Histogram requires x_axis.")
            vals = pd.to_numeric(df[target], errors="coerce").dropna()
            if vals.empty:
                raise HTTPException(status_code=400, detail=f"Column '{target}' must be numerical for histogram.")
            fig.add_trace(go.Histogram(x=vals.tolist(), name=target, marker_color="#4F46E5"))
            axis_labels = {"x": target, "y": "Count"}
            fig.update_xaxes(title_text=target)
            fig.update_yaxes(title_text="Count")
            observations.append(
                f"Mean is {vals.mean():.2f}, median is {vals.median():.2f}, spanning {vals.min():.2f} to {vals.max():.2f}."
            )
            series = [{"name": target, "count": int(len(vals)), "mean": round(float(vals.mean()), 4)}]
            explanation = f"Histogram showing the distribution and density of '{target}'."
            return fig, series, axis_labels, observations, explanation, f"Distribution of {target}"

        if chart_type == "box":
            target_y = y_col or x_col
            if not target_y:
                raise HTTPException(status_code=400, detail="Box plot requires y_axis.")
            y_vals = pd.to_numeric(df[target_y], errors="coerce")
            valid_mask = y_vals.notna()
            if not valid_mask.any():
                raise HTTPException(status_code=400, detail=f"Column '{target_y}' must be numerical for box plot.")
            if x_col and x_col != target_y:
                top_cats = df.loc[valid_mask, x_col].astype(str).value_counts().head(limit).index
                sub = df.loc[valid_mask & df[x_col].astype(str).isin(top_cats)]
                for idx, cat in enumerate(top_cats):
                    cat_vals = pd.to_numeric(sub.loc[sub[x_col].astype(str) == cat, target_y], errors="coerce").dropna()
                    fig.add_trace(
                        go.Box(y=cat_vals.tolist(), name=str(cat), marker_color=ORION_PALETTE[idx % len(ORION_PALETTE)])
                    )
                axis_labels = {"x": x_col, "y": target_y}
                title = f"{target_y} Distribution by {x_col}"
            else:
                clean_y = y_vals.dropna()
                fig.add_trace(go.Box(y=clean_y.tolist(), name=target_y, marker_color="#4F46E5"))
                axis_labels = {"x": "", "y": target_y}
                title = f"Box Plot of {target_y}"
            fig.update_xaxes(title_text=axis_labels["x"])
            fig.update_yaxes(title_text=target_y)
            clean_all = y_vals.dropna()
            observations.append(
                f"Overall median={clean_all.median():.2f}, Q1={clean_all.quantile(0.25):.2f}, Q3={clean_all.quantile(0.75):.2f}."
            )
            series = [{"name": target_y, "median": round(float(clean_all.median()), 4)}]
            explanation = f"Box plot highlighting spread, quartiles, and potential outliers for '{target_y}'."
            return fig, series, axis_labels, observations, explanation, title

        if chart_type in ("scatter", "bubble"):
            if not x_col or not y_col:
                raise HTTPException(status_code=400, detail=f"{chart_type} chart requires both x_axis and y_axis.")
            cols = [x_col, y_col] + ([color_col] if color_col else []) + ([size_col] if size_col else [])
            sub = df[cols].copy()
            sub[x_col] = pd.to_numeric(sub[x_col], errors="coerce")
            sub[y_col] = pd.to_numeric(sub[y_col], errors="coerce")
            if size_col:
                sub[size_col] = pd.to_numeric(sub[size_col], errors="coerce")
            sub = sub.dropna(subset=[x_col, y_col] + ([size_col] if size_col else [])).head(500)
            if sub.empty:
                raise HTTPException(status_code=400, detail="Scatter/bubble chart requires valid numerical values on x_axis and y_axis.")

            if chart_type == "bubble":
                if not size_col:
                    raise HTTPException(status_code=400, detail="Bubble chart requires size_by numerical column.")
                if (sub[size_col] < 0).any():
                    raise HTTPException(
                        status_code=400,
                        detail=f"Bubble chart size column '{size_col}' cannot contain negative values.",
                    )
                max_s = max(1e-9, float(sub[size_col].max()))
                marker_sizes = ((sub[size_col] / max_s) * 38 + 6).tolist()
            else:
                marker_sizes = 9

            if color_col:
                for idx, (grp_name, grp_df) in enumerate(sub.groupby(color_col)):
                    if idx >= 12:
                        break
                    grp_sizes = (
                        ((grp_df[size_col] / max(1e-9, float(sub[size_col].max()))) * 38 + 6).tolist()
                        if chart_type == "bubble" and size_col
                        else 9
                    )
                    fig.add_trace(
                        go.Scatter(
                            x=grp_df[x_col].tolist(),
                            y=grp_df[y_col].tolist(),
                            mode="markers",
                            name=str(grp_name),
                            marker={"size": grp_sizes, "opacity": 0.78},
                        )
                    )
            else:
                fig.add_trace(
                    go.Scatter(
                        x=sub[x_col].tolist(),
                        y=sub[y_col].tolist(),
                        mode="markers",
                        name=f"{y_col} vs {x_col}",
                        marker={"size": marker_sizes, "color": "#4F46E5", "opacity": 0.78},
                    )
                )

            fig.update_xaxes(title_text=x_col)
            fig.update_yaxes(title_text=y_col)
            corr_val = float(sub[x_col].corr(sub[y_col])) if len(sub) >= 3 and sub[x_col].std() > 0 and sub[y_col].std() > 0 else 0.0
            observations.append(f"Plotted {len(sub)} points; sample Pearson correlation r={corr_val:.3f}.")
            axis_labels = {"x": x_col, "y": y_col}
            series = [{"x": x_col, "y": y_col, "points": int(len(sub)), "pearson_r": round(corr_val, 4)}]
            explanation = f"{chart_type.title()} plot comparing '{x_col}' against '{y_col}'."
            return fig, series, axis_labels, observations, explanation, f"{y_col} vs. {x_col}"

        # Aggregated charts: bar, line, area, pie, donut, grouped_bar, stacked_bar
        if not x_col:
            raise HTTPException(status_code=400, detail=f"{chart_type} chart requires x_axis.")

        if chart_type in ("pie", "donut"):
            agg_df = self._aggregate_series(df, x_col, y_col, aggregation)
            if (agg_df["value"] < 0).any():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Pie and donut charts cannot represent negative values; use a bar chart instead.",
                )
            if (agg_df["value"] == 0).all():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="All values sum to zero; cannot generate pie/donut chart.",
                )
            agg_df = agg_df.sort_values("value", ascending=False).head(min(limit, 12))
            labels = agg_df[x_col].astype(str).tolist()
            values = agg_df["value"].round(4).tolist()
            fig.add_trace(
                go.Pie(
                    labels=labels,
                    values=values,
                    hole=0.45 if chart_type == "donut" else 0.0,
                    textinfo="label+percent",
                )
            )
            total_val = sum(values) or 1.0
            observations.append(
                f"Largest slice is '{labels[0]}' ({values[0]:.2f}, {values[0]/total_val*100:.1f}%)."
            )
            series = [{"label": l, "value": v} for l, v in zip(labels, values)]
            y_label = y_col or "count"
            explanation = f"{chart_type.title()} chart illustrating proportional share of {y_label} across {x_col}."
            return fig, series, {"x": x_col, "y": y_label}, observations, explanation, f"Share of {y_label} by {x_col}"

        if chart_type in ("grouped_bar", "stacked_bar"):
            if not color_col:
                raise HTTPException(
                    status_code=400,
                    detail=f"{chart_type} requires 'color_by' grouping column.",
                )
            agg_df = self._aggregate_series(df, x_col, y_col, aggregation, group_col=color_col)
            top_x = agg_df.groupby(x_col)["value"].sum().sort_values(ascending=False).head(limit).index
            agg_df = agg_df[agg_df[x_col].isin(top_x)]
            series_list = []
            for idx, (grp_name, grp_df) in enumerate(agg_df.groupby(color_col)):
                if idx >= 12:
                    break
                x_vals = grp_df[x_col].astype(str).tolist()
                y_vals = grp_df["value"].round(4).tolist()
                fig.add_trace(go.Bar(x=x_vals, y=y_vals, name=str(grp_name)))
                series_list.append({"name": str(grp_name), "x": x_vals, "y": y_vals})
            fig.update_layout(barmode="stack" if chart_type == "stacked_bar" else "group")
            y_label = f"{aggregation}({y_col})" if y_col else "count"
            fig.update_xaxes(title_text=x_col)
            fig.update_yaxes(title_text=y_label)
            observations.append(f"Displayed {len(series_list)} series grouped by '{color_col}'.")
            explanation = f"{chart_type.replace('_', ' ').title()} chart comparing {y_label} across {x_col} split by {color_col}."
            return fig, series_list, {"x": x_col, "y": y_label}, observations, explanation, f"{y_label} by {x_col} & {color_col}"

        # Bar, Line, or Area
        agg_df = self._aggregate_series(df, x_col, y_col, aggregation)
        is_dt = infer_column_semantic_type(df[x_col], x_col) == "datetime"
        if chart_type in ("line", "area") or (sort_by == "x" and is_dt):
            if is_dt:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    agg_df["_sort_dt"] = pd.to_datetime(agg_df[x_col], errors="coerce")
                agg_df = agg_df.sort_values("_sort_dt").drop(columns=["_sort_dt"])
            else:
                agg_df = agg_df.sort_values(x_col, ascending=(sort_order == "asc"))
        elif sort_by == "y":
            agg_df = agg_df.sort_values("value", ascending=(sort_order == "asc"))
        elif sort_by == "x":
            agg_df = agg_df.sort_values(x_col, ascending=(sort_order == "asc"))
        elif chart_type == "bar":
            agg_df = agg_df.sort_values("value", ascending=False)

        agg_df = agg_df.head(limit)
        x_vals = [v.isoformat() if hasattr(v, "isoformat") else str(v) for v in agg_df[x_col].tolist()]
        y_vals = agg_df["value"].round(4).tolist()

        if chart_type == "bar":
            fig.add_trace(go.Bar(x=x_vals, y=y_vals, name=y_col or "count", marker_color="#4F46E5"))
        elif chart_type == "line":
            fig.add_trace(go.Scatter(x=x_vals, y=y_vals, mode="lines+markers", name=y_col or "count", line={"color": "#312E81", "width": 2.5}))
        else:  # area
            fig.add_trace(go.Scatter(x=x_vals, y=y_vals, mode="lines", fill="tozeroy", name=y_col or "count", line={"color": "#4F46E5", "width": 2}))

        y_label = f"{aggregation}({y_col})" if (y_col and aggregation != "count") else "count"
        fig.update_xaxes(title_text=x_col)
        fig.update_yaxes(title_text=y_label)
        if x_vals and y_vals:
            max_idx = int(np.argmax(y_vals))
            min_idx = int(np.argmin(y_vals))
            observations.append(f"Highest value: '{x_vals[max_idx]}' ({y_vals[max_idx]:.2f}); lowest: '{x_vals[min_idx]}' ({y_vals[min_idx]:.2f}).")

        series = [{"x": x_vals, "y": y_vals}]
        explanation = f"{chart_type.title()} chart displaying {y_label} across {x_col} ({len(x_vals)} point(s))."
        return fig, series, {"x": x_col, "y": y_label}, observations, explanation, f"{y_label} by {x_col}"
