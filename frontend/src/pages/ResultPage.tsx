import { Alert, Button, Card, Empty, Image, List, Space, Tag, Typography, message } from 'antd'
import { useTranslation } from 'react-i18next'

import { resolveBackendUrl } from '../api/client'
import { ExportActions } from '../components/ExportActions'
import { ResultTable } from '../components/ResultTable'
import { SensitivityMatrixView } from '../components/SensitivityMatrixView'
import type { ComparisonEntry, ReportOutputBundle } from '../types/api'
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
  generation: 'result-generation-section',
  investment: 'result-investment-section',
  sensitivityConsumption: 'result-sensitivity-consumption-section',
  sensitivityWeightedPrice: 'result-sensitivity-weighted-price-section',
  sensitivityPayback: 'result-sensitivity-payback-section',
  pvImages: 'result-pv-images-section',
  status: 'result-status-section',
  comparison: 'result-comparison-section',
}

const MATRIX_LOOKUP_KEYS = {
  sensitivity_irr_vs_consumption: 'sensitivity_irr_vs_consumption',
  sensitivity_irr_vs_weighted_price: 'sensitivity_irr_vs_weighted_price',
  sensitivity_payback_vs_weighted_price: 'sensitivity_payback_vs_weighted_price',
} as const

function getSummaryCards(result: ReportOutputBundle) {
  const rows = result.investment_summary_table.rows
  const keys = ['total_investment', 'project_irr', 'project_static_payback', 'project_dynamic_payback', 'equity_irr']
  return rows.filter((row) => keys.includes(row.key))
}

function comparisonColor(status: ComparisonEntry['status']) {
  if (status === 'match') {
    return 'success'
  }
  if (status === 'warning') {
    return 'warning'
  }
  if (status === 'mismatch') {
    return 'error'
  }
  return 'default'
}

function useStatusHelpers() {
  const { t, i18n } = useTranslation()

  const statusLabel = (scope: 'engine' | 'excel' | 'pv' | 'compare', value: string) => {
    const key = `status.${scope}.${value}`
    const translated = t(key)
    return translated === key ? value : translated
  }

  const comparisonStatusLabel = (value: ComparisonEntry['status']) => {
    const key = `status.${value}`
    const translated = t(key)
    return translated === key ? value : translated
  }

  const translateUnit = (value: unknown) => {
    if (typeof value !== 'string' || i18n.language !== 'en-US') {
      return value
    }
    const unitMap: Record<string, string> = {
      万美元: t('unit.ten_thousand_usd'),
      万度: t('unit.ten_thousand_kwh'),
      年: t('unit.years'),
      '%': '%',
    }
    return unitMap[value] ?? value
  }

  return { t, i18n, statusLabel, comparisonStatusLabel, translateUnit }
}

export function ResultPage({ result }: { result: ReportOutputBundle | null }) {
  const { t, statusLabel, comparisonStatusLabel, translateUnit } = useStatusHelpers()
  if (!result) {
    return (
      <Card className="panel-card">
        <Empty description={t('placeholder.no_result_v2')} />
      </Card>
    )
  }

  const fileBaseName = `${result.version_manifest.version_name}-${result.version_manifest.project_id}`
  const pvImages = result.pv_images ?? []
  const currencyContext = result.currency_context ?? { display_currency: 'USD', usd_to_rmb_exchange_rate: 7.2 }
  const allSections: ExportSection[] = [
    { id: SECTION_IDS.summary, fileBaseName: 'summary' },
    { id: SECTION_IDS.investment, fileBaseName: 'investment-summary' },
    { id: SECTION_IDS.generation, fileBaseName: 'generation-revenue' },
    { id: SECTION_IDS.sensitivityConsumption, fileBaseName: 'irr-vs-consumption' },
    { id: SECTION_IDS.sensitivityWeightedPrice, fileBaseName: 'irr-vs-weighted-price' },
    { id: SECTION_IDS.sensitivityPayback, fileBaseName: 'payback-vs-weighted-price' },
    { id: SECTION_IDS.pvImages, fileBaseName: 'pv-images' },
    { id: SECTION_IDS.status, fileBaseName: 'run-status' },
    { id: SECTION_IDS.comparison, fileBaseName: 'comparison' },
  ]
  const summaryCards = getSummaryCards(result)
  const matrixLookup = {
    [MATRIX_LOOKUP_KEYS.sensitivity_irr_vs_consumption]: result.sensitivity_irr_vs_consumption,
    [MATRIX_LOOKUP_KEYS.sensitivity_irr_vs_weighted_price]: result.sensitivity_irr_vs_weighted_price,
    [MATRIX_LOOKUP_KEYS.sensitivity_payback_vs_weighted_price]: result.sensitivity_payback_vs_weighted_price,
  }

  const resolveAxisLabel = (label: string) => {
    const known: Record<string, string> = {
      光伏消纳率: 'result.axis.consumption_ratio',
      '加权电价 (USD/kWh)': 'result.axis.weighted_price_usd_per_kwh',
      项目总价: 'result.axis.project_total_price',
      '项目总价 (USD/W)': 'result.axis.project_total_price_usd_per_w',
    }
    const key = known[label]
    if (!key) {
      return label
    }
    const translated = t(key)
    return translated === key ? label : translated
  }

  const resolveSummaryLabel = (rowKey: string, fallback: string) => {
    const key = `result.item.${rowKey}`
    const translated = t(key)
    return translated === key ? fallback : translated
  }

  const resolveComparisonLabel = (item: ComparisonEntry) => {
    if (item.category === 'summary') {
      const key = `result.compare.${item.target_id}`
      const translated = t(key)
      return translated === key ? item.label : translated
    }

    if (item.category === 'generation_table') {
      const match = item.target_id.match(/^year-(\d+)$/)
      const yearLabel = match ? t('result.year.template', { year: match[1] }) : item.label
      return t('result.compare.generation_year_template', { yearLabel })
    }

    if (item.category === 'sensitivity') {
      const match = item.target_id.match(/^(sensitivity_[^:]+):(\d+):(\d+)$/)
      if (!match) {
        return item.label
      }
      const [, matrixId, rowIndexText, columnIndexText] = match
      const matrix = matrixLookup[matrixId as keyof typeof matrixLookup]
      if (!matrix) {
        return item.label
      }
      const rowIndex = Number(rowIndexText)
      const columnIndex = Number(columnIndexText)
      return t('result.compare.matrix_point_template', {
        matrixTitle: t(matrix.title_key),
        yAxis: resolveAxisLabel(matrix.y_label),
        xAxis: resolveAxisLabel(matrix.x_label),
        yValue: matrix.y_values[rowIndex],
        xValue: matrix.x_values[columnIndex],
      })
    }

    return item.label
  }

  const translateArtifactMessage = (message: string) => {
    if (!message) {
      return message
    }
    if (t('app.title') !== 'C&I Solution System') {
      return message
    }

    if (message === 'PV 仿真输入未填完整，已跳过网页截图。') {
      return 'PV simulation inputs were incomplete, so the web capture step was skipped.'
    }
    if (message === '当前是快速测算+Excel对拍模式，已跳过 PV 网页截图以保证结果优先返回。') {
      return 'PV web capture was skipped in quick compare mode so the main result could return first.'
    }
    if (message === '已从 Excel 参考模板提取结果块。') {
      return 'Result blocks were extracted from the Excel reference workbook.'
    }
    if (message === '参考模板已通过本地 Excel 自动重算。') {
      return 'The reference workbook was recalculated with local Excel.'
    }
    if (message === '当前环境没有可用的 Excel 重算能力，读取到的是模板里已有的缓存结果。') {
      return 'Local Excel recalculation is unavailable in this environment, so cached workbook values were used.'
    }
    if (message === 'PV 网页截图超过 150 秒，已跳过图片返回以保证主结果先完成。') {
      return 'PV web capture exceeded 150 seconds, so image return was skipped to let the main result finish first.'
    }
    if (message.startsWith('PV 网页截图失败，但主测算结果已保留：')) {
      return `PV web capture failed, but the main calculation result was preserved: ${message.replace('PV 网页截图失败，但主测算结果已保留：', '')}`
    }
    return message
  }

  const statusItems = [
    `${t('status.engine')}: ${statusLabel('engine', result.artifacts.engine_status)}`,
    `${t('status.excel')}: ${statusLabel('excel', result.artifacts.excel_status)}`,
    `${t('status.pv')}: ${statusLabel('pv', result.artifacts.pv_status)}`,
    `${t('status.compare')}: ${statusLabel('compare', result.artifacts.compare_status)}`,
    ...result.artifacts.messages.map(translateArtifactMessage),
  ]

  const handleAction = async (action: () => Promise<void> | void, successText: string) => {
    try {
      await action()
      message.success(successText)
    } catch (error) {
      message.error(error instanceof Error ? error.message : t('message.export_failed'))
    }
  }

  const exportTexts = {
    allImages: t('action.export_images_all'),
    allExcel: t('action.export_excel_all'),
    allPdf: t('action.export_pdf_all'),
    pvZip: t('action.export_pv_zip'),
  }
  const pvStatusTone =
    result.artifacts.pv_status === 'captured_from_global_solar_atlas' || result.artifacts.pv_status === 'captured_from_saved_files'
      ? 'success'
      : result.artifacts.pv_status === 'capture_timeout'
        ? 'warning'
        : result.artifacts.pv_status.includes('failed')
          ? 'error'
          : 'info'

  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Card
        className="panel-card"
        id={SECTION_IDS.summary}
        extra={
          <Space wrap>
            <Button onClick={() => void handleAction(() => exportResultBundleAsImages(result, allSections, `${fileBaseName}-all-images`), exportTexts.allImages)}>
              {exportTexts.allImages}
            </Button>
            <Button onClick={() => void handleAction(() => exportResultBundleAsExcel(result, (key) => key, `${fileBaseName}-delivery`), exportTexts.allExcel)}>
              {exportTexts.allExcel}
            </Button>
            <Button onClick={() => void handleAction(() => exportResultBundleAsPdf(result, (key) => key, `${fileBaseName}-delivery`), exportTexts.allPdf)}>
              {exportTexts.allPdf}
            </Button>
          </Space>
        }
      >
        <Title level={4}>{t('section.result_v2')}</Title>
        <Paragraph>
          <Text strong>{result.version_manifest.version_name}</Text>
          <Text type="secondary">
            {' '}
            | {new Date(result.version_manifest.created_at).toLocaleString()} | {result.version_manifest.note || t('label.version_separator_note')} |{' '}
            {t('label.display_currency')}: {currencyContext.display_currency} | 1 USD = {currencyContext.usd_to_rmb_exchange_rate} RMB
          </Text>
        </Paragraph>
        <div className="metric-grid">
          {summaryCards.map((row) => (
            <Card key={row.key} className="metric-item" bordered={false}>
              <Text className="metric-label">{resolveSummaryLabel(row.key, String(row.values.item))}</Text>
              <div className="metric-value">
                {Number(row.values.amount).toFixed(typeof row.values.amount === 'number' && Math.abs(Number(row.values.amount)) >= 100 ? 2 : 2)}
                <span style={{ marginLeft: 6, fontSize: 12, color: '#56756b' }}>{String(translateUnit(row.values.unit))}</span>
              </div>
            </Card>
          ))}
        </div>
      </Card>

      <Card
        className="panel-card"
        id={SECTION_IDS.investment}
        extra={
          <ExportActions
            onExportImage={() => void handleAction(() => exportSectionAsImage(SECTION_IDS.investment, `${fileBaseName}-investment`), t('section.investment_summary'))}
            onExportExcel={() => void handleAction(() => exportDataTableAsExcel(result.investment_summary_table, (key) => key, `${fileBaseName}-investment`), t('section.investment_summary'))}
          />
        }
      >
        <Title level={5}>{t('section.investment_summary')}</Title>
        <ResultTable table={result.investment_summary_table} />
      </Card>

      <Card
        className="panel-card"
        id={SECTION_IDS.generation}
        extra={
          <ExportActions
            onExportImage={() => void handleAction(() => exportSectionAsImage(SECTION_IDS.generation, `${fileBaseName}-generation`), t('section.generation_revenue'))}
            onExportExcel={() => void handleAction(() => exportDataTableAsExcel(result.generation_revenue_table, (key) => key, `${fileBaseName}-generation`), t('section.generation_revenue'))}
          />
        }
      >
        <Title level={5}>{t('section.generation_revenue')}</Title>
        <ResultTable table={result.generation_revenue_table} />
      </Card>

      <SensitivityMatrixView
        matrix={result.sensitivity_irr_vs_consumption}
        sectionId={SECTION_IDS.sensitivityConsumption}
        extra={
          <ExportActions
            onExportImage={() => void handleAction(() => exportSectionAsImage(SECTION_IDS.sensitivityConsumption, `${fileBaseName}-irr-consumption`), t(result.sensitivity_irr_vs_consumption.title_key))}
            onExportExcel={() => void handleAction(() => exportMatrixAsExcel(result.sensitivity_irr_vs_consumption, (key) => key, `${fileBaseName}-irr-consumption`), t(result.sensitivity_irr_vs_consumption.title_key))}
          />
        }
      />

      <SensitivityMatrixView
        matrix={result.sensitivity_irr_vs_weighted_price}
        sectionId={SECTION_IDS.sensitivityWeightedPrice}
        extra={
          <ExportActions
            onExportImage={() => void handleAction(() => exportSectionAsImage(SECTION_IDS.sensitivityWeightedPrice, `${fileBaseName}-irr-weighted-price`), t(result.sensitivity_irr_vs_weighted_price.title_key))}
            onExportExcel={() => void handleAction(() => exportMatrixAsExcel(result.sensitivity_irr_vs_weighted_price, (key) => key, `${fileBaseName}-irr-weighted-price`), t(result.sensitivity_irr_vs_weighted_price.title_key))}
          />
        }
      />

      <SensitivityMatrixView
        matrix={result.sensitivity_payback_vs_weighted_price}
        sectionId={SECTION_IDS.sensitivityPayback}
        extra={
          <ExportActions
            onExportImage={() => void handleAction(() => exportSectionAsImage(SECTION_IDS.sensitivityPayback, `${fileBaseName}-payback-weighted-price`), t(result.sensitivity_payback_vs_weighted_price.title_key))}
            onExportExcel={() => void handleAction(() => exportMatrixAsExcel(result.sensitivity_payback_vs_weighted_price, (key) => key, `${fileBaseName}-payback-weighted-price`), t(result.sensitivity_payback_vs_weighted_price.title_key))}
          />
        }
      />

      <Card
        className="panel-card"
        id={SECTION_IDS.pvImages}
        extra={
          pvImages.length > 0 ? (
            <Button onClick={() => void handleAction(() => exportPvImagesAsZip(result, `${fileBaseName}-pv-images`), exportTexts.pvZip)}>
              {exportTexts.pvZip}
            </Button>
          ) : undefined
        }
      >
        <Title level={5}>{t('section.pv_web_capture')}</Title>
        <Alert
          type={pvStatusTone}
          showIcon
          style={{ marginBottom: 16 }}
          message={statusLabel('pv', result.artifacts.pv_status)}
          description={result.artifacts.messages.find((item) => item.includes('PV')) ? translateArtifactMessage(result.artifacts.messages.find((item) => item.includes('PV')) ?? '') : undefined}
        />
        {pvImages.length === 0 ? (
          <Paragraph type="secondary">{t('placeholder.no_pv_images')}</Paragraph>
        ) : (
          <Space direction="vertical" size={16} style={{ width: '100%' }}>
            {pvImages.map((image) => (
              <Card key={image.id} size="small" title={image.id}>
                <Image
                  src={resolveBackendUrl(`/runs/${image.relative_path}`)}
                  alt={image.id}
                  style={{ width: '100%', borderRadius: 12 }}
                />
              </Card>
            ))}
          </Space>
        )}
      </Card>

      <Card className="panel-card" id={SECTION_IDS.status}>
        <Title level={5}>{t('section.run_status')}</Title>
        <List dataSource={statusItems} renderItem={(item) => <List.Item>{item}</List.Item>} />
      </Card>

      <Card className="panel-card" id={SECTION_IDS.comparison}>
        <Title level={5}>{t('section.comparison_report')}</Title>
        <Paragraph type="secondary">{t('result.description')}</Paragraph>
        <List
          dataSource={result.comparison_report}
          renderItem={(item) => (
            <List.Item>
              <Space direction="vertical" size={2} style={{ width: '100%' }}>
                <Space>
                  <Text strong>{resolveComparisonLabel(item)}</Text>
                  <Tag color={comparisonColor(item.status)}>{comparisonStatusLabel(item.status)}</Tag>
                </Space>
                <Text type="secondary">
                  {t('label.engine_value')}={item.engine_value ?? 'N/A'} | {t('label.excel_value')}={item.excel_value ?? 'N/A'} | {t('label.delta')}={item.delta ?? 'N/A'}
                </Text>
              </Space>
            </List.Item>
          )}
        />
      </Card>
    </Space>
  )
}
