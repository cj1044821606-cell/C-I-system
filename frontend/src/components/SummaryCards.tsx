import { Card, Typography } from 'antd'
import { useTranslation } from 'react-i18next'

import type { SummaryMetric } from '../types/api'

const { Text } = Typography

export function SummaryCards({ metrics }: { metrics: SummaryMetric[] }) {
  const { t } = useTranslation()
  return (
    <div className="metric-grid">
      {metrics.map((metric) => (
        <Card key={metric.id} className="metric-item" bordered={false}>
          <Text className="metric-label">{t(metric.label_key)}</Text>
          <div className="metric-value">
            {metric.value}
            <span style={{ marginLeft: 6, fontSize: 12, color: '#56756b' }}>{metric.unit}</span>
          </div>
        </Card>
      ))}
    </div>
  )
}

