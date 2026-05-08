import type {
  ProjectInput,
  ProjectSummary,
  ProjectVersion,
  ReportOutputBundle,
  RunJobRecord,
} from '../types/api'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
  })
  if (!response.ok) {
    throw new Error(await response.text())
  }
  return response.json() as Promise<T>
}

export function resolveBackendUrl(path: string) {
  return `${API_BASE_URL}${path}`
}

export const apiClient = {
  listProjects() {
    return request<ProjectSummary[]>('/api/projects')
  },
  createProject(projectName: string) {
    return request<ProjectSummary>('/api/projects', {
      method: 'POST',
      body: JSON.stringify({ project_name: projectName }),
    })
  },
  createVersion(projectId: string, versionName: string, note: string, input: ProjectInput) {
    return request<ProjectVersion>(`/api/projects/${projectId}/versions`, {
      method: 'POST',
      body: JSON.stringify({ version_name: versionName, note, input }),
    })
  },
  listVersions(projectId: string) {
    return request<ProjectVersion[]>(`/api/projects/${projectId}/versions`)
  },
  runVersion(projectId: string, versionId: string, mode: string = 'full') {
    return request<RunJobRecord>(`/api/projects/${projectId}/versions/${versionId}/run`, {
      method: 'POST',
      body: JSON.stringify({ mode }),
    })
  },
  getResult(projectId: string, versionId: string) {
    return request<ReportOutputBundle>(`/api/projects/${projectId}/versions/${versionId}/result`)
  },
}
