import { useEditor, EditorContent } from '@tiptap/react'
import type { Editor } from '@tiptap/core'
import { useEffect, useRef } from 'react'
import type { MutableRefObject } from 'react'
import StarterKit from '@tiptap/starter-kit'
import Placeholder from '@tiptap/extension-placeholder'
import TextAlign from '@tiptap/extension-text-align'
import { TextStyle } from '@tiptap/extension-text-style'
import Color from '@tiptap/extension-color'
import Image from '@tiptap/extension-image'
import { Table } from '@tiptap/extension-table'
import { TableRow } from '@tiptap/extension-table-row'
import { TableCell } from '@tiptap/extension-table-cell'
import { TableHeader } from '@tiptap/extension-table-header'
import type { EmEditContext, EmEditEvent } from '../../shared/types'
import { PrefixedParagraph } from '../extensions/PrefixedParagraph'
import Toolbar from './Toolbar'
import './EmEdit.css'

export interface PatientInfo {
  name: string
  gender: string
  age: string
  encounterId: string
}

interface SectionConfig {
  key: string
  displayName: string
  loincCode?: string
  required?: boolean
  order?: number
}

interface EmEditProps {
  context: EmEditContext
  onEvent?: (event: EmEditEvent) => void
  editorRef?: MutableRefObject<Editor | null>
  sections?: SectionConfig[]
  patientInfo: PatientInfo
}

function buildInitialContent(sections: SectionConfig[]) {
  const sorted = [...sections].sort((a, b) => (a.order ?? 0) - (b.order ?? 0))
  return {
    type: 'doc',
    content: sorted.map(s => ({
      type: 'prefixedParagraph',
      attrs: { prefix: `${s.displayName}：` },
    })),
  }
}

export default function EmEdit({ context: _context, onEvent: _onEvent, editorRef, sections, patientInfo }: EmEditProps) {
  const activeSections = sections && sections.length > 0 ? sections : []
  const editorContainerRef = useRef<HTMLDivElement>(null)

  const editor = useEditor({
    extensions: [
      StarterKit,
      PrefixedParagraph,
      Placeholder.configure({ placeholder: '在此输入...' }),
      TextAlign.configure({ types: ['heading', 'paragraph', 'prefixedParagraph'] }),
      TextStyle,
      Color,
      Image,
      Table.configure({ resizable: true }),
      TableRow,
      TableCell,
      TableHeader,
    ],
    content: buildInitialContent(activeSections),
  })

  useEffect(() => {
    if (editorRef && editor) editorRef.current = editor
  }, [editor, editorRef])

  // 监听 AI 按钮点击事件
  useEffect(() => {
    const container = editorContainerRef.current
    if (!container || !editor) return

    const handleClick = async (e: MouseEvent) => {
      const target = e.target as HTMLElement
      if (target.classList.contains('pp-ai-btn')) {
        e.preventDefault()
        const paragraph = target.closest('p.prefixed-paragraph')
        if (!paragraph) return

        const prefix = paragraph.querySelector('.pp-label')?.textContent || ''
        const sectionName = prefix.replace(/[：:]/g, '').trim()

        // 添加 loading 状态
        target.classList.add('loading')

        // 提取当前编辑器中所有节点的内容
        const allSections: Array<{ key: string; content: string }> = []
        const { doc } = editor.state
        doc.descendants((node) => {
          if (node.type.name === 'prefixedParagraph') {
            const nodePrefix = node.attrs.prefix || ''
            const key = nodePrefix.replace(/[：:]/g, '').trim()
            const content = node.textContent || ''
            allSections.push({ key, content })
          }
        })

        // 调用 AI 接口生成内容
        try {
          const res = await fetch('http://localhost:8000/api/ai/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              section_name: sectionName,
              patient_name: patientInfo.name,
              patient_gender: patientInfo.gender,
              patient_age: patientInfo.age,
              encounter_id: patientInfo.encounterId,
              all_sections: allSections,
            }),
          })
          const data = await res.json()

          if (data.content) {
            // 找到对应的 prefixedParagraph 节点并插入生成的内容
            const { state } = editor
            const { doc } = state
            let nodePos = -1
            doc.descendants((node, pos) => {
              if (node.type.name === 'prefixedParagraph' && node.attrs.prefix === prefix) {
                nodePos = pos
                return false
              }
            })

            if (nodePos >= 0) {
              const node = doc.nodeAt(nodePos)
              if (node) {
                // 用生成的内容替换（覆盖）原有内容
                editor.commands.setTextSelection({ from: nodePos + 1, to: nodePos + 1 + node.content.size })
                editor.commands.insertContent(data.content)
              }
            }
          }
        } catch (error) {
          console.error('AI 生成失败:', error)
          alert('AI 生成失败，请检查后端服务')
        } finally {
          // 移除 loading 状态
          target.classList.remove('loading')
        }
      }
    }

    container.addEventListener('click', handleClick)
    return () => container.removeEventListener('click', handleClick)
  }, [editor, patientInfo])

  // sections 变更由父组件通过 key={templateId} 强制重挂载处理，无需额外 effect

  return (
    <div className="emedit" ref={editorContainerRef}>
      <Toolbar editor={editor} patientInfo={patientInfo} />
      <EditorContent editor={editor} className="emedit-content" />
    </div>
  )
}
