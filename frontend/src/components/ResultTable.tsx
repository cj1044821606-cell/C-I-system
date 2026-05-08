import { Table } from 'antd'
import { useTranslation } from 'react-i18next'
import type { ReactNode } from 'react'

import type { DataTable } from '../types/api'

function resolveHeaderKey(labelKey: string) {
  const known: Record<string, string> = {
    序号: 'table.seq',
    项目: 'table.project',
    单位: 'table.unit',
    金额: 'table.amount',
    备注: 'table.note',
    年度: 'table.year',
    年发电量: 'table.generation_wan_kwh',
    '收入（含税）': 'table.revenue_wan_tax_included',
  }
  return known[labelKey] ?? labelKey
}

function translateUnit(value: unknown, language: string): ReactNode {
  const unitMap: Record<string, string> = {
    万美元: '10k USD',
    万度: '10k kWh',
    年: 'years',
    '%': '%',
  }
  if (typeof value !== 'string') {
    return value as ReactNode
  }
  return language === 'en-US' ? unitMap[value] ?? value : value
}

export function ResultTable({ table }: { table: DataTable }) {
  const { t, i18n } = useTranslation()

  const columns = table.columns.map((column) => ({
    title: t(resolveHeaderKey(column.label_key)) === resolveHeaderKey(column.label_key) ? column.label_key : t(resolveHeaderKey(column.label_key)),
    dataIndex: ['values', column.key],
    key: column.key,
    render: (value: unknown, row: { key: string; values: Record<string, string | number> }): ReactNode => {
      if (column.key === 'item') {
        const translated = t(`result.item.${row.key}`)
        return translated === `result.item.${row.key}` ? (value as ReactNode) : translated
      }
      if (column.key === 'year' && typeof value === 'string') {
        if (row.key === 'total') {
          return t('result.year.total')
        }
        const match = row.key.match(/^year-(\d+)$/)
        if (match) {
          return t('result.year.template', { year: match[1] })
        }
      }
      if (column.key === 'unit') {
        return translateUnit(value, i18n.language)
      }
      return value as ReactNode
    },
  }))

  return <Table bordered pagination={false} rowKey="key" columns={columns} dataSource={table.rows} />
}
