import { Alert, Button, Card, Collapse, Form, Input, InputNumber, List, Space, Typography, message } from 'antd'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { apiClient } from '../api/client'
import type { AdvancedInput, ProjectInput, ProjectSummary, ProjectVersion, ReportOutputBundle } from '../types/api'

const { Title, Text, Paragraph } = Typography

const USD_TO_RMB_DEFAULT = 7.2

function toUsdFromRmb(value: number) {
  return Number((value / USD_TO_RMB_DEFAULT).toFixed(6))
}

const initialAdvancedInput: AdvancedInput = {
  usd_to_rmb_exchange_rate: USD_TO_RMB_DEFAULT,
  diesel_price_rmb_per_l: toUsdFromRmb(5.05),
  diesel_generation_kwh_per_l: 3.5,
  grid_price_rmb_per_kwh: toUsdFromRmb(0.36),
  client_discharge_diesel_ratio_pct: 65,
  client_charge_pv_ratio_pct: 63.55,
  dry_season_days: 156,
  rainy_season_days: 209,
  first_year_degradation_pct: 2.5,
  year_2_10_degradation_pct: 0.55,
  year_11_25_degradation_pct: 0.55,
  depreciation_years: 10,
  residual_value_rate_pct: 5,
  equipment_vat_rate_pct: 7.5,
  construction_vat_rate_pct: 7.5,
  consulting_vat_rate_pct: 7.5,
  urban_maintenance_tax_pct: 0,
  education_surcharge_pct: 0,
  local_education_surcharge_pct: 0,
  national_subsidy_price_rmb_per_kwh: 0,
  national_subsidy_years: 20,
  national_subsidy_first_collect_year: 1,
  local_subsidy_price_rmb_per_kwh: 0,
  local_subsidy_years: 3,
  local_subsidy_first_collect_year: 1,
  fixed_asset_ratio_pct: 100,
  input_vat_credit_factor_pct: 0,
  annual_fixed_operating_expense_wan: 0,
  parking_capacity_mw: 0,
  roof_discount_pct: 100,
  parking_discount_pct: 100,
  voltage_level: '1-10kV',
  overhaul_cost_rmb_per_w: toUsdFromRmb(0.015),
  maintenance_cost_rmb_per_w: toUsdFromRmb(0.08),
  annual_opex_growth_pct: 0.5,
  manual_labor_cost_wan_per_year: 0,
  insurance_rate_pct: 0.2,
  financing_equity_ratio_pct: 30,
  financing_loan_ratio_pct: 80,
  financing_interest_rate_pct: 7,
  financing_term_years: 8,
  replacement_year: 11,
  replacement_material_cost_wan: toUsdFromRmb(20),
  replacement_depreciation_years: 10,
  replacement_residual_value_rate_pct: 5,
}

const initialInput: ProjectInput = {
  project_name: 'Pakistan PV + Storage C&I',
  storage_capacity_kwh: 200,
  storage_unit_cost_rmb_per_wh: toUsdFromRmb(2),
  storage_total_cost_wan_override: undefined,
  pv_capacity_kwp: 300,
  pv_unit_cost_rmb_per_w: toUsdFromRmb(2.5),
  pv_total_cost_wan_override: undefined,
  year1_effective_hours: 1700,
  consumption_ratio_pct: 80,
  sell_price_rmb_per_kwh: toUsdFromRmb(0.25),
  operation_years: 20,
  discount_rate_pct: 7,
  income_tax_rate_year_1_3_pct: 0,
  income_tax_rate_year_4_6_pct: 0,
  income_tax_rate_year_7_25_pct: 0,
  pv_power_kw: 300,
  pv_tilt_degree: 15,
  latitude: 33.6844,
  longitude: 73.0479,
  advanced: initialAdvancedInput,
}

const advancedGroups = [
  {
    key: 'price',
    titleKey: 'group.price',
    fields: [
      ['advanced', 'diesel_price_rmb_per_l'],
      ['advanced', 'diesel_generation_kwh_per_l'],
      ['advanced', 'grid_price_rmb_per_kwh'],
      ['advanced', 'client_discharge_diesel_ratio_pct'],
      ['advanced', 'client_charge_pv_ratio_pct'],
      ['advanced', 'dry_season_days'],
      ['advanced', 'rainy_season_days'],
      ['advanced', 'usd_to_rmb_exchange_rate'],
      ['advanced', 'roof_discount_pct'],
      ['advanced', 'parking_discount_pct'],
      ['advanced', 'parking_capacity_mw'],
      ['advanced', 'voltage_level'],
    ],
  },
  {
    key: 'operations',
    titleKey: 'group.operations',
    fields: [
      ['advanced', 'first_year_degradation_pct'],
      ['advanced', 'year_2_10_degradation_pct'],
      ['advanced', 'year_11_25_degradation_pct'],
      ['advanced', 'maintenance_cost_rmb_per_w'],
      ['advanced', 'overhaul_cost_rmb_per_w'],
      ['advanced', 'annual_opex_growth_pct'],
      ['advanced', 'annual_fixed_operating_expense_wan'],
      ['advanced', 'manual_labor_cost_wan_per_year'],
      ['advanced', 'insurance_rate_pct'],
      ['advanced', 'replacement_year'],
      ['advanced', 'replacement_material_cost_wan'],
      ['advanced', 'replacement_depreciation_years'],
      ['advanced', 'replacement_residual_value_rate_pct'],
    ],
  },
  {
    key: 'finance',
    titleKey: 'group.finance',
    fields: [
      ['advanced', 'depreciation_years'],
      ['advanced', 'residual_value_rate_pct'],
      ['advanced', 'equipment_vat_rate_pct'],
      ['advanced', 'construction_vat_rate_pct'],
      ['advanced', 'consulting_vat_rate_pct'],
      ['advanced', 'urban_maintenance_tax_pct'],
      ['advanced', 'education_surcharge_pct'],
      ['advanced', 'local_education_surcharge_pct'],
      ['advanced', 'fixed_asset_ratio_pct'],
      ['advanced', 'input_vat_credit_factor_pct'],
      ['advanced', 'financing_equity_ratio_pct'],
      ['advanced', 'financing_loan_ratio_pct'],
      ['advanced', 'financing_interest_rate_pct'],
      ['advanced', 'financing_term_years'],
    ],
  },
  {
    key: 'subsidy',
    titleKey: 'group.subsidy',
    fields: [
      ['advanced', 'national_subsidy_price_rmb_per_kwh'],
      ['advanced', 'national_subsidy_years'],
      ['advanced', 'national_subsidy_first_collect_year'],
      ['advanced', 'local_subsidy_price_rmb_per_kwh'],
      ['advanced', 'local_subsidy_years'],
      ['advanced', 'local_subsidy_first_collect_year'],
    ],
  },
] as const

const advancedLabelKeys: Record<keyof AdvancedInput, string> = {
  usd_to_rmb_exchange_rate: 'field.usd_to_rmb_exchange_rate',
  diesel_price_rmb_per_l: 'field.diesel_price_rmb_per_l',
  diesel_generation_kwh_per_l: 'field.diesel_generation_kwh_per_l',
  grid_price_rmb_per_kwh: 'field.grid_price_rmb_per_kwh',
  client_discharge_diesel_ratio_pct: 'field.client_discharge_diesel_ratio_pct',
  client_charge_pv_ratio_pct: 'field.client_charge_pv_ratio_pct',
  dry_season_days: 'field.dry_season_days',
  rainy_season_days: 'field.rainy_season_days',
  first_year_degradation_pct: 'field.first_year_degradation_pct',
  year_2_10_degradation_pct: 'field.year_2_10_degradation_pct',
  year_11_25_degradation_pct: 'field.year_11_25_degradation_pct',
  depreciation_years: 'field.depreciation_years',
  residual_value_rate_pct: 'field.residual_value_rate_pct',
  equipment_vat_rate_pct: 'field.equipment_vat_rate_pct',
  construction_vat_rate_pct: 'field.construction_vat_rate_pct',
  consulting_vat_rate_pct: 'field.consulting_vat_rate_pct',
  urban_maintenance_tax_pct: 'field.urban_maintenance_tax_pct',
  education_surcharge_pct: 'field.education_surcharge_pct',
  local_education_surcharge_pct: 'field.local_education_surcharge_pct',
  national_subsidy_price_rmb_per_kwh: 'field.national_subsidy_price_rmb_per_kwh',
  national_subsidy_years: 'field.national_subsidy_years',
  national_subsidy_first_collect_year: 'field.national_subsidy_first_collect_year',
  local_subsidy_price_rmb_per_kwh: 'field.local_subsidy_price_rmb_per_kwh',
  local_subsidy_years: 'field.local_subsidy_years',
  local_subsidy_first_collect_year: 'field.local_subsidy_first_collect_year',
  fixed_asset_ratio_pct: 'field.fixed_asset_ratio_pct',
  input_vat_credit_factor_pct: 'field.input_vat_credit_factor_pct',
  annual_fixed_operating_expense_wan: 'field.annual_fixed_operating_expense_wan',
  parking_capacity_mw: 'field.parking_capacity_mw',
  roof_discount_pct: 'field.roof_discount_pct',
  parking_discount_pct: 'field.parking_discount_pct',
  voltage_level: 'field.voltage_level',
  overhaul_cost_rmb_per_w: 'field.overhaul_cost_rmb_per_w',
  maintenance_cost_rmb_per_w: 'field.maintenance_cost_rmb_per_w',
  annual_opex_growth_pct: 'field.annual_opex_growth_pct',
  manual_labor_cost_wan_per_year: 'field.manual_labor_cost_wan_per_year',
  insurance_rate_pct: 'field.insurance_rate_pct',
  financing_equity_ratio_pct: 'field.financing_equity_ratio_pct',
  financing_loan_ratio_pct: 'field.financing_loan_ratio_pct',
  financing_interest_rate_pct: 'field.financing_interest_rate_pct',
  financing_term_years: 'field.financing_term_years',
  replacement_year: 'field.replacement_year',
  replacement_material_cost_wan: 'field.replacement_material_cost_wan',
  replacement_depreciation_years: 'field.replacement_depreciation_years',
  replacement_residual_value_rate_pct: 'field.replacement_residual_value_rate_pct',
}

type InputFormValues = ProjectInput & { version_name: string; note: string }

interface InputPageProps {
  project: ProjectSummary | null
  onProjectChange: (project: ProjectSummary) => void
  onResultChange: (result: ReportOutputBundle) => void
}

export function InputPage({ project, onProjectChange, onResultChange }: InputPageProps) {
  const { t } = useTranslation()
  const [form] = Form.useForm<InputFormValues>()
  const [running, setRunning] = useState(false)
  const [runningSlow, setRunningSlow] = useState(false)
  const [versions, setVersions] = useState<ProjectVersion[]>([])
  const [projects, setProjects] = useState<ProjectSummary[]>([])

  const loadProjects = async () => {
    const list = await apiClient.listProjects()
    setProjects(list)
  }

  const loadVersions = async (projectId: string) => {
    const list = await apiClient.listVersions(projectId)
    setVersions(list)
  }

  useEffect(() => {
    form.setFieldsValue({
      ...initialInput,
      version_name: `v${new Date().toISOString().slice(0, 16).replace('T', '-')}`,
      note: 'V2 backend switched to Pakistan PV + storage model with PV capture and USD display',
    })
  }, [form])

  useEffect(() => {
    void loadProjects()
  }, [])

  useEffect(() => {
    if (!project) {
      return
    }
    void loadVersions(project.project_id)
  }, [project])

  useEffect(() => {
    if (!running) {
      setRunningSlow(false)
      return
    }
    const timer = window.setTimeout(() => {
      setRunningSlow(true)
    }, 10000)
    return () => window.clearTimeout(timer)
  }, [running])

  const onFinish = async (values: InputFormValues) => {
    setRunning(true)
    try {
      const projectRecord = project ?? (await apiClient.createProject(values.project_name))
      onProjectChange(projectRecord)
      const inputPayload: ProjectInput = {
        ...values,
        advanced: {
          ...initialAdvancedInput,
          ...values.advanced,
        },
      }
      const version = await apiClient.createVersion(projectRecord.project_id, values.version_name, values.note, inputPayload)
      await apiClient.runVersion(projectRecord.project_id, version.version_id, 'full')
      const result = await apiClient.getResult(projectRecord.project_id, version.version_id)
      onResultChange(result)
      await loadVersions(projectRecord.project_id)
      await loadProjects()
      message.success(t('message.run_success'))
    } catch (error) {
      message.error(error instanceof Error ? error.message : t('message.run_failed'))
    } finally {
      setRunning(false)
    }
  }

  const loadVersionResult = async (version: ProjectVersion) => {
    try {
      const result = await apiClient.getResult(version.project_id, version.version_id)
      onResultChange(result)
      form.setFieldsValue({
        ...version.input,
        version_name: version.version_name,
        note: version.note,
      })
      message.success(t('message.load_success'))
    } catch (error) {
      message.error(error instanceof Error ? error.message : t('message.load_failed'))
    }
  }

  const switchProject = async (projectRecord: ProjectSummary) => {
    onProjectChange(projectRecord)
    await loadVersions(projectRecord.project_id)
    message.success(t('message.switch_success'))
  }

  const renderNumberField = (name: string | readonly string[], label: string, required = true) => {
    const itemKey = Array.isArray(name) ? name.join('.') : name
    return (
      <Form.Item key={String(itemKey)} name={name as never} label={label} rules={required ? [{ required: true }] : []}>
        <InputNumber style={{ width: '100%' }} />
      </Form.Item>
    )
  }

  const renderTextField = (name: string | readonly string[], label: string, required = true) => {
    const itemKey = Array.isArray(name) ? name.join('.') : name
    return (
      <Form.Item key={String(itemKey)} name={name as never} label={label} rules={required ? [{ required: true }] : []}>
        <Input />
      </Form.Item>
    )
  }

  return (
    <div className="top-layout">
      <Card className="panel-card input-panel-card input-zone">
        <Title level={4}>{t('section.input_v2')}</Title>
        <Paragraph type="secondary">{t('input.description')}</Paragraph>
        <Alert
          type="success"
          showIcon
          style={{ marginBottom: 16 }}
          message={t('input.ready.title')}
          description={t('input.ready.desc')}
        />
        {running ? (
          <Alert
            type="info"
            showIcon
            style={{ marginBottom: 16 }}
            message={t('run.progress.title')}
            description={runningSlow ? t('run.progress.slow') : t('run.progress.fast')}
          />
        ) : null}
        <Form form={form} layout="vertical" onFinish={onFinish}>
          <Card size="small" title={t('section.core_inputs')} style={{ marginBottom: 16 }}>
            <div className="input-section-grid">
              {renderTextField('project_name', t('field.project_name'))}
              {renderTextField('version_name', t('form.version_name'))}
              {renderNumberField('storage_capacity_kwh', t('field.storage_capacity_kwh'))}
              {renderNumberField('storage_unit_cost_rmb_per_wh', t('field.storage_unit_cost_rmb_per_wh'))}
              {renderNumberField('storage_total_cost_wan_override', t('field.storage_total_cost_wan_override'), false)}
              {renderNumberField('pv_capacity_kwp', t('field.pv_capacity_kwp'))}
              {renderNumberField('pv_unit_cost_rmb_per_w', t('field.pv_unit_cost_rmb_per_w'))}
              {renderNumberField('pv_total_cost_wan_override', t('field.pv_total_cost_wan_override'), false)}
              {renderNumberField('year1_effective_hours', t('field.year1_effective_hours'))}
              {renderNumberField('consumption_ratio_pct', t('field.consumption_ratio_pct'))}
              {renderNumberField('sell_price_rmb_per_kwh', t('field.sell_price_rmb_per_kwh'))}
              {renderNumberField('operation_years', t('field.operation_years'))}
              {renderNumberField('discount_rate_pct', t('field.discount_rate_pct_v2'))}
              {renderNumberField('income_tax_rate_year_1_3_pct', t('field.income_tax_rate_year_1_3_pct'))}
              {renderNumberField('income_tax_rate_year_4_6_pct', t('field.income_tax_rate_year_4_6_pct'))}
              {renderNumberField('income_tax_rate_year_7_25_pct', t('field.income_tax_rate_year_7_25_pct'))}
            </div>
            <Form.Item name="note" label={t('form.note')}>
              <Input.TextArea rows={3} />
            </Form.Item>
          </Card>

          <Card size="small" title={t('section.pv_simulation')} style={{ marginBottom: 16 }}>
            <div className="input-section-grid">
              {renderNumberField('pv_power_kw', t('field.pv_power_kw_sim'))}
              {renderNumberField('pv_tilt_degree', t('field.pv_tilt_degree_sim'))}
              {renderNumberField('latitude', t('field.latitude'))}
              {renderNumberField('longitude', t('field.longitude'))}
            </div>
          </Card>

          <Collapse
            items={advancedGroups.map((group) => ({
              key: group.key,
              label: t(group.titleKey),
              children: (
                <div className="input-section-grid">
                  {group.fields.map((fieldPath) => {
                    const key = fieldPath[1] as keyof AdvancedInput
                    return key === 'voltage_level'
                      ? renderTextField(fieldPath, t(advancedLabelKeys[key]))
                      : renderNumberField(fieldPath, t(advancedLabelKeys[key]))
                  })}
                </div>
              ),
            }))}
            style={{ marginBottom: 16 }}
          />

          <div className="input-submit-bar">
            <Button type="primary" htmlType="submit" loading={running} size="large">
              {t('action.run_v2')}
            </Button>
          </div>
        </Form>
      </Card>

      <Card className="panel-card history-zone">
        <Title level={4}>{t('section.history')}</Title>
        <Space align="center" style={{ width: '100%', justifyContent: 'space-between', marginBottom: 12 }}>
          <Text strong>{t('section.project_list')}</Text>
          <Button size="small" onClick={() => void loadProjects()}>
            {t('action.refresh')}
          </Button>
        </Space>
        <List
          className="version-list"
          itemLayout="horizontal"
          dataSource={projects}
          locale={{ emptyText: t('placeholder.no_project') }}
          renderItem={(item) => (
            <List.Item actions={[<Button key="use" size="small" onClick={() => void switchProject(item)}>{t('action.switch')}</Button>]}>
              <List.Item.Meta title={item.project_name} description={new Date(item.created_at).toLocaleString()} />
            </List.Item>
          )}
        />

        <Title level={5} style={{ marginTop: 20 }}>
          {t('section.current_versions')}
        </Title>
        <List
          className="version-list"
          itemLayout="horizontal"
          dataSource={versions}
          locale={{ emptyText: t('placeholder.no_version') }}
          renderItem={(item) => (
            <List.Item actions={[<Button key="load" size="small" onClick={() => void loadVersionResult(item)}>{t('action.load_result')}</Button>]}>
              <List.Item.Meta title={item.version_name} description={`${new Date(item.created_at).toLocaleString()} | ${item.note || '无备注'}`} />
            </List.Item>
          )}
        />
      </Card>
    </div>
  )
}
