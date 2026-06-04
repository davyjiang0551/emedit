import { Extension } from '@tiptap/core'
import { Plugin, PluginKey } from '@tiptap/pm/state'

// 用 $from.parent 精准判断光标直接父节点，避免 nodesBetween 在边界位置误判
function isSelectionInHeading(state: any): boolean {
  const { $from } = state.selection
  return $from.parent.type.name === 'heading'
}

export const ReadonlyHeading = Extension.create({
  name: 'readonlyHeading',

  addProseMirrorPlugins() {
    return [
      new Plugin({
        key: new PluginKey('readonlyHeading'),
        props: {
          // 拦截所有字符输入
          handleTextInput(view, _from, _to, _text) {
            return isSelectionInHeading(view.state)
          },
          // 拦截 Backspace / Delete / Enter
          handleKeyDown(view, event) {
            if (!['Backspace', 'Delete', 'Enter'].includes(event.key)) return false
            return isSelectionInHeading(view.state)
          },
          // 拦截粘贴
          handlePaste(view) {
            return isSelectionInHeading(view.state)
          },
          // 拦截拖拽放入
          handleDrop(view) {
            return isSelectionInHeading(view.state)
          },
        },
      }),
    ]
  },
})
