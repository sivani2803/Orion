# ORION Frontend Integration Guide

This guide outlines how frontend applications (React, Next.js, Vue, etc.) should integrate with the ORION FastAPI backend (`/api/v1`).

## Base Configuration

- **Base URL (local):** `http://127.0.0.1:8000/api/v1`
- **Interactive OpenAPI / Swagger Docs:** `http://127.0.0.1:8000/docs`
- **CORS:** Configure allowed frontend origins in `.env` via comma-separated `CORS_ORIGINS`.

## Authentication Flow

1. Register (`POST /api/v1/auth/register`) or log in (`POST /api/v1/auth/login`).
2. Store `access_token` securely in client auth state.
3. Attach header on all protected endpoints:
   ```http
   Authorization: Bearer <access_token>
   ```
4. Retrieve active user profile & preferences via `GET /api/v1/auth/me` or `GET /api/v1/users/me/preferences`.

## Standardized Error Envelope

All `4xx` / `5xx` errors return a uniform JSON body:

```json
{
  "success": false,
  "error": {
    "code": "HTTP_400",
    "message": "Human-readable error explanation.",
    "details": null,
    "request_id": "9f23..."
  }
}
```

## Dataset Upload & Preview

- **Upload (`POST /api/v1/datasets/upload`):** Send `multipart/form-data` with fields `file` (`.csv`, `.xlsx`, `.json`, `.tsv`), optional `name`, and optional `description`.
- **Preview (`GET /api/v1/datasets/{id}/preview`):** Supports `page`, `page_size`, `version_id`, `search`, `sort_by`, `sort_order`, and URL-encoded JSON `filters`:
  ```text
  GET /api/v1/datasets/1/preview?page=1&page_size=25&filters=[{"column":"region","operator":"eq","value":"North"}]
  ```
- **Cleaning Preview vs Apply:**
  - Always call `POST /api/v1/datasets/{id}/clean/preview` first to show row/column deltas and quality score improvements.
  - Call `POST /api/v1/datasets/{id}/clean/apply` to persist a new immutable version (`v2`, `v3`, ...).

## Rendering Visualizations (Plotly)

Endpoints such as `POST /api/v1/visualizations/{id}/generate`, `POST /api/v1/assistant/chat`, `POST /api/v1/predictions/train`, `POST /api/v1/predictions/forecast`, and `POST /api/v1/comparisons/generate` return Plotly figure JSON (`plotly_figure` / `performance_chart` / `charts[]`) containing `data` and `layout`.

In React (`react-plotly.js`):
```tsx
<Plot
  data={response.plotly_figure.data}
  layout={{ ...response.plotly_figure.layout, autosize: true }}
  useResizeHandler
  style={{ width: "100%", height: "100%" }}
/>
```

## Conversational Assistant & Follow-ups

- First message: `POST /api/v1/assistant/chat` with `{ "dataset_id": 1, "question": "Which region has the highest profit?" }`.
- Follow-up message: Pass returned `conversation_id` so ORION preserves prior context:
  `{ "dataset_id": 1, "conversation_id": 4, "question": "Show the bottom 3 instead" }`.
- Inspect `used_fallback` and `model_name` to display whether Groq or ORION's local analytical fallback handled the response.

## PDF Report Generation & Download

1. `POST /api/v1/reports/{dataset_id}/generate` returns metadata including `download_url`.
2. Download the PDF with the `Authorization: Bearer <token>` header via `fetch`/`axios` (`responseType: "blob"`) from `/api/v1/reports/{report_id}/download` and trigger a browser download blob URL.

## Asynchronous Jobs

For long-running background insights (`POST /api/v1/analytics/{id}/jobs/insights`), poll `GET /api/v1/jobs/{job_id}` until `status === "completed"` or `"failed"`.
