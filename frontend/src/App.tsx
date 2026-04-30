import { Layout, Segmented, Spin, Typography } from 'antd'
import { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { apiClient } from './api/client'
import { InputPage } from './pages/InputPage'
import { ResultPage } from './pages/ResultPage'
import type { ProjectSummary, ReportOutputBundle } from './types/api'

const { Header, Content } = Layout
const { Title, Text } = Typography

const STORAGE_KEYS = {
  project: 'ci-solution:last-project',
  version: 'ci-solution:last-version',
}

export default function App() {
  const { i18n, t } = useTranslation()
  const [project, setProject] = useState<ProjectSummary | null>(null)
  const [result, setResult] = useState<ReportOutputBundle | null>(null)
  const [restoring, setRestoring] = useState(true)

  const currentLocale = useMemo(() => i18n.language || 'zh-CN', [i18n.language])

  useEffect(() => {
    let active = true
    void (async () => {
      const savedProject = localStorage.getItem(STORAGE_KEYS.project)
      const savedVersion = localStorage.getItem(STORAGE_KEYS.version)
      if (!savedProject || !savedVersion) {
        if (active) {
          setRestoring(false)
        }
        return
      }

      try {
        const parsedProject = JSON.parse(savedProject) as ProjectSummary
        const restoredResult = await apiClient.getResult(parsedProject.project_id, savedVersion)
        if (!active) {
          return
        }
        setProject(parsedProject)
        setResult(restoredResult)
      } catch {
        localStorage.removeItem(STORAGE_KEYS.project)
        localStorage.removeItem(STORAGE_KEYS.version)
      } finally {
        if (active) {
          setRestoring(false)
        }
      }
    })()

    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (project) {
      localStorage.setItem(STORAGE_KEYS.project, JSON.stringify(project))
    } else {
      localStorage.removeItem(STORAGE_KEYS.project)
    }
  }, [project])

  useEffect(() => {
    const versionId = result?.version_manifest.version_id
    if (versionId) {
      localStorage.setItem(STORAGE_KEYS.version, versionId)
    } else {
      localStorage.removeItem(STORAGE_KEYS.version)
    }
  }, [result])

  return (
    <Layout className="app-shell">
      <Header className="app-header">
        <div>
          <Title level={3} className="header-title">
            {t('app.title')}
          </Title>
          <Text className="header-subtitle">
            {project ? `${project.project_name} · ${project.project_id}` : 'Windows desktop-ready local workspace'}
          </Text>
        </div>
        <Segmented
          value={currentLocale}
          options={[
            { label: '中文', value: 'zh-CN' },
            { label: 'EN', value: 'en-US' },
          ]}
          onChange={(value) => void i18n.changeLanguage(String(value))}
        />
      </Header>
      <Content className="app-content">
        {restoring ? (
          <div className="page-loading">
            <Spin size="large" />
          </div>
        ) : (
          <div className="page-stack">
            <InputPage project={project} onProjectChange={setProject} onResultChange={setResult} />
            <ResultPage result={result} />
          </div>
        )}
      </Content>
    </Layout>
  )
}
