import { Alert, Button, Card, Form, Input, InputNumber, List, Space, Typography, message } from 'antd'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { apiClient } from '../api/client'
import type { ProjectInput, ProjectSummary, ProjectVersion, ReportOutputBundle } from '../types/api'

const { Title, Text } = Typography

const initialInput: ProjectInput = {
  project_name: 'Ethiopia Factory ESS',
  capacity_kwh: 500,
  pcs_kw: 300,
  annual_run_days: 130,
  first_year_run_days: 345,
  build_unit_cost_per_wh: 1.67,
  spread_price: 2.0,
  revenue_share_ratio: 0,
  enterprise_income_tax_rate: 0,
  discount_rate: 0.07,
  spread_income_tax_rate: 0,
  weighted_charge_price: 0.24,
  weighted_discharge_price: 2.24,
  project_years: 10,
  daily_cycles: 2,
  charge_efficiency: 0.93,
  discharge_efficiency: 0.93,
  depth_of_discharge: 0.9,
  annual_operation_fee_per_wh: 0.015,
  loan_ratio: 0.7,
  loan_years: 8,
  loan_interest_rate: 0.04,
  residual_value_rate: 0.03,
  pv_power_kw: 125,
  pv_tilt_degree: 10,
  latitude: 6.59651,
  longitude: 3.34205,
}

const fieldGroups: Array<{
  key: string
  title: string
  fields: Array<keyof ProjectInput | 'version_name' | 'note'>
}> = [
  {
    key: 'meta',
    title: '方案与版本',
    fields: ['project_name', 'version_name', 'note'],
  },
  {
    key: 'economy',
    title: '经济测算输入',
    fields: [
      'capacity_kwh',
      'pcs_kw',
      'annual_run_days',
      'first_year_run_days',
      'build_unit_cost_per_wh',
      'spread_price',
      'revenue_share_ratio',
      'weighted_charge_price',
      'weighted_discharge_price',
    ],
  },
  {
    key: 'finance',
    title: '财务与设备参数',
    fields: [
      'enterprise_income_tax_rate',
      'discount_rate',
      'spread_income_tax_rate',
      'project_years',
      'daily_cycles',
      'annual_operation_fee_per_wh',
      'loan_ratio',
      'loan_years',
      'loan_interest_rate',
      'residual_value_rate',
      'charge_efficiency',
      'discharge_efficiency',
      'depth_of_discharge',
    ],
  },
  {
    key: 'pv',
    title: 'PV 仿真输入',
    fields: ['pv_power_kw', 'pv_tilt_degree', 'latitude', 'longitude'],
  },
]

interface InputPageProps {
  project: ProjectSummary | null
  onProjectChange: (project: ProjectSummary) => void
  onResultChange: (result: ReportOutputBundle) => void
}

export function InputPage({ project, onProjectChange, onResultChange }: InputPageProps) {
  const { t } = useTranslation()
  const [form] = Form.useForm<ProjectInput & { version_name: string; note: string }>()
  const [running, setRunning] = useState(false)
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
      note: 'Initial scaffold run',
    })
  }, [form])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadProjects()
    }, 0)
    return () => {
      window.clearTimeout(timer)
    }
  }, [])

  useEffect(() => {
    if (!project) {
      return
    }
    let active = true
    void (async () => {
      const list = await apiClient.listVersions(project.project_id)
      if (active) {
        setVersions(list)
      }
    })()
    return () => {
      active = false
    }
  }, [project])

  const onFinish = async (values: ProjectInput & { version_name: string; note: string }) => {
    setRunning(true)
    try {
      const projectRecord = project ?? (await apiClient.createProject(values.project_name))
      onProjectChange(projectRecord)
      const inputPayload: ProjectInput = { ...initialInput, ...values }
      const version = await apiClient.createVersion(projectRecord.project_id, values.version_name, values.note, inputPayload)
      await apiClient.runVersion(projectRecord.project_id, version.version_id, 'full')
      const result = await apiClient.getResult(projectRecord.project_id, version.version_id)
      onResultChange(result)
      await loadVersions(projectRecord.project_id)
      await loadProjects()
      message.success('Run completed')
    } catch (error) {
      message.error(error instanceof Error ? error.message : 'Run failed')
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
      message.success('Result loaded')
    } catch (error) {
      message.error(error instanceof Error ? error.message : 'Load failed')
    }
  }

  const switchProject = async (projectRecord: ProjectSummary) => {
    try {
      onProjectChange(projectRecord)
      await loadVersions(projectRecord.project_id)
      message.success('Project loaded')
    } catch (error) {
      message.error(error instanceof Error ? error.message : 'Load project failed')
    }
  }

  const renderField = (field: keyof ProjectInput | 'version_name' | 'note') => {
    if (field === 'note') {
      return (
        <Form.Item key={field} name={field} label={t('form.note')} className="input-emphasis-item">
          <Input.TextArea rows={3} />
        </Form.Item>
      )
    }

    const label = field === 'version_name' ? t('form.version_name') : t(`field.${field}`)
    const sampleValue = field === 'version_name' ? '' : initialInput[field as keyof ProjectInput]
    return (
      <Form.Item key={field} name={field} label={label} rules={[{ required: true }]} className="input-emphasis-item">
        {typeof sampleValue === 'string' || field === 'version_name' ? <Input /> : <InputNumber style={{ width: '100%' }} />}
      </Form.Item>
    )
  }

  return (
    <div className="top-layout">
      <Card className="panel-card input-panel-card input-zone">
        <Title level={4}>输入变量</Title>
        <Alert
          type="warning"
          showIcon
          style={{ marginBottom: 16 }}
          message="请先确认这些高亮输入，当前它们会直接驱动 Excel 参考、网站截图和最终导出结果。"
        />
        <Form form={form} layout="vertical" onFinish={onFinish} className="input-form-highlight">
          <div className="input-section-grid">
            {fieldGroups.map((group) => (
              <Card key={group.key} size="small" className={`input-subcard input-subcard-${group.key}`} title={group.title}>
                  {group.fields.map(renderField)}
              </Card>
            ))}
          </div>
          <div className="input-submit-bar">
            <Button type="primary" htmlType="submit" loading={running} size="large">
              {t('action.run')}
            </Button>
          </div>
        </Form>
      </Card>

      <Card className="panel-card history-zone">
        <Title level={4}>历史记录</Title>
        <Space align="center" style={{ width: '100%', justifyContent: 'space-between', marginBottom: 12 }}>
          <Text strong>项目</Text>
          <Button size="small" onClick={() => void loadProjects()}>
            {t('action.refresh')}
          </Button>
        </Space>
        <List
          className="version-list"
          itemLayout="horizontal"
          dataSource={projects}
          locale={{ emptyText: '还没有历史项目。' }}
          renderItem={(item) => (
            <List.Item
              actions={[
                <Button key="use" size="small" onClick={() => void switchProject(item)}>
                  切换
                </Button>,
              ]}
            >
              <List.Item.Meta title={item.project_name} description={new Date(item.created_at).toLocaleString()} />
            </List.Item>
          )}
        />

        <div className="history-divider" />

        <Space align="center" style={{ width: '100%', justifyContent: 'space-between', marginBottom: 12 }}>
          <Text strong>{t('section.versions')}</Text>
          {project ? (
            <Button size="small" onClick={() => void loadVersions(project.project_id)}>
              {t('action.refresh')}
            </Button>
          ) : null}
        </Space>
        {!project ? (
          <Text type="secondary">先选择一个项目或先运行一次方案。</Text>
        ) : (
          <List
            className="version-list"
            itemLayout="horizontal"
            dataSource={versions}
            locale={{ emptyText: '当前项目还没有历史版本。' }}
            renderItem={(version) => (
              <List.Item
                actions={[
                  <Button key="load" size="small" onClick={() => void loadVersionResult(version)}>
                    {t('action.load_result')}
                  </Button>,
                ]}
              >
                <List.Item.Meta
                  title={version.version_name}
                  description={`${new Date(version.created_at).toLocaleString()} | ${version.note || 'No note'}`}
                />
              </List.Item>
            )}
          />
        )}
      </Card>
    </div>
  )
}
