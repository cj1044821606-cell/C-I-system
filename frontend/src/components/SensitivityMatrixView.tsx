import type { ReactNode } from 'react'
import { Card, Space, Typography } from 'antd'
import { useTranslation } from 'react-i18next'

import type { SensitivityMatrix } from '../types/api'

const { Title } = Typography

function resolveAxisKey(label: string) {
  const known: Record<string, string> = {
    光伏消纳率: 'result.axis.consumption_ratio',
    '加权电价 (USD/kWh)': 'result.axis.weighted_price_usd_per_kwh',
    项目总价: 'result.axis.project_total_price',
    '项目总价 (USD/W)': 'result.axis.project_total_price_usd_per_w',
  }
  return known[label] ?? label
}

export function SensitivityMatrixView({
  matrix,
  sectionId,
  extra,
}: {
  matrix: SensitivityMatrix
  sectionId?: string
  extra?: ReactNode
}) {
  const { t, i18n } = useTranslation()
  const formatValue = (value: number) => {
    if (matrix.unit === '%') {
      return `${value.toFixed(2)}%`
    }
    if (matrix.unit === '年') {
      return `${value.toFixed(2)} ${t('unit.years')}`
    }
    return value.toFixed(4)
  }
  const xAxisLabel = t(resolveAxisKey(matrix.x_label)) === resolveAxisKey(matrix.x_label) ? matrix.x_label : t(resolveAxisKey(matrix.x_label))
  const yAxisLabel = t(resolveAxisKey(matrix.y_label)) === resolveAxisKey(matrix.y_label) ? matrix.y_label : t(resolveAxisKey(matrix.y_label))
  const displayUnit = matrix.unit === '年' && i18n.language === 'en-US' ? t('unit.years') : matrix.unit
  return (
    <Card className="panel-card" id={sectionId} extra={extra}>
      <Title level={5}>{t(matrix.title_key)}</Title>
      <Space size={24} wrap style={{ marginBottom: 12 }}>
        <Typography.Text type="secondary">
          {t('label.axis.y')}: {yAxisLabel}
        </Typography.Text>
        <Typography.Text type="secondary">
          {t('label.axis.x')}: {xAxisLabel}
        </Typography.Text>
        <Typography.Text type="secondary">
          {t('table.unit')}: {displayUnit}
        </Typography.Text>
      </Space>
      <div className="matrix-table">
        <table>
          <thead>
            <tr>
              <th>{yAxisLabel}</th>
              {matrix.x_values.map((value) => (
                <th key={value}>{value}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.y_values.map((rowLabel, rowIndex) => (
              <tr key={rowLabel}>
                <th>{rowLabel}</th>
                {matrix.values[rowIndex].map((value, columnIndex) => (
                  <td key={`${rowIndex}-${columnIndex}`}>{formatValue(value)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  )
}
