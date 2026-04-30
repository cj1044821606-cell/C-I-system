import { toPng } from 'html-to-image'
import JSZip from 'jszip'
import { jsPDF } from 'jspdf'
import * as XLSX from 'xlsx'

import type { ComparisonEntry, DataTable, ImageArtifact, ReportOutputBundle, SensitivityMatrix, SummaryMetric } from '../types/api'

type Translate = (key: string) => string

export interface ExportSection {
  id: string
  fileBaseName: string
}

function sanitizeFileName(value: string) {
  return value
    .split('')
    .map((character) => {
      const code = character.charCodeAt(0)
      if (code < 32 || '<>:"/\\|?*'.includes(character)) {
        return '_'
      }
      return character
    })
    .join('')
    .replace(/\s+/g, '_')
}

function downloadBlob(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = fileName
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  URL.revokeObjectURL(url)
}

function workbookSheetName(value: string) {
  return sanitizeFileName(value).slice(0, 31) || 'Sheet1'
}

function resolveElement(sectionId: string) {
  const element = document.getElementById(sectionId)
  if (!element) {
    throw new Error(`Section not found: ${sectionId}`)
  }
  return element
}

async function waitForImages(element: HTMLElement) {
  const images = Array.from(element.querySelectorAll('img'))
  await Promise.all(
    images.map(
      (image) =>
        new Promise<void>((resolve) => {
          if (image.complete) {
            resolve()
            return
          }
          image.addEventListener('load', () => resolve(), { once: true })
          image.addEventListener('error', () => resolve(), { once: true })
        }),
    ),
  )
}

async function captureSectionDataUrl(sectionId: string) {
  const element = resolveElement(sectionId)
  await waitForImages(element)
  return toPng(element, {
    cacheBust: true,
    pixelRatio: 2,
    backgroundColor: '#ffffff',
  })
}

async function captureSectionBlob(sectionId: string) {
  const dataUrl = await captureSectionDataUrl(sectionId)
  const response = await fetch(dataUrl)
  return response.blob()
}

function metricRows(metrics: SummaryMetric[], t: Translate) {
  return [
    [t('table.item'), t('table.value'), t('table.unit')],
    ...metrics.map((metric) => [t(metric.label_key), metric.value, metric.unit]),
  ]
}

function tableRows(table: DataTable, t: Translate) {
  return [
    table.columns.map((column) => t(`table.${column.key}`)),
    ...table.rows.map((row) => table.columns.map((column) => row.values[column.key] ?? '')),
  ]
}

function matrixRows(matrix: SensitivityMatrix) {
  return [
    [matrix.y_label, ...matrix.x_values],
    ...matrix.y_values.map((rowLabel, rowIndex) => [
      rowLabel,
      ...matrix.values[rowIndex].map((value) => Number((value * 100).toFixed(4))),
    ]),
  ]
}

function comparisonRows(entries: ComparisonEntry[]) {
  return [
    ['category', 'target_id', 'label', 'engine_value', 'excel_value', 'delta', 'delta_ratio', 'status'],
    ...entries.map((entry) => [
      entry.category,
      entry.target_id,
      entry.label,
      entry.engine_value ?? '',
      entry.excel_value ?? '',
      entry.delta ?? '',
      entry.delta_ratio ?? '',
      entry.status,
    ]),
  ]
}

function artifactRows(result: ReportOutputBundle) {
  return [
    ['engine_status', result.artifacts.engine_status],
    ['excel_status', result.artifacts.excel_status],
    ['pv_status', result.artifacts.pv_status],
    ['compare_status', result.artifacts.compare_status],
    ['messages', result.artifacts.messages.join('\n')],
  ]
}

function manifestRows(result: ReportOutputBundle) {
  return [
    ['project_id', result.version_manifest.project_id],
    ['version_id', result.version_manifest.version_id],
    ['version_name', result.version_manifest.version_name],
    ['created_at', result.version_manifest.created_at],
    ['note', result.version_manifest.note],
  ]
}

function pvRows(pvImages: ImageArtifact[]) {
  return [
    ['image_id', 'status', 'relative_path'],
    ...pvImages.map((image) => [image.id, image.status, image.relative_path]),
  ]
}

function workbookBlob(workbook: XLSX.WorkBook) {
  const output = XLSX.write(workbook, { bookType: 'xlsx', type: 'array' })
  return new Blob([output], {
    type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  })
}

function addSheet(workbook: XLSX.WorkBook, rows: Array<Array<string | number>>, title: string) {
  const sheet = XLSX.utils.aoa_to_sheet(rows)
  XLSX.utils.book_append_sheet(workbook, sheet, workbookSheetName(title))
}

export function exportDataTableAsExcel(table: DataTable, t: Translate, fileBaseName: string) {
  const workbook = XLSX.utils.book_new()
  addSheet(workbook, tableRows(table, t), t(table.title_key))
  downloadBlob(workbookBlob(workbook), `${sanitizeFileName(fileBaseName)}.xlsx`)
}

export function exportMatrixAsExcel(matrix: SensitivityMatrix, t: Translate, fileBaseName: string) {
  const workbook = XLSX.utils.book_new()
  addSheet(workbook, matrixRows(matrix), t(matrix.title_key))
  downloadBlob(workbookBlob(workbook), `${sanitizeFileName(fileBaseName)}.xlsx`)
}

export async function exportSectionAsImage(sectionId: string, fileBaseName: string) {
  const blob = await captureSectionBlob(sectionId)
  downloadBlob(blob, `${sanitizeFileName(fileBaseName)}.png`)
}

export async function exportResultBundleAsExcel(result: ReportOutputBundle, t: Translate, fileBaseName: string) {
  const workbook = XLSX.utils.book_new()
  addSheet(workbook, manifestRows(result), 'Manifest')
  addSheet(workbook, metricRows(result.summary_metrics, t), 'Summary')
  addSheet(workbook, tableRows(result.investment_summary_table, t), t(result.investment_summary_table.title_key))
  addSheet(workbook, tableRows(result.discharge_revenue_table, t), t(result.discharge_revenue_table.title_key))
  addSheet(workbook, matrixRows(result.sensitivity_matrix_cost_vs_days), t(result.sensitivity_matrix_cost_vs_days.title_key))
  addSheet(workbook, matrixRows(result.sensitivity_matrix_spread_vs_days), t(result.sensitivity_matrix_spread_vs_days.title_key))
  addSheet(workbook, artifactRows(result), 'Artifacts')
  addSheet(workbook, comparisonRows(result.comparison_report), 'Comparison')
  addSheet(workbook, pvRows(result.pv_images), 'PV_Images')
  downloadBlob(workbookBlob(workbook), `${sanitizeFileName(fileBaseName)}.xlsx`)
}

async function addPdfImagePage(pdf: jsPDF, title: string, imageDataUrl: string) {
  const pageWidth = pdf.internal.pageSize.getWidth()
  const pageHeight = pdf.internal.pageSize.getHeight()
  const margin = 28
  pdf.addPage()
  pdf.setFont('helvetica', 'bold')
  pdf.setFontSize(16)
  pdf.text(title, margin, margin)

  const image = new Image()
  image.src = imageDataUrl
  await new Promise<void>((resolve, reject) => {
    image.onload = () => resolve()
    image.onerror = () => reject(new Error(`Failed to load image for ${title}`))
  })

  const availableWidth = pageWidth - margin * 2
  const availableHeight = pageHeight - margin * 2 - 18
  const scale = Math.min(availableWidth / image.width, availableHeight / image.height)
  const width = image.width * scale
  const height = image.height * scale
  pdf.addImage(imageDataUrl, 'PNG', margin, margin + 12, width, height)
}

function ensurePdfSpace(pdf: jsPDF, currentY: number, neededHeight: number) {
  const pageHeight = pdf.internal.pageSize.getHeight()
  const limit = pageHeight - 28
  if (currentY + neededHeight <= limit) {
    return currentY
  }
  pdf.addPage()
  return 28
}

function drawSectionTitle(pdf: jsPDF, title: string, currentY: number) {
  const nextY = ensurePdfSpace(pdf, currentY, 24)
  pdf.setFont('helvetica', 'bold')
  pdf.setFontSize(14)
  pdf.text(title, 28, nextY)
  return nextY + 12
}

function drawSimpleTable(pdf: jsPDF, headers: string[], rows: Array<Array<string | number>>, currentY: number) {
  let y = currentY
  const pageWidth = pdf.internal.pageSize.getWidth()
  const margin = 28
  const tableWidth = pageWidth - margin * 2
  const columnWidth = tableWidth / headers.length
  const rowHeight = 16

  const drawRow = (cells: string[], rowY: number, bold = false) => {
    pdf.setFont('helvetica', bold ? 'bold' : 'normal')
    pdf.setFontSize(8)
    cells.forEach((cell, index) => {
      const x = margin + index * columnWidth
      pdf.rect(x, rowY, columnWidth, rowHeight)
      const text = cell.length > 18 ? `${cell.slice(0, 18)}...` : cell
      pdf.text(text, x + 3, rowY + 10)
    })
  }

  y = ensurePdfSpace(pdf, y, rowHeight * 2)
  drawRow(headers, y, true)
  y += rowHeight

  for (const row of rows) {
    y = ensurePdfSpace(pdf, y, rowHeight)
    drawRow(row.map((cell) => String(cell)), y, false)
    y += rowHeight
  }
  return y + 8
}

async function imageUrlToDataUrl(url: string) {
  const response = await fetch(url)
  const blob = await response.blob()
  return new Promise<string>((resolve, reject) => {
    const reader = new FileReader()
    reader.onloadend = () => resolve(String(reader.result))
    reader.onerror = () => reject(new Error(`Failed to convert image: ${url}`))
    reader.readAsDataURL(blob)
  })
}

export async function exportResultBundleAsPdf(result: ReportOutputBundle, t: Translate, fileBaseName: string) {
  const pdf = new jsPDF({
    orientation: 'landscape',
    unit: 'pt',
    format: 'a4',
  })

  let currentY = 28
  pdf.setFont('helvetica', 'bold')
  pdf.setFontSize(18)
  pdf.text('C&I Solution Delivery Report', 28, currentY)
  currentY += 24

  pdf.setFont('helvetica', 'normal')
  pdf.setFontSize(10)
  pdf.text(`Project: ${result.version_manifest.project_id}`, 28, currentY)
  currentY += 14
  pdf.text(`Version: ${result.version_manifest.version_name}`, 28, currentY)
  currentY += 14
  pdf.text(`Created At: ${new Date(result.version_manifest.created_at).toLocaleString()}`, 28, currentY)
  currentY += 14
  pdf.text(`Note: ${result.version_manifest.note || '-'}`, 28, currentY)
  currentY += 20

  currentY = drawSectionTitle(pdf, 'Summary Metrics', currentY)
  currentY = drawSimpleTable(
    pdf,
    metricRows(result.summary_metrics, t)[0].map(String),
    metricRows(result.summary_metrics, t).slice(1),
    currentY,
  )

  currentY = drawSectionTitle(pdf, t(result.investment_summary_table.title_key), currentY)
  currentY = drawSimpleTable(
    pdf,
    tableRows(result.investment_summary_table, t)[0].map(String),
    tableRows(result.investment_summary_table, t).slice(1),
    currentY,
  )

  currentY = drawSectionTitle(pdf, t(result.discharge_revenue_table.title_key), currentY)
  currentY = drawSimpleTable(
    pdf,
    tableRows(result.discharge_revenue_table, t)[0].map(String),
    tableRows(result.discharge_revenue_table, t).slice(1),
    currentY,
  )

  currentY = drawSectionTitle(pdf, t(result.sensitivity_matrix_cost_vs_days.title_key), currentY)
  currentY = drawSimpleTable(
    pdf,
    matrixRows(result.sensitivity_matrix_cost_vs_days)[0].map(String),
    matrixRows(result.sensitivity_matrix_cost_vs_days).slice(1),
    currentY,
  )

  currentY = drawSectionTitle(pdf, t(result.sensitivity_matrix_spread_vs_days.title_key), currentY)
  currentY = drawSimpleTable(
    pdf,
    matrixRows(result.sensitivity_matrix_spread_vs_days)[0].map(String),
    matrixRows(result.sensitivity_matrix_spread_vs_days).slice(1),
    currentY,
  )

  currentY = drawSectionTitle(pdf, 'Comparison Report', currentY)
  drawSimpleTable(
    pdf,
    comparisonRows(result.comparison_report)[0].map(String),
    comparisonRows(result.comparison_report).slice(1),
    currentY,
  )

  for (const image of result.pv_images) {
    const imageUrl =
      image.path?.startsWith('http://') || image.path?.startsWith('https://')
        ? image.path
        : image.relative_path
          ? `http://127.0.0.1:8000/runs/${image.relative_path.replaceAll('\\', '/')}`
          : ''
    if (!imageUrl) {
      continue
    }
    const dataUrl = await imageUrlToDataUrl(imageUrl)
    await addPdfImagePage(pdf, image.id, dataUrl)
  }

  pdf.save(`${sanitizeFileName(fileBaseName)}.pdf`)
}

async function addPvImages(zip: JSZip, pvImages: ImageArtifact[]) {
  for (const image of pvImages) {
    const url =
      image.path?.startsWith('http://') || image.path?.startsWith('https://')
        ? image.path
        : image.relative_path
          ? `http://127.0.0.1:8000/runs/${image.relative_path.replaceAll('\\', '/')}`
          : ''
    if (!url) {
      continue
    }
    try {
      const response = await fetch(url)
      const blob = await response.blob()
      zip.file(`pv/${sanitizeFileName(image.id)}.png`, blob)
    } catch {
      // Keep the rest of the archive exportable even if a single image fetch fails.
    }
  }
}

export async function exportPvImagesAsZip(pvImages: ImageArtifact[], fileBaseName: string) {
  if (pvImages.length === 0) {
    throw new Error('当前没有可导出的网页截图。')
  }
  const zip = new JSZip()
  await addPvImages(zip, pvImages)
  const archive = await zip.generateAsync({ type: 'blob' })
  downloadBlob(archive, `${sanitizeFileName(fileBaseName)}.zip`)
}

export async function exportResultBundleAsImages(
  result: ReportOutputBundle,
  sections: ExportSection[],
  fileBaseName: string,
) {
  const zip = new JSZip()
  for (const section of sections) {
    const blob = await captureSectionBlob(section.id)
    zip.file(`${sanitizeFileName(section.fileBaseName)}.png`, blob)
  }
  await addPvImages(zip, result.pv_images)
  const archive = await zip.generateAsync({ type: 'blob' })
  downloadBlob(archive, `${sanitizeFileName(fileBaseName)}.zip`)
}
