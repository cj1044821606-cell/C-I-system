export interface ProjectInput {
  project_name: string
  capacity_kwh: number
  pcs_kw: number
  annual_run_days: number
  first_year_run_days: number
  build_unit_cost_per_wh: number
  spread_price: number
  revenue_share_ratio: number
  enterprise_income_tax_rate: number
  discount_rate: number
  spread_income_tax_rate: number
  weighted_charge_price: number
  weighted_discharge_price: number
  project_years?: number
  daily_cycles?: number
  charge_efficiency?: number
  discharge_efficiency?: number
  depth_of_discharge?: number
  annual_operation_fee_per_wh?: number
  loan_ratio?: number
  loan_years?: number
  loan_interest_rate?: number
  residual_value_rate?: number
  pv_power_kw: number
  pv_tilt_degree: number
  latitude: number
  longitude: number
}

export interface ProjectSummary {
  project_id: string
  project_name: string
  created_at: string
}

export interface ProjectVersion {
  version_id: string
  project_id: string
  version_name: string
  note: string
  created_at: string
  input: ProjectInput
}

export interface SummaryMetric {
  id: string
  label_key: string
  unit: string
  value: number
}

export interface TableColumn {
  key: string
  label_key: string
  unit?: string | null
}

export interface TableRow {
  key: string
  values: Record<string, string | number>
}

export interface DataTable {
  id: string
  title_key: string
  columns: TableColumn[]
  rows: TableRow[]
}

export interface SensitivityMatrix {
  id: string
  title_key: string
  x_label: string
  y_label: string
  x_values: number[]
  y_values: number[]
  values: number[][]
}

export interface ImageArtifact {
  id: string
  title_key: string
  path: string
  relative_path: string
  status: 'generated' | 'placeholder' | 'skipped'
}

export interface ArtifactStatus {
  engine_status: string
  excel_status: string
  pv_status: string
  compare_status: string
  messages: string[]
}

export interface ComparisonEntry {
  category: string
  target_id: string
  label: string
  engine_value: number | null
  excel_value: number | null
  delta: number | null
  delta_ratio: number | null
  status: 'match' | 'warning' | 'mismatch' | 'missing'
}

export interface VersionManifest {
  project_id: string
  version_id: string
  version_name: string
  created_at: string
  note: string
}

export interface ReportOutputBundle {
  summary_metrics: SummaryMetric[]
  investment_summary_table: DataTable
  discharge_revenue_table: DataTable
  sensitivity_matrix_cost_vs_days: SensitivityMatrix
  sensitivity_matrix_spread_vs_days: SensitivityMatrix
  pv_images: ImageArtifact[]
  artifacts: ArtifactStatus
  comparison_report: ComparisonEntry[]
  version_manifest: VersionManifest
}

export interface RunJobRecord {
  run_id: string
  project_id: string
  version_id: string
  mode: 'excel_only' | 'pv_only' | 'full' | 'engine_compare'
  status: 'pending' | 'completed' | 'failed'
  created_at: string
  finished_at?: string | null
  result_path?: string | null
}
