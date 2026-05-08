import { toPng } from 'html-to-image'
import JSZip from 'jszip'
import { jsPDF } from 'jspdf'
import * as XLSX from 'xlsx'

import { resolveBackendUrl } from '../api/client'
import type { ComparisonEntry, DataTable, ReportOutputBundle, SensitivityMatrix } from '../types/api'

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

function workbookSheetName(value: string) {
  return sanitizeFileName(value).slice(0, 31) || 'Sheet1'
}

function resolveLabel(value: string, t: Translate) {
  const translated = t(value)
  return translated === value ? value : translated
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

async function captureSectionBlob(sectionId: string) {
  const element = resolveElement(sectionId)
  await waitForImages(element)
  const dataUrl = await toPng(element, {
    cacheBust: true,
    pixelRatio: 2,
    backgroundColor: '#ffffff',
  })
  const response = await fetch(dataUrl)
  return response.blob()
}

function tableRows(table: DataTable, t: Translate) {
  return [
    table.columns.map((column) => resolveLabel(column.label_key, t)),
    ...table.rows.map((row) => table.columns.map((column) => row.values[column.key] ?? '')),
  ]
}

function matrixRows(matrix: SensitivityMatrix) {
  return [
    [matrix.y_label, ...matrix.x_values],
    ...matrix.y_values.map((rowLabel, rowIndex) => [rowLabel, ...matrix.values[rowIndex].map((value) => Number(value.toFixed(4)))]),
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
  addSheet(workbook, tableRows(table, t), resolveLabel(table.title_key, t))
  downloadBlob(workbookBlob(workbook), `${sanitizeFileName(fileBaseName)}.xlsx`)
}

export function exportMatrixAsExcel(matrix: SensitivityMatrix, t: Translate, fileBaseName: string) {
  const workbook = XLSX.utils.book_new()
  addSheet(workbook, matrixRows(matrix), resolveLabel(matrix.title_key, t))
  downloadBlob(workbookBlob(workbook), `${sanitizeFileName(fileBaseName)}.xlsx`)
}

export async function exportSectionAsImage(sectionId: string, fileBaseName: string) {
  const blob = await captureSectionBlob(sectionId)
  downloadBlob(blob, `${sanitizeFileName(fileBaseName)}.png`)
}

export async function exportResultBundleAsExcel(result: ReportOutputBundle, t: Translate, fileBaseName: string) {
  const workbook = XLSX.utils.book_new()
  addSheet(workbook, manifestRows(result), 'Manifest')
  addSheet(workbook, tableRows(result.investment_summary_table, t), resolveLabel(result.investment_summary_table.title_key, t))
  addSheet(workbook, tableRows(result.generation_revenue_table, t), resolveLabel(result.generation_revenue_table.title_key, t))
  addSheet(workbook, matrixRows(result.sensitivity_irr_vs_consumption), resolveLabel(result.sensitivity_irr_vs_consumption.title_key, t))
  addSheet(workbook, matrixRows(result.sensitivity_irr_vs_weighted_price), resolveLabel(result.sensitivity_irr_vs_weighted_price.title_key, t))
  addSheet(workbook, matrixRows(result.sensitivity_payback_vs_weighted_price), resolveLabel(result.sensitivity_payback_vs_weighted_price.title_key, t))
  addSheet(workbook, artifactRows(result), 'Artifacts')
  addSheet(workbook, comparisonRows(result.comparison_report), 'Comparison')
  downloadBlob(workbookBlob(workbook), `${sanitizeFileName(fileBaseName)}.xlsx`)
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

export async function exportResultBundleAsPdf(result: ReportOutputBundle, t: Translate, fileBaseName: string) {
  const pdf = new jsPDF({
    orientation: 'landscape',
    unit: 'pt',
    format: 'a4',
  })

  let currentY = 28
  pdf.setFont('helvetica', 'bold')
  pdf.setFontSize(18)
  pdf.text(result.version_manifest.version_name, 28, currentY)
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

  currentY = drawSectionTitle(pdf, resolveLabel(result.investment_summary_table.title_key, t), currentY)
  currentY = drawSimpleTable(pdf, tableRows(result.investment_summary_table, t)[0].map(String), tableRows(result.investment_summary_table, t).slice(1), currentY)

  currentY = drawSectionTitle(pdf, resolveLabel(result.generation_revenue_table.title_key, t), currentY)
  currentY = drawSimpleTable(pdf, tableRows(result.generation_revenue_table, t)[0].map(String), tableRows(result.generation_revenue_table, t).slice(1), currentY)

  currentY = drawSectionTitle(pdf, resolveLabel(result.sensitivity_irr_vs_consumption.title_key, t), currentY)
  currentY = drawSimpleTable(pdf, matrixRows(result.sensitivity_irr_vs_consumption)[0].map(String), matrixRows(result.sensitivity_irr_vs_consumption).slice(1), currentY)

  currentY = drawSectionTitle(pdf, resolveLabel(result.sensitivity_irr_vs_weighted_price.title_key, t), currentY)
  currentY = drawSimpleTable(pdf, matrixRows(result.sensitivity_irr_vs_weighted_price)[0].map(String), matrixRows(result.sensitivity_irr_vs_weighted_price).slice(1), currentY)

  currentY = drawSectionTitle(pdf, resolveLabel(result.sensitivity_payback_vs_weighted_price.title_key, t), currentY)
  currentY = drawSimpleTable(pdf, matrixRows(result.sensitivity_payback_vs_weighted_price)[0].map(String), matrixRows(result.sensitivity_payback_vs_weighted_price).slice(1), currentY)

  currentY = drawSectionTitle(pdf, 'Comparison', currentY)
  drawSimpleTable(pdf, comparisonRows(result.comparison_report)[0].map(String), comparisonRows(result.comparison_report).slice(1), currentY)

  pdf.save(`${sanitizeFileName(fileBaseName)}.pdf`)
}

export async function exportPvImagesAsZip(result: ReportOutputBundle, fileBaseName: string) {
  if (result.pv_images.length === 0) {
    throw new Error('当前结果里没有 PV 图片可导出。')
  }
  const zip = new JSZip()
  for (const image of result.pv_images) {
    const response = await fetch(resolveBackendUrl(`/runs/${image.relative_path}`))
    if (!response.ok) {
      throw new Error(`读取 PV 图片失败: ${image.id}`)
    }
    const blob = await response.blob()
    zip.file(`${sanitizeFileName(image.id)}.png`, blob)
  }
  const archive = await zip.generateAsync({ type: 'blob' })
  downloadBlob(archive, `${sanitizeFileName(fileBaseName)}.zip`)
}

export async function exportResultBundleAsImages(
  _result: ReportOutputBundle,
  sections: ExportSection[],
  fileBaseName: string,
) {
  const zip = new JSZip()
  for (const section of sections) {
    const blob = await captureSectionBlob(section.id)
    zip.file(`${sanitizeFileName(section.fileBaseName)}.png`, blob)
  }
  const archive = await zip.generateAsync({ type: 'blob' })
  downloadBlob(archive, `${sanitizeFileName(fileBaseName)}.zip`)
}
