// Exact TypeScript types derived from ORION FastAPI Pydantic schemas (/api/v1)

export interface ErrorDetail {
  code: string;
  message: string;
  details?: unknown;
  request_id?: string | null;
}

export interface ErrorResponse {
  success: false;
  error: ErrorDetail;
}

export interface MessageResponse {
  success: boolean;
  message: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface JobStatusResponse {
  job_id: string;
  job_type: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  created_at: string;
  started_at?: string | null;
  completed_at?: string | null;
  result?: unknown;
  error?: string | null;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  tagline: string;
  environment: string;
  database_status: string;
  groq_configured: boolean;
  groq_model: string;
  groq_model_capabilities: Record<string, unknown>;
  timestamp: string;
}

// --- Auth & Users ---
export interface UserPreferences {
  default_narrative_style: NarrativeStyle;
  default_detail_level: DetailLevel;
  preferred_chart_theme: string;
  allow_ai_sample_rows: boolean;
  default_forecast_horizon: number;
  preferences_json: Record<string, unknown>;
}

export interface UserResponse {
  id: number;
  email: string;
  username: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  preferences?: UserPreferences | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserResponse;
}

export interface LoginPayload {
  identifier: string;
  password: string;
}

export interface RegisterPayload {
  email: string;
  username: string;
  full_name?: string;
  password: string;
}

// --- Datasets ---
export interface DatasetColumn {
  id: number;
  column_name: string;
  position: number;
  raw_dtype: string;
  semantic_type: 'numerical' | 'categorical' | 'boolean' | 'datetime' | string;
  unique_count: number;
  missing_count: number;
  missing_percentage: number;
  is_identifier: boolean;
  invalid_count: number;
  inconsistent_values_json: string[];
  stats_json: Record<string, unknown>;
}

export interface DatasetVersion {
  id: number;
  dataset_id: number;
  version_number: number;
  file_format: string;
  row_count: number;
  column_count: number;
  quality_score: number;
  is_original: boolean;
  summary_note: string;
  created_at: string;
}

export interface Dataset {
  id: number;
  user_id: number;
  name: string;
  description: string;
  original_filename: string;
  file_format: string;
  file_size_bytes: number;
  current_version_id: number | null;
  current_version_number: number;
  row_count: number;
  column_count: number;
  quality_score: number;
  created_at: string;
  updated_at: string;
}

export interface DatasetDetail extends Dataset {
  versions: DatasetVersion[];
  columns: DatasetColumn[];
}

export interface QualityScoreBreakdown {
  overall_score: number;
  grade: string;
  completeness_score: number;
  uniqueness_score: number;
  consistency_score: number;
  validity_score: number;
  explanation: string;
  deductions: string[];
}

export interface CleaningRecommendation {
  op?: CleaningOpType;
  operation?: string;
  title?: string;
  reason?: string;
  description?: string;
  priority?: string;
  severity?: string;
  columns?: string[];
  params?: Record<string, unknown>;
  [key: string]: unknown;
}

export interface DatasetProfile {
  dataset_id: number;
  dataset_name: string;
  version_id: number;
  version_number: number;
  is_original: boolean;
  dimensions: { rows?: number; columns?: number; [key: string]: number | undefined };
  column_type_summary: Record<string, string[]>;
  duplicate_records: { count?: number; percentage?: number; duplicate_count?: number; duplicate_percentage?: number; [key: string]: unknown };
  missing_summary: { total_missing?: number; missing_percentage?: number; total_missing_cells?: number; overall_missing_percentage?: number; columns_with_missing?: Record<string, number>; [key: string]: unknown };
  identifier_columns: string[];
  quality_assessment: QualityScoreBreakdown;
  columns: DatasetColumn[];
  descriptive_statistics: Record<string, Record<string, unknown>>;
  cleaning_recommendations: CleaningRecommendation[];
}

export interface DatasetPreview {
  dataset_id: number;
  version_id: number;
  version_number: number;
  columns: string[];
  rows: Record<string, unknown>[];
  total_rows: number;
  filtered_rows: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PreviewFilterCondition {
  column: string;
  operator: 'eq' | 'ne' | 'gt' | 'gte' | 'lt' | 'lte' | 'contains' | 'in' | 'is_null' | 'not_null';
  value?: unknown;
}

// --- Cleaning ---
export type CleaningOpType =
  | 'remove_duplicates'
  | 'impute_mean'
  | 'impute_median'
  | 'impute_mode'
  | 'fill_forward'
  | 'fill_backward'
  | 'drop_missing_rows'
  | 'correct_dtypes'
  | 'normalize_dates'
  | 'trim_whitespace'
  | 'normalize_categorical'
  | 'scale_numerical'
  | 'encode_categorical'
  | 'treat_outliers'
  | 'drop_columns'
  | 'rename_columns';

export interface CleaningOperation {
  op: CleaningOpType;
  columns?: string[] | null;
  params?: Record<string, unknown>;
}

export interface CleaningPipelineRequest {
  version_id?: number | null;
  operations: CleaningOperation[];
  summary_note?: string;
}

export interface CleaningPreviewResponse {
  dataset_id: number;
  source_version_id: number;
  source_version_number: number;
  rows_before: number;
  rows_after: number;
  columns_before: number;
  columns_after: number;
  quality_score_before: number;
  quality_score_after: number;
  columns_list_after: string[];
  operation_reports: Record<string, unknown>[];
  sample_rows_before: Record<string, unknown>[];
  sample_rows_after: Record<string, unknown>[];
}

export interface CleaningApplyResponse {
  dataset_id: number;
  source_version_id: number;
  new_version_id: number;
  new_version_number: number;
  rows_before: number;
  rows_after: number;
  columns_before: number;
  columns_after: number;
  quality_score_before: number;
  quality_score_after: number;
  operation_reports: Record<string, unknown>[];
  cleaning_history_id: number;
  created_at: string;
}

export interface CleaningHistoryItem {
  id: number;
  dataset_id: number;
  source_version_id: number | null;
  target_version_id: number | null;
  operations_json: CleaningOperation[];
  rows_before: number;
  rows_after: number;
  columns_before: number;
  columns_after: number;
  changes_summary_json: Record<string, unknown>;
  created_at: string;
}

// --- Analytics ---
export interface StatisticsResponse {
  dataset_id: number;
  version_id: number;
  version_number: number;
  numerical_statistics: Record<string, Record<string, number | string | null>>;
  categorical_frequencies: Record<string, Record<string, unknown>>;
  grouped_aggregations: Record<string, unknown>[];
  cross_tabulations: Record<string, unknown>[];
  statistical_tests: Record<string, unknown>[];
  interpretations: string[];
  limitations: string[];
}

export interface CorrelationPair {
  column_a: string;
  column_b: string;
  pearson_r: number | null;
  pearson_p_value: number | null;
  spearman_rho: number | null;
  spearman_p_value: number | null;
  strength: string;
  direction: string;
  interpretation: string;
}

export interface CorrelationResponse {
  dataset_id: number;
  version_id: number;
  version_number: number;
  columns: string[];
  excluded_constant_columns: string[];
  pearson_matrix: Record<string, Record<string, number | null>>;
  spearman_matrix: Record<string, Record<string, number | null>>;
  top_relationships: CorrelationPair[];
  causation_disclaimer: string;
}

export interface AnomalyResponse {
  dataset_id: number;
  version_id: number;
  version_number: number;
  total_rows_analyzed: number;
  methods_applied: string[];
  univariate_anomalies: Record<string, Record<string, unknown>>;
  multivariate_anomalies: Record<string, unknown>;
  consensus_anomaly_rows: Record<string, unknown>[];
  summary: string;
  limitations: string[];
}

export interface TrendSeriesAnalysis {
  date_column: string;
  metric_column: string;
  granularity: string;
  periods_count: number;
  direction: string;
  slope: number;
  p_value: number | null;
  r_squared: number;
  overall_change_pct: number | null;
  average_period_growth_pct: number | null;
  highest_period: Record<string, unknown> | null;
  lowest_period: Record<string, unknown> | null;
  significant_period_changes: Record<string, unknown>[];
  seasonality: Record<string, unknown>;
  time_series: Record<string, unknown>[];
  interpretation: string;
}

export interface TrendResponse {
  dataset_id: number;
  version_id: number;
  version_number: number;
  date_columns_detected: string[];
  trends: TrendSeriesAnalysis[];
  summary: string;
  limitations: string[];
}

export interface InsightItem {
  id?: number | null;
  title: string;
  insight_type: string;
  description: string;
  evidence: Record<string, unknown>;
  methodology: string;
  relevant_columns: string[];
  recommended_visualization: Record<string, unknown>;
  limitations: string;
  significance_score: number;
}

export interface InsightsResponse {
  dataset_id: number;
  version_id: number;
  version_number: number;
  total_insights: number;
  insights: InsightItem[];
}

export interface ExecutiveSummaryResponse {
  dataset_id: number;
  dataset_name: string;
  version_id: number;
  version_number: number;
  dataset_condition: Record<string, unknown>;
  data_quality_findings: Record<string, unknown>;
  most_meaningful_discoveries: Record<string, unknown>[];
  important_statistical_observations: string[];
  potential_risks: string[];
  relevant_opportunities: string[];
  practical_recommendations: string[];
  limitations: string[];
}

// --- Visualizations ---
export type SupportedChartType =
  | 'bar'
  | 'line'
  | 'pie'
  | 'donut'
  | 'histogram'
  | 'scatter'
  | 'box'
  | 'heatmap'
  | 'area'
  | 'grouped_bar'
  | 'stacked_bar'
  | 'bubble';

export type SupportedAggregation = 'sum' | 'mean' | 'median' | 'count' | 'min' | 'max' | 'none';

export interface VisualizationFilters {
  categories?: { column: string; values: string[] }[];
  numeric_ranges?: { column: string; min_value?: number | null; max_value?: number | null }[];
  date_range?: { column: string; start_date?: string | null; end_date?: string | null } | null;
  drill_down?: Record<string, string>;
}

export interface VisualizationGenerateRequest {
  version_id?: number | null;
  chart_type: SupportedChartType;
  title?: string | null;
  x_axis?: string | null;
  y_axis?: string | null;
  color_by?: string | null;
  size_by?: string | null;
  aggregation?: SupportedAggregation;
  sort_by?: 'x' | 'y' | 'none';
  sort_order?: 'asc' | 'desc';
  limit?: number;
  filters?: VisualizationFilters;
  save_to_history?: boolean;
}

export interface PlotlyFigure {
  data: Record<string, unknown>[];
  layout: Record<string, unknown>;
  frames?: unknown[];
}

export interface VisualizationResponse {
  id?: number | null;
  dataset_id: number;
  version_id: number;
  chart_title: string;
  chart_type: string;
  axis_labels: { x?: string; y?: string; [key: string]: string | undefined };
  data_series: Record<string, unknown>[];
  plotly_figure: PlotlyFigure;
  chart_explanation: string;
  key_observations: string[];
  applied_filters: Record<string, unknown>;
  aggregation_method: string;
  created_at?: string | null;
}

export interface ChartRecommendationItem {
  chart_type: SupportedChartType;
  title: string;
  x_axis?: string | null;
  y_axis?: string | null;
  color_by?: string | null;
  size_by?: string | null;
  aggregation: SupportedAggregation;
  rationale: string;
  priority: number;
}

export interface VisualizationRecommendationsResponse {
  dataset_id: number;
  version_id: number;
  recommendations: ChartRecommendationItem[];
}

// --- Assistant ---
export interface AssistantChatRequest {
  dataset_id: number;
  version_id?: number | null;
  conversation_id?: number | null;
  question: string;
  allow_sample_rows?: boolean;
}

export interface ConversationMessage {
  id: number;
  role: 'user' | 'assistant' | string;
  content: string;
  intent?: string | null;
  execution_plan_json?: Record<string, unknown> | null;
  computed_result_json?: Record<string, unknown> | null;
  visualization_json?: PlotlyFigure | Record<string, unknown> | null;
  used_fallback: boolean;
  model_name?: string | null;
  created_at: string;
}

export interface AssistantChatResponse {
  conversation_id: number;
  dataset_id: number;
  version_id: number;
  message_id: number;
  question: string;
  intent: string;
  execution_plan: Record<string, unknown>;
  computed_result: Record<string, unknown>;
  recommended_visualization?: PlotlyFigure | Record<string, unknown> | null;
  narrative: string;
  used_fallback: boolean;
  model_name: string;
  created_at: string;
}

export interface ConversationSummary {
  id: number;
  dataset_id: number | null;
  version_id: number | null;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ConversationDetail {
  id: number;
  dataset_id: number | null;
  version_id: number | null;
  title: string;
  created_at: string;
  updated_at: string;
  messages: ConversationMessage[];
}

// --- Storytelling ---
export type NarrativeStyle =
  | 'business_executive'
  | 'academic_researcher'
  | 'student_friendly'
  | 'technical_analyst'
  | 'general_audience';

export type DetailLevel = 'brief' | 'standard' | 'detailed';

export interface StorytellingRequest {
  version_id?: number | null;
  narrative_style: NarrativeStyle;
  detail_level: DetailLevel;
  focus_topic?: string | null;
}

export interface StorySection {
  heading: string;
  epistemic_label: 'observation' | 'interpretation' | 'prediction' | 'recommendation' | 'limitation' | 'synthesis';
  content: string;
  supporting_metrics: Record<string, unknown>;
}

export interface StorytellingResponse {
  dataset_id: number;
  dataset_name: string;
  version_id: number;
  version_number: number;
  narrative_style: NarrativeStyle;
  detail_level: DetailLevel;
  used_ai_enhancement: boolean;
  model_name: string;
  title: string;
  executive_summary: string;
  dataset_overview: string;
  important_discoveries: string[];
  supporting_evidence: Record<string, unknown>[];
  key_patterns: string;
  trends: string;
  variable_relationships: string;
  anomalies: string;
  predictive_insights: string;
  practical_recommendations: string[];
  analytical_limitations: string[];
  final_conclusion: string;
  sections: StorySection[];
  full_narrative: string;
}

// --- Predictions ---
export interface TrainModelRequest {
  dataset_id: number;
  version_id?: number | null;
  target_column: string;
  task_type: 'auto' | 'regression' | 'classification';
  algorithm: string;
  feature_columns?: string[] | null;
  test_size?: number;
  model_name?: string | null;
}

export interface PredictRequest {
  model_id: number;
  records: Record<string, unknown>[];
}

export interface ForecastRequest {
  dataset_id: number;
  version_id?: number | null;
  date_column: string;
  target_column: string;
  horizon: number;
  aggregation: 'sum' | 'mean' | 'median';
  algorithm: 'auto' | 'linear_trend' | 'exponential_smoothing' | 'arima';
  save_model?: boolean;
}

export interface PredictionModelResponse {
  id: number;
  dataset_id: number;
  version_id: number | null;
  task_type: string;
  algorithm: string;
  model_name: string;
  target_column: string;
  feature_columns_json: string[];
  date_column?: string | null;
  metrics_json: Record<string, unknown>;
  comparison_results_json: Record<string, unknown>[];
  feature_importance_json: { feature?: string; importance?: number; [key: string]: unknown }[];
  performance_chart_json: PlotlyFigure | Record<string, unknown>;
  limitations: string;
  is_recommended: boolean;
  status: string;
  created_at: string;
}

export interface PredictResponse {
  prediction_result_id: number;
  model_id: number;
  task_type: string;
  algorithm: string;
  target_column: string;
  predictions: Record<string, unknown>[];
  limitations: string;
  created_at: string;
}

export interface ForecastResponse {
  model_id?: number | null;
  prediction_result_id: number;
  dataset_id: number;
  version_id: number;
  date_column: string;
  target_column: string;
  best_algorithm: string;
  best_display_name: string;
  metrics: Record<string, unknown>;
  comparison_results: Record<string, unknown>[];
  granularity: string;
  train_periods: number;
  test_periods: number;
  historical: Record<string, unknown>[];
  forecasts: Record<string, unknown>[];
  performance_chart: PlotlyFigure | Record<string, unknown>;
  limitations: string;
}

// --- Comparisons ---
export type ComparisonMode = 'datasets' | 'time_periods' | 'categories' | 'regions' | 'variables';

export interface ComparisonRequest {
  primary_dataset_id: number;
  primary_version_id?: number | null;
  secondary_dataset_id?: number | null;
  secondary_version_id?: number | null;
  comparison_mode: ComparisonMode;
  metric_column?: string | null;
  secondary_metric_column?: string | null;
  dimension_column?: string | null;
  date_column?: string | null;
  period_granularity?: 'year' | 'month';
  period_a?: string | null;
  period_b?: string | null;
  group_a?: string | null;
  group_b?: string | null;
  variables?: string[];
}

export interface ComparisonResponse {
  id: number;
  comparison_mode: ComparisonMode;
  primary_dataset_id: number;
  secondary_dataset_id?: number | null;
  compatibility_checks: Record<string, unknown>;
  metrics_comparison: Record<string, unknown>;
  distribution_comparison: Record<string, unknown>;
  rankings: Record<string, unknown>[];
  charts: Record<string, unknown>[];
  narrative: string;
  used_ai: boolean;
  limitations: string[];
  created_at: string;
}

// --- Reports ---
export interface ReportGenerateRequest {
  version_id?: number | null;
  title?: string | null;
  narrative_style: NarrativeStyle;
  filters?: VisualizationFilters;
  include_charts?: boolean;
}

export interface ReportResponse {
  id: number;
  dataset_id: number;
  version_id: number | null;
  title: string;
  narrative_style: string;
  file_size_bytes: number;
  filters_json: Record<string, unknown>;
  sections_included_json: string[];
  download_url: string;
  created_at: string;
}

// --- History ---
export interface HistoryTimelineItem {
  item_type: string;
  item_id: number;
  dataset_id?: number | null;
  version_id?: number | null;
  title: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface WorkspaceHistoryResponse {
  user_id: number;
  counts: Record<string, number>;
  timeline: HistoryTimelineItem[];
  datasets: Record<string, unknown>[];
  cleaning_operations: Record<string, unknown>[];
  analyses: Record<string, unknown>[];
  insights: Record<string, unknown>[];
  visualizations: Record<string, unknown>[];
  conversations: Record<string, unknown>[];
  prediction_models: Record<string, unknown>[];
  predictions: Record<string, unknown>[];
  comparisons: Record<string, unknown>[];
  reports: Record<string, unknown>[];
}
