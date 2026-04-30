import type { ReactNode } from 'react'
import { Card, Typography } from 'antd'
import { useTranslation } from 'react-i18next'

import type { SensitivityMatrix } from '../types/api'

const { Title } = Typography

export function SensitivityMatrixView({
  matrix,
  sectionId,
  extra,
}: {
  matrix: SensitivityMatrix
  sectionId?: string
  extra?: ReactNode
}) {
  const { t } = useTranslation()
  return (
    <Card className="panel-card" id={sectionId} extra={extra}>
      <Title level={5}>{t(matrix.title_key)}</Title>
      <div className="matrix-table">
        <table>
          <thead>
            <tr>
              <th>{matrix.y_label}</th>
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
                  <td key={`${rowIndex}-${columnIndex}`}>{(value * 100).toFixed(2)}%</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  )
}
