import { Table } from 'antd'
import { useTranslation } from 'react-i18next'

import type { DataTable } from '../types/api'

export function ResultTable({ table }: { table: DataTable }) {
  const { t } = useTranslation()

  const columns = table.columns.map((column) => ({
    title: t(`table.${column.key}`),
    dataIndex: ['values', column.key],
    key: column.key,
  }))

  return <Table bordered pagination={false} rowKey="key" columns={columns} dataSource={table.rows} />
}
