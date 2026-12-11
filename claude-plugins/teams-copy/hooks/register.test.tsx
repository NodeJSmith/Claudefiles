import type { CommandRunInput, SessionMessage } from 'claude-code'
import { expect, test } from 'claude-code/testing'

import type { Block } from '../types'
import { blockLabel, blockMarkdown, extractBlocks } from './blocks'

const teamsCopy = (args = ''): CommandRunInput => ({
  command: 'teams-copy',
  args,
  origin: { kind: 'composer' },
  presentation: { isFullscreen: false, columns: 120 },
})

const PANE = {
  plugin: 'teams-copy',
  component: 'Pane',
  requestId: 'teams-copy-pick',
  props: {
    title: 'Copy to Teams',
    isFocused: true,
    bodyColumns: 100,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 20 },
    view: {},
  },
} as const

const ok = { exitCode: 0, stdout: '', stderr: '', isStdoutTruncated: false, isStderrTruncated: false }
const say = (text: string): SessionMessage => ({ role: 'assistant', text, toolUses: [] })

test('/teams-copy pipes the last assistant text into mdclip, skipping tool-only turns', async ($, on) => {
  const runs: { argv: readonly string[]; stdin?: string }[] = []
  on('session.messages', async () => ({
    value: [{ role: 'user', text: 'question', toolUses: [] }, say('## Answer\n\n**bold**'), say('')],
  }))
  on('process.run', async (_$, e) => {
    runs.push({ argv: e.argv, stdin: e.init?.stdin })
    return { value: ok }
  })

  const result = await $.command.run(teamsCopy())

  expect(runs).toEqual([{ argv: ['mdclip', '-'], stdin: '## Answer\n\n**bold**' }])
  expect(result.text).toBe('Copied the last response as rich text.')
})

test('/teams-copy N copies the Nth-latest response, counting only responses with text', async ($, on) => {
  const stdins: (string | undefined)[] = []
  on('session.messages', async () => ({ value: [say('oldest'), say('middle'), say(''), say('latest')] }))
  on('process.run', async (_$, e) => {
    stdins.push(e.init?.stdin)
    return { value: ok }
  })

  const result = await $.command.run(teamsCopy(' 3 '))

  expect(stdins).toEqual(['oldest'])
  expect(result.text).toBe('Copied response 3 back as rich text.')
})

test('/teams-copy counts each SendUserMessage as a response, after its turn text', async ($, on) => {
  const stdins: (string | undefined)[] = []
  const sendUser = (message: string) => ({ tool_use_id: message, tool: 'SendUserMessage', input: { message } })
  const bash = { tool_use_id: 'b', tool: 'Bash', input: { command: 'ls' } }
  on('session.messages', async () => ({
    value: [
      say('older reply'),
      { role: 'assistant', text: 'intro', toolUses: [sendUser('first brief'), bash] },
      { role: 'assistant', text: '', toolUses: [sendUser('latest brief')] },
    ],
  }))
  on('process.run', async (_$, e) => {
    stdins.push(e.init?.stdin)
    return { value: ok }
  })

  await $.command.run(teamsCopy())
  await $.command.run(teamsCopy('2'))
  await $.command.run(teamsCopy('3'))
  await $.command.run(teamsCopy('4'))

  expect(stdins).toEqual(['latest brief', 'first brief', 'intro', 'older reply'])
})

test('/teams-copy rejects a bad or out-of-range N', async ($, on) => {
  on('session.messages', async () => ({ value: [say('one'), say('two')] }))

  expect((await $.command.run(teamsCopy('0'))).text).toBe('Usage: /teams-copy [N], where N is 1 (latest), 2, 3, … Got: 0')
  expect((await $.command.run(teamsCopy('x'))).text).toBe('Usage: /teams-copy [N], where N is 1 (latest), 2, 3, … Got: x')
  expect((await $.command.run(teamsCopy('3'))).text).toBe('Only 2 responses to copy.')
})

test('/teams-copy reports an mdclip failure', async ($, on) => {
  on('session.messages', async () => ({ value: [say('hi')] }))
  on('process.run', async () => ({ value: { ...ok, exitCode: 1, stderr: 'mdclip: unsupported platform\n' } }))

  const result = await $.command.run(teamsCopy())

  expect(result.text).toBe('/teams-copy failed: mdclip: unsupported platform')
})

test('/teams-copy with nothing to copy', async ($, on) => {
  on('session.messages', async () => ({ value: [] }))

  const result = await $.command.run(teamsCopy())

  expect(result.text).toBe('No response to copy yet.')
})

for (const surface of ['terminal', 'desktop'] as const) {
  test(`a response with sections opens the picker; a pick copies that section (${surface})`, async ($, on) => {
    const stdins: (string | undefined)[] = []
    const toasts: string[] = []
    const closed: string[] = []
    on('session.messages', async () => ({
      value: [say('Run this:\n\n```bash\nls -la\necho hi\n```\n\n> quoted line')],
    }))
    on('process.run', async (_$, e) => {
      stdins.push(e.init?.stdin)
      return { value: ok }
    })
    on('ui.open', async () => ({ value: { isPlaced: true } }))
    on('ui.close', async (_$, e) => {
      closed.push(e.id)
      return { value: undefined }
    })
    on('ui.toast', async (_$, e) => {
      toasts.push(e.text)
      return { value: undefined }
    })

    const result = await $.command.run(teamsCopy())
    expect(result.text).toBeUndefined()
    expect(stdins).toEqual([])

    const ui = await $.ui.mount({ ...PANE, surface })
    expect((await ui.find({ type: 'Button', key: 'full' }))?.text).toMatch(/^Full response/)
    expect((await ui.find({ type: 'Button', key: 'block-1' }))?.text).toBe('quoted line  (quote)')

    await ui.press({ key: 'block-0' })

    expect(stdins).toEqual(['```bash\nls -la\necho hi\n```'])
    expect(closed).toEqual(['teams-copy-pick'])
    expect(toasts).toEqual(['Copied the code block as rich text.'])
    await ui.unmount()
  })
}

test('with no room for the picker, the full response is copied', async ($, on) => {
  const stdins: (string | undefined)[] = []
  on('session.messages', async () => ({ value: [say('```\nx\n```')] }))
  on('process.run', async (_$, e) => {
    stdins.push(e.init?.stdin)
    return { value: ok }
  })
  on('ui.open', async () => ({ value: { isPlaced: false, reason: 'no-surface' } }))
  on('ui.close', async () => ({ value: undefined }))

  const result = await $.command.run(teamsCopy())

  expect(stdins).toEqual(['```\nx\n```'])
  expect(result.text).toBe('Copied the last response as rich text. (No room for the section picker: no-surface.)')
})

test('extractBlocks finds fences of either kind and merges adjacent quotes', () => {
  const md = [
    'Intro',
    '',
    '```python title="x"',
    'def f():',
    '    return 1',
    '```',
    '',
    '> first',
    '>',
    '> second',
    '',
    '> third',
    'Plain text ends the quote.',
    '',
    '~~~~',
    '```',
    'inner fence',
    '```',
    '~~~~',
    '',
    '  ```',
    '  indented',
    '  ```',
    '',
    '```js',
    'unclosed',
  ].join('\n')

  expect(extractBlocks(md)).toEqual([
    { kind: 'code', text: 'def f():\n    return 1', lang: 'python' },
    { kind: 'quote', text: 'first\n\nsecond\n\nthird' },
    { kind: 'code', text: '```\ninner fence\n```', lang: '' },
    { kind: 'code', text: 'indented', lang: '' },
    { kind: 'code', text: 'unclosed', lang: 'js' },
  ])
  expect(extractBlocks('no sections here\n\n- a list')).toEqual([])
})

test('extractBlocks finds pipe tables, with or without outer pipes', () => {
  const md = [
    'Intro',
    '',
    '| Name | Count |',
    '|:-----|------:|',
    '| a \\| b | 1 |',
    '| c | 2 |',
    'after the table',
    '',
    'x | y',
    '--|--',
    '1 | 2',
    '',
    '| not | a table |',
    '|---|',
    '',
    'a | b',
    'just text',
    '',
    '> | quoted | table |',
    '> |---|---|',
  ].join('\n')

  expect(extractBlocks(md)).toEqual([
    { kind: 'table', text: '| Name | Count |\n|:-----|------:|\n| a \\| b | 1 |\n| c | 2 |' },
    { kind: 'table', text: 'x | y\n--|--\n1 | 2' },
    { kind: 'quote', text: '| quoted | table |\n|---|---|' },
  ])
})

test('a table copies as-is and labels with its header and row count', () => {
  const table: Block = { kind: 'table', text: '| Name | Count |\n|---|---|\n| a | 1 |' }
  expect(blockMarkdown(table)).toBe(table.text)
  expect(blockLabel(table)).toBe('Name · Count  (table, 1 row)')
})

test('blockMarkdown refences code with a fence longer than any backtick run inside', () => {
  expect(blockMarkdown({ kind: 'code', text: 'a ``` b', lang: 'md' })).toBe('````md\na ``` b\n````')
  expect(blockMarkdown({ kind: 'quote', text: 'q' })).toBe('q')
  expect(blockLabel({ kind: 'code', text: '\nfirst\nsecond', lang: '' })).toBe('first  (code, 3 lines)')
})

