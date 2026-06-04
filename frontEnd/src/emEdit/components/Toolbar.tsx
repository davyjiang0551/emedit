import { useState, useRef } from 'react'
import type { Editor } from '@tiptap/core'
import './Toolbar.css'

interface ToolbarProps {
  editor: Editor | null
}

export default function Toolbar({ editor }: ToolbarProps) {
  const [aiLoading, setAiLoading] = useState(false)
  const colorInputRef = useRef<HTMLInputElement>(null)
  const imageInputRef = useRef<HTMLInputElement>(null)

  if (!editor) return null

  const handleAiGenerate = async () => {
    const doc = editor.getJSON()
    let chiefComplaint = ''
    const nodes = doc.content ?? []
    for (let i = 0; i < nodes.length; i++) {
      const node = nodes[i]
      const headingText = node.content?.map((c: { text?: string }) => c.text ?? '').join('') ?? ''
      if (node.type === 'heading' && headingText === '主诉') {
        const next = nodes[i + 1]
        if (next?.type === 'paragraph') {
          chiefComplaint = next.content?.map((c: { text?: string }) => c.text ?? '').join('') ?? ''
        }
        break
      }
    }
    if (!chiefComplaint.trim()) { alert('请先填写主诉内容'); return }
    setAiLoading(true)
    try {
      const response = await fetch('http://localhost:8000/api/ai/complete/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ chief_complaint: chiefComplaint }),
      })
      if (!response.body) return

      // 定位现病史节点
      let targetPos = -1
      editor.state.doc.descendants((node, pos) => {
        if (node.type.name === 'heading' && node.textContent === '现病史') {
          targetPos = pos + node.nodeSize
        }
      })
      if (targetPos === -1) return

      // 清空现病史段落内容
      const nextNode = editor.state.doc.nodeAt(targetPos)
      if (nextNode && nextNode.nodeSize > 2) {
        editor.chain()
          .deleteRange({ from: targetPos + 1, to: targetPos + nextNode.nodeSize - 1 })
          .run()
      }

      // 将光标移到现病史段落起始位置
      editor.commands.setTextSelection(targetPos + 1)

      // 流式读取并插入
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      const processLines = (text: string) => {
        const lines = text.split('\n')
        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const data = line.slice(6).trim()
          if (data === '[DONE]') return
          try {
            const parsed = JSON.parse(data)
            if (typeof parsed.delta === 'string' && parsed.delta) {
              editor.commands.insertContentAt(editor.state.selection.to, parsed.delta)
            }
          } catch { /* ignore malformed chunks */ }
        }
      }

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lastNewline = buffer.lastIndexOf('\n')
        if (lastNewline !== -1) {
          processLines(buffer.slice(0, lastNewline + 1))
          buffer = buffer.slice(lastNewline + 1)
        }
      }
      // 处理末尾残留数据
      if (buffer.trim()) processLines(buffer)

    } catch (err) {
      console.error('AI 生成失败:', err)
      alert('AI 生成失败，请检查后端服务是否正常运行')
    } finally {
      setAiLoading(false)
    }
  }

  const handleSetLink = () => {
    const url = window.prompt('请输入链接地址：', 'https://')
    if (url === null) return
    if (url === '') {
      editor.chain().focus().unsetLink().run()
      return
    }
    try {
      const parsed = new URL(url)
      if (!['http:', 'https:', 'mailto:'].includes(parsed.protocol)) {
        alert('请输入有效的链接地址（http、https 或 mailto）')
        return
      }
    } catch {
      alert('请输入有效的链接地址')
      return
    }
    editor.chain().focus().setLink({ href: url }).run()
  }

  const handleInsertImage = () => {
    imageInputRef.current?.click()
  }

  const handleImageFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    const reader = new FileReader()
    reader.onload = () => {
      const base64 = reader.result as string
      editor.chain().focus().setImage({ src: base64, alt: file.name }).run()
    }
    reader.readAsDataURL(file)
    e.target.value = ''
  }

  return (
    <div className="emedit-toolbar">
      {/* 文字格式 */}
      <div className="toolbar-group">
        <button onClick={() => editor.chain().focus().toggleBold().run()} className={editor.isActive('bold') ? 'is-active' : ''} data-tooltip="加粗"><b>B</b></button>
        <button onClick={() => editor.chain().focus().toggleItalic().run()} className={editor.isActive('italic') ? 'is-active' : ''} data-tooltip="斜体" style={{ fontStyle: 'italic' }}>I</button>
        <button onClick={() => editor.chain().focus().toggleUnderline().run()} className={editor.isActive('underline') ? 'is-active' : ''} data-tooltip="下划线"><u>U</u></button>
        <button onClick={() => editor.chain().focus().toggleStrike().run()} className={editor.isActive('strike') ? 'is-active' : ''} data-tooltip="删除线"><s>S</s></button>
        <button onClick={() => editor.chain().focus().toggleCode().run()} className={editor.isActive('code') ? 'is-active' : ''} data-tooltip="行内代码">{'<>'}</button>
      </div>

      {/* 颜色 */}
      <div className="toolbar-group">
        <button
          className="btn-color"
          data-tooltip="文字颜色"
          onClick={() => colorInputRef.current?.click()}
        >
          A
          <input
            ref={colorInputRef}
            type="color"
            style={{ display: 'none' }}
            onChange={e => editor.chain().focus().setColor(e.target.value).run()}
          />
        </button>
        <button onClick={() => editor.chain().focus().unsetColor().run()} data-tooltip="清除颜色">A✕</button>
      </div>

      {/* 标题 */}
      <div className="toolbar-group">
        <button onClick={() => editor.chain().focus().toggleHeading({ level: 1 }).run()} className={editor.isActive('heading', { level: 1 }) ? 'is-active' : ''} data-tooltip="标题一">H1</button>
        <button onClick={() => editor.chain().focus().toggleHeading({ level: 2 }).run()} className={editor.isActive('heading', { level: 2 }) ? 'is-active' : ''} data-tooltip="标题二">H2</button>
        <button onClick={() => editor.chain().focus().toggleHeading({ level: 3 }).run()} className={editor.isActive('heading', { level: 3 }) ? 'is-active' : ''} data-tooltip="标题三">H3</button>
      </div>

      {/* 对齐 */}
      <div className="toolbar-group">
        <button onClick={() => editor.chain().focus().setTextAlign('left').run()} className={editor.isActive({ textAlign: 'left' }) ? 'is-active' : ''} data-tooltip="左对齐">⬅</button>
        <button onClick={() => editor.chain().focus().setTextAlign('center').run()} className={editor.isActive({ textAlign: 'center' }) ? 'is-active' : ''} data-tooltip="居中对齐">↔</button>
        <button onClick={() => editor.chain().focus().setTextAlign('right').run()} className={editor.isActive({ textAlign: 'right' }) ? 'is-active' : ''} data-tooltip="右对齐">➡</button>
        <button onClick={() => editor.chain().focus().setTextAlign('justify').run()} className={editor.isActive({ textAlign: 'justify' }) ? 'is-active' : ''} data-tooltip="两端对齐">⇔</button>
      </div>

      {/* 列表 */}
      <div className="toolbar-group">
        <button onClick={() => editor.chain().focus().toggleBulletList().run()} className={editor.isActive('bulletList') ? 'is-active' : ''} data-tooltip="无序列表">≡</button>
        <button onClick={() => editor.chain().focus().toggleOrderedList().run()} className={editor.isActive('orderedList') ? 'is-active' : ''} data-tooltip="有序列表">1.</button>
      </div>

      {/* 块级元素 */}
      <div className="toolbar-group">
        <button onClick={() => editor.chain().focus().toggleBlockquote().run()} className={editor.isActive('blockquote') ? 'is-active' : ''} data-tooltip="引用块">❝</button>
        <button onClick={() => editor.chain().focus().toggleCodeBlock().run()} className={editor.isActive('codeBlock') ? 'is-active' : ''} data-tooltip="代码块">{'{ }'}</button>
        <button onClick={() => editor.chain().focus().setHorizontalRule().run()} data-tooltip="插入分割线">—</button>
      </div>

      {/* 链接与图片 */}
      <div className="toolbar-group">
        <button onClick={handleSetLink} className={editor.isActive('link') ? 'is-active' : ''} data-tooltip="插入链接">🔗</button>
        <button onClick={handleInsertImage} data-tooltip="插入图片">🖼</button>
        <input ref={imageInputRef} type="file" accept="image/*" style={{ display: 'none' }} onChange={handleImageFile} />
      </div>

      {/* 表格 */}
      <div className="toolbar-group">
        <button onClick={() => editor.chain().focus().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run()} data-tooltip="插入表格">⊞</button>
        <button onClick={() => editor.chain().focus().addColumnAfter().run()} data-tooltip="向右添加列">+列</button>
        <button onClick={() => editor.chain().focus().addRowAfter().run()} data-tooltip="向下添加行">+行</button>
        <button onClick={() => editor.chain().focus().deleteTable().run()} data-tooltip="删除表格">✕表</button>
      </div>

      {/* 历史与清除 */}
      <div className="toolbar-group">
        <button onClick={() => editor.chain().focus().undo().run()} disabled={!editor.can().undo()} data-tooltip="撤销">↩</button>
        <button onClick={() => editor.chain().focus().redo().run()} disabled={!editor.can().redo()} data-tooltip="重做">↪</button>
        <button onClick={() => editor.chain().focus().clearNodes().unsetAllMarks().run()} data-tooltip="清除所有格式">✕格式</button>
      </div>

      {/* AI */}
      <div className="toolbar-group toolbar-group--ai">
        <button
          data-tooltip="根据主诉 AI 生成现病史"
          className={`btn-ai ${aiLoading ? 'btn-ai--loading' : ''}`}
          onClick={handleAiGenerate}
          disabled={aiLoading}
        >
          {aiLoading ? '生成中...' : '✦ AI 生成'}
        </button>
      </div>
    </div>
  )
}
