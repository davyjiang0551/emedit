import { Node, mergeAttributes } from '@tiptap/core'
import { Plugin, PluginKey } from '@tiptap/pm/state'

export const PrefixedParagraph = Node.create({
  name: 'prefixedParagraph',
  group: 'block',
  content: 'inline*',

  addAttributes() {
    return {
      prefix: { default: '' },
    }
  },

  parseHTML() {
    return [
      {
        tag: 'p[data-prefix]',
        getAttrs: el => ({ prefix: (el as HTMLElement).getAttribute('data-prefix') ?? '' }),
      },
    ]
  },

  renderHTML({ node, HTMLAttributes }) {
    const isChiefComplaint = node.attrs.prefix?.replace(/[：:]/g, '').trim() === '主诉'
    return [
      'p',
      mergeAttributes(HTMLAttributes, {
        'data-prefix': node.attrs.prefix,
        class: 'prefixed-paragraph',
      }),
      ['span', { class: 'pp-label', contenteditable: 'false' }, node.attrs.prefix],
      ['span', { class: 'pp-body' }, 0],
      ...(isChiefComplaint ? [] : [
        ['span', { class: 'pp-ai-btn', contenteditable: 'false', 'data-action': 'ai-generate' }],
      ]),
    ]
  },

  addNodeView() {
    return ({ node, HTMLAttributes, getPos, editor }) => {
      const isChiefComplaint = node.attrs.prefix?.replace(/[：:]/g, '').trim() === '主诉'

      const dom = document.createElement('p')
      dom.setAttribute('data-prefix', node.attrs.prefix || '')
      dom.className = 'prefixed-paragraph'

      const label = document.createElement('span')
      label.className = 'pp-label'
      label.contentEditable = 'false'
      label.textContent = node.attrs.prefix || ''

      // contentDOM: ProseMirror 将在此渲染可编辑内容
      // wrapper 包裹 body + aiBtn，inline-block 防止换行
      const wrapper = document.createElement('span')
      wrapper.style.cssText = 'display: inline; white-space: normal; vertical-align: baseline;'

      const body = document.createElement('span')
      body.className = 'pp-body'
      body.style.cssText = 'display: inline; white-space: pre-wrap; word-break: break-word; outline: none;'

      wrapper.appendChild(body)

      if (!isChiefComplaint) {
        const aiBtn = document.createElement('span')
        aiBtn.className = 'pp-ai-btn'
        aiBtn.contentEditable = 'false'
        aiBtn.setAttribute('data-action', 'ai-generate')
        wrapper.appendChild(aiBtn)
      }

      dom.appendChild(label)
      dom.appendChild(wrapper)

      return { dom, contentDOM: body }
    }
  },

  addProseMirrorPlugins() {
    return [
      new Plugin({
        key: new PluginKey('prefixedParagraphGuard'),
        props: {
          // 光标在段落最开头按 Backspace，阻止向上合并
          handleKeyDown(view, event) {
            if (event.key !== 'Backspace') return false
            const { $from } = view.state.selection
            if ($from.parent.type.name !== 'prefixedParagraph') return false
            if ($from.parentOffset === 0) return true
            return false
          },
        },
      }),
    ]
  },
})
