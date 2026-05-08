export interface AdvancedInput {
  usd_to_rmb_exchange_rate: number
  diesel_price_rmb_per_l: number
  diesel_generation_kwh_per_l: number
  grid_price_rmb_per_kwh: number
  client_discharge_diesel_ratio_pct: number
  client_charge_pv_ratio_pct: number
  dry_season_days: number
  rainy_season_days: number
  first_year_degradation_pct: number
  year_2_10_degradation_pct: number
  year_11_25_degradation_pct: number
  depreciation_years: number
  residual_value_rate_pct: number
  equipment_vat_rate_pct: number
  construction_vat_rate_pct: number
  consulting_vat_rate_pct: number
  urban_maintenance_tax_pct: number
  education_surcharge_pct: number
  local_education_surcharge_pct: number
  national_subsidy_price_rmb_per_kwh: number
  national_subsidy_years: number
  national_subsidy_first_collect_year: number
  local_subsidy_price_rmb_per_kwh: number
  local_subsidy_years: number
  local_subsidy_first_collect_year: number
  fixed_asset_ratio_pct: number
  input_vat_credit_factor_pct: number
  annual_fixed_operating_expense_wan: number
  parking_capacity_mw: number
  roof_discount_pct: number
  parking_discount_pct: number
  voltage_level: string
  overhaul_cost_rmb_per_w: number
  maintenance_cost_rmb_per_w: number
  annual_opex_growth_pct: number
  manual_labor_cost_wan_per_year: number
  insurance_rate_pct: number
  financing_equity_ratio_pct: number
  financing_loan_ratio_pct: number
  financing_interest_rate_pct: number
  financing_term_years: number
  replacement_year: number
  replacement_material_cost_wan: number
  replacement_depreciation_years: number
  replacement_residual_value_rate_pct: number
}

export interface ProjectInput {
  project_name: string
  storage_capacity_kwh: number
  storage_unit_cost_rmb_per_wh: number
  storage_total_cost_wan_override?: number | null
  pv_capacity_kwp: number
  pv_unit_cost_rmb_per_w: number
  pv_total_cost_wan_override?: number | null
  year1_effective_hours: number
  consumption_ratio_pct: number
  sell_price_rmb_per_kwh: number
  operation_years: number
  discount_rate_pct: number
  income_tax_rate_year_1_3_pct: number
  income_tax_rate_year_4_6_pct: number
  income_tax_rate_year_7_25_pct: number
  pv_power_kw?: number | null
  pv_tilt_degree?: number | null
  latitude?: number | null
  longitude?: number | null
  advanced: AdvancedInput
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
  source?: 'engine' | 'excel_reference'
}

export interface SensitivityMatrix {
  id: string
  title_key: string
  x_label: string
  y_label: string
  x_values: number[]
  y_values: number[]
  values: number[][]
  unit: string
  source?: 'engine' | 'excel_reference'
}

export interface ArtifactStatus {
  engine_status: string
  excel_status: string
  pv_status: string
  compare_status: string
  messages: string[]
}

export interface ImageArtifact {
  id: string
  title_key: string
  path: string
  relative_path: string
  status: string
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

export interface CurrencyContext {
  display_currency: 'USD'
  usd_to_rmb_exchange_rate: number
}

export interface ReportOutputBundle {
  investment_summary_table: DataTable
  generation_revenue_table: DataTable
  sensitivity_irr_vs_consumption: SensitivityMatrix
  sensitivity_irr_vs_weighted_price: SensitivityMatrix
  sensitivity_payback_vs_weighted_price: SensitivityMatrix
  pv_images: ImageArtifact[]
  artifacts: ArtifactStatus
  comparison_report: ComparisonEntry[]
  currency_context: CurrencyContext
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
