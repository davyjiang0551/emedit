import { useRef, useState, useEffect } from 'react'
import type { Editor } from '@tiptap/core'
import EmEdit from './emEdit/components/EmEdit'
import type { EmEditContext, EmEditEvent } from './shared/types'
import './App.css'

interface TemplateInfo {
  id: string
  name: string
  code: string
}

interface SectionConfig {
  key: string
  displayName: string
  loincCode: string
  required: boolean
  order: number
}

const mockContext: EmEditContext = {
  patientId: 'patient-001',
  encounterId: 'encounter-001',
  documentId: null,
  doctorId: 'doctor-001',
  role: 'writer',
}

const API = 'http://localhost:8000/api'

function App() {
  const editorRef = useRef<Editor | null>(null)
  const [saving, setSaving] = useState(false)
  const [templates, setTemplates] = useState<TemplateInfo[]>([])
  const [templateId, setTemplateId] = useState('outpatient')
  const [sections, setSections] = useState<SectionConfig[] | null>(null)

  // 加载病历类型列表
  useEffect(() => {
    fetch(`${API}/templates`)
      .then(r => r.json())
      .then(d => {
        console.log('[App] templates loaded:', d.templates?.length)
        setTemplates(d.templates)
      })
      .catch(e => console.error('[App] templates load error:', e))
  }, [])

  // 加载当前病历类型的节点配置
  useEffect(() => {
    setSections(null)
    fetch(`${API}/templates/${templateId}`)
      .then(r => r.json())
      .then(d => {
        console.log('[App] sections loaded:', d.sections?.length)
        setSections(d.sections ?? [])
      })
      .catch(e => {
        console.error('[App] sections load error:', e)
        setSections([])
      })
  }, [templateId])

  const handleEvent = (event: EmEditEvent) => {
    console.log('emEdit event:', event)
  }

  const handleSaveXml = async () => {
    const editor = editorRef.current
    if (!editor) return
    setSaving(true)
    try {
      const res = await fetch(`${API}/xml/save`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: editor.getJSON(), template_id: templateId }),
      })
      const data = await res.json()
      if (data.success) alert(`已保存：\n${data.cda_path}\n${data.raw_path}`)
    } catch {
      alert('保存失败，请检查后端服务')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="app">
      <header className="emr-header">
        <div className="patient-info">
          <span className="patient-name">张三</span>
          <span className="patient-meta">男 · 45岁</span>
          <span className="encounter-id">就诊号：encounter-001</span>
        </div>
        <div className="header-center">
          <label className="template-label">病历类型：</label>
          <select
            className="template-select"
            value={templateId}
            onChange={e => setTemplateId(e.target.value)}
          >
            {templates.map(t => (
              <option key={t.id} value={t.id}>{t.name}</option>
            ))}
          </select>
        </div>
        <div className="header-actions">
          <button className="btn-save" onClick={handleSaveXml} disabled={saving}>
            {saving ? '保存中...' : '保存 XML'}
          </button>
        </div>
      </header>
      <main className="emr-main">
        {sections === null ? (
          <div className="emedit-loading">加载中…</div>
        ) : (
          <EmEdit
            key={templateId}
            context={mockContext}
            onEvent={handleEvent}
            editorRef={editorRef}
            sections={sections}
          />
        )}
      </main>
    </div>
  )
}

export default App
