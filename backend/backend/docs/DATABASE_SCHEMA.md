# ORION Database Schema Architecture

ORION uses SQLAlchemy 2.0 ORM with deterministic constraint naming conventions (`ix_`, `uq_`, `ck_`, `fk_`, `pk_`), foreign-key cascade rules, and `PRAGMA foreign_keys=ON` for SQLite so the schema migrates seamlessly to PostgreSQL by updating `DATABASE_URL`.

## Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o| user_preferences : has
    users ||--o{ datasets : owns
    users ||--o{ conversations : owns
    users ||--o{ prediction_models : owns
    users ||--o{ generated_reports : owns
    users ||--o{ dataset_comparisons : owns

    datasets ||--o{ dataset_versions : versioned_by
    datasets ||--o{ dataset_columns : has
    datasets ||--o{ cleaning_history : audited_by
    datasets ||--o{ analysis_history : analyzed_in
    datasets ||--o{ visualizations : visualized_in
    datasets ||--o{ insights : yields
    datasets ||--o{ prediction_models : trains
    datasets ||--o{ generated_reports : exported_as

    dataset_versions ||--o{ dataset_columns : contains
    conversations ||--o{ conversation_messages : contains
    prediction_models ||--o{ prediction_results : produces

    users {
        int id PK
        string email UK
        string username UK
        string full_name
        string password_hash
        string role
        bool is_active
        datetime created_at
        datetime updated_at
    }

    user_preferences {
        int id PK
        int user_id FK,UK
        string default_narrative_style
        string default_detail_level
        string preferred_chart_theme
        bool allow_ai_sample_rows
        int default_forecast_horizon
        json preferences_json
    }

    datasets {
        int id PK
        int user_id FK
        string name
        string original_filename
        string file_format
        int file_size_bytes
        string original_file_path
        int current_version_id
        int current_version_number
        int row_count
        int column_count
        float quality_score
    }

    dataset_versions {
        int id PK
        int dataset_id FK
        int version_number
        string file_path
        string file_format
        int row_count
        int column_count
        float quality_score
        bool is_original
        string summary_note
        json profile_json
    }

    dataset_columns {
        int id PK
        int dataset_id FK
        int version_id FK
        string column_name
        int position
        string raw_dtype
        string semantic_type
        int unique_count
        int missing_count
        float missing_percentage
        bool is_identifier
        int invalid_count
        json inconsistent_values_json
        json stats_json
    }

    cleaning_history {
        int id PK
        int user_id FK
        int dataset_id FK
        int source_version_id FK
        int target_version_id FK
        json operations_json
        int rows_before
        int rows_after
        int columns_before
        int columns_after
        json changes_summary_json
    }

    analysis_history {
        int id PK
        int user_id FK
        int dataset_id FK
        int version_id FK
        string analysis_type
        string title
        json parameters_json
        json result_json
    }

    visualizations {
        int id PK
        int user_id FK
        int dataset_id FK
        int version_id FK
        string title
        string chart_type
        string x_axis
        string y_axis
        string aggregation
        json filters_json
        json plotly_figure_json
        text explanation
        json observations_json
        bool is_recommended
    }

    insights {
        int id PK
        int user_id FK
        int dataset_id FK
        int version_id FK
        string title
        string insight_type
        text description
        json evidence_json
        string methodology
        json relevant_columns_json
        json recommended_visualization_json
        text limitations
        float significance_score
    }

    conversations {
        int id PK
        int user_id FK
        int dataset_id FK
        int version_id FK
        string title
    }

    conversation_messages {
        int id PK
        int conversation_id FK
        string role
        text content
        string intent
        json execution_plan_json
        json computed_result_json
        json visualization_json
        bool used_fallback
        string model_name
    }

    prediction_models {
        int id PK
        int user_id FK
        int dataset_id FK
        int version_id FK
        string task_type
        string algorithm
        string model_name
        string target_column
        json feature_columns_json
        string date_column
        string artifact_path
        json metrics_json
        json comparison_results_json
        json feature_importance_json
        json performance_chart_json
        text limitations
        bool is_recommended
        string status
    }

    prediction_results {
        int id PK
        int user_id FK
        int model_id FK
        int dataset_id FK
        string prediction_type
        json input_data_json
        json output_data_json
        json prediction_intervals_json
        text summary_text
    }

    dataset_comparisons {
        int id PK
        int user_id FK
        int primary_dataset_id FK
        int secondary_dataset_id FK
        string comparison_mode
        json config_json
        json results_json
        json charts_json
        text narrative
    }

    generated_reports {
        int id PK
        int user_id FK
        int dataset_id FK
        int version_id FK
        string title
        string narrative_style
        string file_path
        int file_size_bytes
        json filters_json
        json sections_included_json
    }
```

## Table Inventory (15 Tables)

1. `users`: User accounts, Argon2 password hashes, activation flags.
2. `user_preferences`: Per-user narrative, detail, chart theme, AI sample-row consent, and forecast horizon defaults.
3. `datasets`: Logical dataset metadata, original path, active version pointer, dimensions, quality score.
4. `dataset_versions`: Immutable snapshot versions (`v1` original + `v2+` cleaned versions).
5. `dataset_columns`: Per-version semantic types, missingness, uniqueness, identifier flags, quality notes, column statistics.
6. `cleaning_history`: Ordered cleaning operations, row/column deltas, and quality score transitions.
7. `analysis_history`: Audit trail of executed statistics, correlations, anomalies, trends, summaries, and storytelling runs.
8. `visualizations`: Interactive Plotly configurations, applied filters, axis labels, and observations.
9. `insights`: Evidence-backed discoveries with methodology, supporting figures, recommended visualization, and limitations.
10. `conversations`: User-owned AI assistant threads bound to datasets/versions.
11. `conversation_messages`: Prompt/response turns, validated JSON execution plans, computed results, charts, and fallback metadata.
12. `prediction_models`: Trained ML/forecasting model metadata, metrics, algorithm comparison tables, feature importances, and artifact paths.
13. `prediction_results`: Single, batch, and forecast inference records with uncertainty intervals.
14. `dataset_comparisons`: Multi-dataset, time-period, category, region, and variable comparative analyses.
15. `generated_reports`: Metadata and storage locations for downloadable ReportLab PDF reports.

## PostgreSQL Migration Notes

1. Install `psycopg[binary]` (v3) in `requirements.txt`.
2. Update `DATABASE_URL` in `.env`, e.g.:
   `DATABASE_URL=postgresql+psycopg://orion_user:strong_password@localhost:5432/orion_db`
3. Run `init_db()` or initialize Alembic migrations against `app.database.Base.metadata`.
