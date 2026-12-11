import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register, SessionMessage } from 'claude-code'

import type { PickerState } from '../types'
import { BLOCK_NOUN, blockLabel, blockMarkdown, extractBlocks, lineCount } from './blocks'

// The conversion and clipboard write live in Claudefiles' bin/mdclip so they also work outside
// Claude (`/copy` then `! mdclip` for an older response). Assistant messages with no text and no
// SendUserMessage call are tool-call-only turns, so they don't count toward N. The command is
// registered on every machine; off WSL and macOS, mdclip fails with an "unsupported platform" message.
//
// Like the built-in /copy, a response with code blocks, blockquotes, or tables opens a picker so
// one section can be copied alone; a response with none is copied whole without asking.
const MDCLIP = 'mdclip'
const PANE = 'teams-copy-pick'
const SEND_USER_MESSAGE = 'SendUserMessage'
const USAGE = 'Usage: /teams-copy [N], where N is 1 (latest), 2, 3, …'
// The picker's rows besides one per section: the hint line, the full-response row, and the
// pane's frame.
const PICKER_EXTRA_ROWS = 4

// Change the shape tag when PickerState's fields change: a value an earlier version stored is then
// read as null instead of drawn with the wrong fields.
const pick = atom({ plugin: 'teams-copy', key: 'pick' } as const, null, { shape: 'pick-1' })

// What the user read from Claude, oldest first: each assistant message's text, then each
// SendUserMessage call it made, since that tool shows its `message` to the user verbatim and
// some turns reply only through it.
function responseTexts(messages: readonly SessionMessage[]): string[] {
  return messages
    .filter(m => m.role === 'assistant')
    .flatMap(m => [
      m.text,
      ...m.toolUses.filter(t => t.tool === SEND_USER_MESSAGE).map(t => String(t.input.message ?? '')),
    ])
    .filter(text => text.trim() !== '')
}

async function copy($: EngineInterface, markdown: string, what: string): Promise<string> {
  const { exitCode, stderr } = await $.process.run([MDCLIP, '-'], { stdin: markdown })
  if (exitCode !== 0) return `/teams-copy failed: ${stderr.trim() || `exit ${exitCode}`}`
  return `Copied ${what} as rich text.`
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'teams-copy',
      description: "Copy Claude's last response (or /teams-copy N for the Nth-latest) as rich HTML for Teams/Outlook",
      argumentHint: '[N]',
    })
    return next(e)
  })

  on('command.run', { command: 'teams-copy' }, async ($, e) => {
    const arg = e.args.trim()
    const n = arg === '' ? 1 : Number(arg)
    if (!Number.isInteger(n) || n < 1) return { text: `${USAGE} Got: ${arg}` }

    const responses = responseTexts(await $.session.messages()).reverse()

    if (responses.length === 0) return { text: 'No response to copy yet.' }
    if (n > responses.length) {
      return { text: `Only ${responses.length} ${responses.length === 1 ? 'response' : 'responses'} to copy.` }
    }

    const text = responses[n - 1] ?? ''
    const what = n === 1 ? 'the last response' : `response ${n} back`
    const blocks = extractBlocks(text)
    if (blocks.length === 0) return { text: await copy($, text, what) }

    await update($, pick, () => ({ text, blocks }))
    const opened = await $.ui.open({
      id: PANE,
      title: 'Copy to Teams',
      focus: true,
      closeOnEscape: true,
      holdToasts: true,
      rows: blocks.length + PICKER_EXTRA_ROWS,
    })
    if (!opened.isPlaced) {
      await $.ui.close({ id: PANE })
      return { text: `${await copy($, text, what)} (No room for the section picker: ${opened.reason}.)` }
    }
    return {}
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const current: PickerState | null = await read($, pick)
    if (current === null) return <Text dimColor>Nothing to copy.</Text>

    const choose = (markdown: string, what: string) => async () => {
      await $.ui.close({ id: PANE })
      await update($, pick, () => null)
      $.ui.toast(await copy($, markdown, what))
    }

    return (
      <Box flexDirection="column">
        <Text dimColor>Copy which part? (0-9, or arrows and enter; esc to cancel)</Text>
        <Button
          key="full"
          plain
          autoFocus
          hotkey="0"
          onPress={choose(current.text, 'the full response')}
        >
          Full response <Text dimColor>({current.text.length} chars, {lineCount(current.text)} lines)</Text>
        </Button>
        {current.blocks.map((block, i) => (
          <Button
            key={`block-${i}`}
            plain
            hotkey={i < 9 ? String(i + 1) : undefined}
            onPress={choose(blockMarkdown(block), BLOCK_NOUN[block.kind])}
          >
            {blockLabel(block)}
          </Button>
        ))}
      </Box>
    )
  })
}
