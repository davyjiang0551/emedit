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
    return [
      'p',
      mergeAttributes(HTMLAttributes, {
        'data-prefix': node.attrs.prefix,
        class: 'prefixed-paragraph',
      }),
      ['span', { class: 'pp-label', contenteditable: 'false' }, node.attrs.prefix],
      ['span', { class: 'pp-body' }, 0],
    ]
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
