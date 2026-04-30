import { Button, Space } from 'antd'

export function ExportActions({
  onExportImage,
  onExportExcel,
  size = 'small',
}: {
  onExportImage: () => void
  onExportExcel: () => void
  size?: 'small' | 'middle' | 'large'
}) {
  return (
    <Space>
      <Button size={size} onClick={onExportImage}>
        导出图片
      </Button>
      <Button size={size} onClick={onExportExcel}>
        导出 Excel
      </Button>
    </Space>
  )
}
