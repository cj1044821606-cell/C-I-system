import { Alert, Button, Card, Empty, List, Space, Typography, message } from 'antd'
import { useTranslation } from 'react-i18next'

import { ExportActions } from '../components/ExportActions'
import { ResultTable } from '../components/ResultTable'
import { SensitivityMatrixView } from '../components/SensitivityMatrixView'
import { SummaryCards } from '../components/SummaryCards'
import type { ReportOutputBundle } from '../types/api'
import {
  exportDataTableAsExcel,
  exportMatrixAsExcel,
  exportPvImagesAsZip,
  exportResultBundleAsExcel,
  exportResultBundleAsImages,
  exportResultBundleAsPdf,
  exportSectionAsImage,
  type ExportSection,
} from '../utils/export'

const { Title, Paragraph, Text } = Typography

const SECTION_IDS = {
  summary: 'result-summary-section',
  investment: 'result-investment-section',
  discharge: 'result-discharge-section',
  sensitivityCost: 'result-sensitivity-cost-section',
  sensitivitySpread: 'result-sensitivity-spread-section',
  pv: 'result-pv-section',
  status: 'result-status-section',
  comparison: 'result-comparison-section',
}

function getPvMessages(result: ReportOutputBundle) {
  return result.artifacts.messages.filter((item) => {
    const normalized = item.toLowerCase()
    return normalized.includes('pv') || normalized.includes('global solar atlas') || normalized.includes('detail')
  })
}

function getPvReasonText(result: ReportOutputBundle) {
  if (result.artifacts.pv_status === 'skipped') {
    return '本次结果没有执行网页截图流程，通常是因为当前运行模式不是 full 或 pv_only。'
  }
  if (result.artifacts.pv_status === 'capture_failed') {
    return '网页截图流程已经执行，但目标网站或浏览器自动化中途失败，所以没有生成图片。'
  }
  return '当前没有可展示的 PV 图片，请查看下面的状态信息和诊断日志。'
}

export function ResultPage({ result }: { result: ReportOutputBundle | null }) {
  const { t } = useTranslation()

  if (!result) {
    return (
      <Card className="panel-card">
        <Empty description={t('placeholder.result')} />
      </Card>
    )
  }

  const fileBaseName = `${result.version_manifest.version_name}-${result.version_manifest.project_id}`
  const allSections: ExportSection[] = [
    { id: SECTION_IDS.summary, fileBaseName: 'summary' },
    { id: SECTION_IDS.investment, fileBaseName: 'investment-summary' },
    { id: SECTION_IDS.discharge, fileBaseName: 'discharge-revenue' },
    { id: SECTION_IDS.sensitivityCost, fileBaseName: 'sensitivity-cost-days' },
    { id: SECTION_IDS.sensitivitySpread, fileBaseName: 'sensitivity-spread-days' },
    { id: SECTION_IDS.pv, fileBaseName: 'pv-images' },
    { id: SECTION_IDS.status, fileBaseName: 'adapter-status' },
    { id: SECTION_IDS.comparison, fileBaseName: 'comparison-report' },
  ]
  const pvMessages = getPvMessages(result)

  const handleAction = async (action: () => Promise<void> | void, successText: string) => {
    try {
      await action()
      message.success(successText)
    } catch (error) {
      message.error(error instanceof Error ? error.message : 'Export failed')
    }
  }

  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Card
        className="panel-card"
        id={SECTION_IDS.summary}
        extra={
          <Space wrap>
            <Button
              onClick={() =>
                void handleAction(
                  () => exportResultBundleAsImages(result, allSections, `${fileBaseName}-all-images`),
                  '已导出全部图片包',
                )
              }
            >
              一键导出图片
            </Button>
            <Button
              onClick={() =>
                void handleAction(() => exportResultBundleAsExcel(result, t, `${fileBaseName}-delivery`), '已导出交付版 Excel')
              }
            >
              一键导出 Excel
            </Button>
            <Button
              onClick={() =>
                void handleAction(() => exportResultBundleAsPdf(result, t, `${fileBaseName}-delivery`), '已导出交付版 PDF')
              }
            >
              一键导出 PDF
            </Button>
          </Space>
        }
      >
        <Title level={4}>{t('section.result')}</Title>
        <Paragraph>
          <Text strong>{result.version_manifest.version_name}</Text>
          <Text type="secondary">
            {' '}
            | {new Date(result.version_manifest.created_at).toLocaleString()} | {result.version_manifest.note}
          </Text>
        </Paragraph>
        <SummaryCards metrics={result.summary_metrics} />
      </Card>

      <Card
        className="panel-card"
        id={SECTION_IDS.investment}
        extra={
          <ExportActions
            onExportImage={() =>
              void handleAction(() => exportSectionAsImage(SECTION_IDS.investment, `${fileBaseName}-investment`), '已导出投资汇总图片')
            }
            onExportExcel={() =>
              void handleAction(
                () => exportDataTableAsExcel(result.investment_summary_table, t, `${fileBaseName}-investment`),
                '已导出投资汇总 Excel',
              )
            }
          />
        }
      >
        <Title level={5}>{t('section.investment_table')}</Title>
        <ResultTable table={result.investment_summary_table} />
      </Card>

      <Card
        className="panel-card"
        id={SECTION_IDS.discharge}
        extra={
          <ExportActions
            onExportImage={() =>
              void handleAction(() => exportSectionAsImage(SECTION_IDS.discharge, `${fileBaseName}-discharge`), '已导出收益表图片')
            }
            onExportExcel={() =>
              void handleAction(
                () => exportDataTableAsExcel(result.discharge_revenue_table, t, `${fileBaseName}-discharge`),
                '已导出收益表 Excel',
              )
            }
          />
        }
      >
        <Title level={5}>{t('section.discharge_table')}</Title>
        <ResultTable table={result.discharge_revenue_table} />
      </Card>

      <SensitivityMatrixView
        matrix={result.sensitivity_matrix_cost_vs_days}
        sectionId={SECTION_IDS.sensitivityCost}
        extra={
          <ExportActions
            onExportImage={() =>
              void handleAction(
                () => exportSectionAsImage(SECTION_IDS.sensitivityCost, `${fileBaseName}-sensitivity-cost`),
                '已导出敏感性图片',
              )
            }
            onExportExcel={() =>
              void handleAction(
                () => exportMatrixAsExcel(result.sensitivity_matrix_cost_vs_days, t, `${fileBaseName}-sensitivity-cost`),
                '已导出敏感性 Excel',
              )
            }
          />
        }
      />

      <SensitivityMatrixView
        matrix={result.sensitivity_matrix_spread_vs_days}
        sectionId={SECTION_IDS.sensitivitySpread}
        extra={
          <ExportActions
            onExportImage={() =>
              void handleAction(
                () => exportSectionAsImage(SECTION_IDS.sensitivitySpread, `${fileBaseName}-sensitivity-spread`),
                '已导出敏感性图片',
              )
            }
            onExportExcel={() =>
              void handleAction(
                () => exportMatrixAsExcel(result.sensitivity_matrix_spread_vs_days, t, `${fileBaseName}-sensitivity-spread`),
                '已导出敏感性 Excel',
              )
            }
          />
        }
      />

      <Card
        className="panel-card"
        id={SECTION_IDS.pv}
        extra={
          <Space wrap>
            <Button
              onClick={() => void handleAction(() => exportSectionAsImage(SECTION_IDS.pv, `${fileBaseName}-pv-section`), '已导出 PV 区域图片')}
            >
              导出区域图片
            </Button>
            <Button
              onClick={() => void handleAction(() => exportPvImagesAsZip(result.pv_images, `${fileBaseName}-pv-images`), '已导出原始截图 ZIP')}
            >
              导出原始截图 ZIP
            </Button>
          </Space>
        }
      >
        <Title level={5}>{t('section.pv_images')}</Title>
        {result.pv_images.length === 0 ? (
          <Space direction="vertical" style={{ width: '100%' }} size={12} className="pv-empty-state">
            <Alert
              type={result.artifacts.pv_status === 'capture_failed' ? 'warning' : 'info'}
              showIcon
              message={`PV 状态：${result.artifacts.pv_status}`}
              description={getPvReasonText(result)}
            />
            {pvMessages.length > 0 ? (
              <List size="small" bordered dataSource={pvMessages} renderItem={(item) => <List.Item>{item}</List.Item>} />
            ) : null}
          </Space>
        ) : (
          <div className="image-grid">
            {result.pv_images.map((image) => {
              const imageUrl = `http://127.0.0.1:8000/runs/${image.relative_path.replaceAll('\\', '/')}`
              return (
                <div key={image.id} className="image-card">
                  <img alt={image.id} crossOrigin="anonymous" src={imageUrl} />
                  <div style={{ padding: 12 }}>
                    <Text strong>{image.id}</Text>
                    <br />
                    <Text type="secondary">{image.status}</Text>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </Card>

      <Card className="panel-card" id={SECTION_IDS.status}>
        <Title level={5}>Adapter Status</Title>
        <List
          dataSource={[
            `${t('status.engine')}: ${result.artifacts.engine_status}`,
            `${t('status.excel')}: ${result.artifacts.excel_status}`,
            `PV Adapter: ${result.artifacts.pv_status}`,
            `Compare Status: ${result.artifacts.compare_status}`,
            ...result.artifacts.messages,
          ]}
          renderItem={(item) => <List.Item>{item}</List.Item>}
        />
      </Card>

      <Card className="panel-card" id={SECTION_IDS.comparison}>
        <Title level={5}>Excel Comparison Report</Title>
        <List
          dataSource={result.comparison_report}
          renderItem={(item) => (
            <List.Item>
              <Text strong>{item.label}</Text>
              <Text type="secondary">
                {' '}
                | engine={item.engine_value ?? 'N/A'} | excel={item.excel_value ?? 'N/A'} | delta={item.delta ?? 'N/A'} | status=
                {item.status}
              </Text>
            </List.Item>
          )}
        />
      </Card>
    </Space>
  )
}
