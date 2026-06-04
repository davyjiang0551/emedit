import { useEditor, EditorContent } from '@tiptap/react'
import type { Editor } from '@tiptap/core'
import { useEffect } from 'react'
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

const DEFAULT_SECTIONS: SectionConfig[] = [
  { key: 'chiefComplaint', displayName: '主诉',   order: 1 },
  { key: 'presentIllness', displayName: '现病史', order: 2 },
  { key: 'pastHistory',    displayName: '既往史', order: 3 },
  { key: 'allergies',      displayName: '过敏史', order: 4 },
  { key: 'physicalExam',   displayName: '体格检查', order: 5 },
  { key: 'auxiliaryExam',  displayName: '辅助检查', order: 6 },
  { key: 'diagnosis',      displayName: '诊断',   order: 7 },
  { key: 'treatmentPlan',  displayName: '处理意见', order: 8 },
]

export default function EmEdit({ context: _context, onEvent: _onEvent, editorRef, sections }: EmEditProps) {
  const activeSections = sections && sections.length > 0 ? sections : DEFAULT_SECTIONS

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

  // sections 变更由父组件通过 key={templateId} 强制重挂载处理，无需额外 effect

  return (
    <div className="emedit">
      <Toolbar editor={editor} />
      <EditorContent editor={editor} className="emedit-content" />
    </div>
  )
}
