// The sections /teams-copy offers besides the full response: each fenced code block and each
// blockquote, as Claude Code's own /copy offers them (it lexes with marked; this is the subset
// Claude's replies use), plus each GFM pipe table, which /copy doesn't offer. Adjacent
// blockquotes separated only by blank lines are one section. A table runs from its header row
// to the first blank line or line without a pipe; tables inside quotes or lists aren't offered.
// Indented (4-space) code blocks are not offered: telling them from list continuations needs a
// full markdown parser, and Claude fences its code.

import type { Block } from '../types'

const FENCE_OPEN = /^( {0,3})(`{3,}|~{3,})(.*)$/
const QUOTE_LINE = /^ {0,3}> ?(.*)$/
const TABLE_ROW = /^ {0,3}\S.*\|/
const DELIMITER_CELL = /^\s*:?-+:?\s*$/
const LABEL_MAX = 100
// How the picker and the "Copied …" message name each kind of section.
export const BLOCK_NOUN: Record<Block['kind'], string> = {
  code: 'the code block',
  quote: 'the quote',
  table: 'the table',
}

export function lineCount(text: string): number {
  return text.split('\n').length
}

// The fenced code block opening at lines[start], and the index of the first line after its
// closing fence; undefined when lines[start] opens no fence. An unclosed fence runs to the end.
function readFence(lines: string[], start: number): { block: Block; next: number } | undefined {
  const open = FENCE_OPEN.exec(lines[start] ?? '')
  if (open === null) return undefined
  const [, indent = '', fence = '', info = ''] = open
  // CommonMark: a backtick fence's info string can't contain a backtick (it's inline code).
  if (fence.startsWith('`') && info.includes('`')) return undefined

  const close = new RegExp(`^ {0,3}${fence[0] === '`' ? '`' : '~'}{${fence.length},}\\s*$`)
  const dedent = new RegExp(`^ {0,${indent.length}}`)
  const body: string[] = []
  let i = start + 1
  while (i < lines.length && !close.test(lines[i] ?? '')) {
    body.push((lines[i] ?? '').replace(dedent, ''))
    i++
  }
  const lang = info.trim().split(/\s+/)[0] ?? ''
  return { block: { kind: 'code', text: body.join('\n'), lang }, next: i + 1 }
}

// A row's cells: the outer pipes dropped, split on pipes not escaped with a backslash.
function tableCells(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, '')
    .replace(/(?<!\\)\|$/, '')
    .split(/(?<!\\)\|/)
}

// The table whose header row is lines[start], and the index of the first line after it;
// undefined unless the next line is a delimiter row with as many cells as the header.
function readTable(lines: string[], start: number): { block: Block; next: number } | undefined {
  const header = lines[start] ?? ''
  const delimiter = lines[start + 1] ?? ''
  if (!TABLE_ROW.test(header) || !delimiter.includes('-')) return undefined
  const delimiterCells = tableCells(delimiter)
  if (!delimiterCells.every(cell => DELIMITER_CELL.test(cell))) return undefined
  if (delimiterCells.length !== tableCells(header).length) return undefined

  let i = start + 2
  while (i < lines.length && (lines[i] ?? '').trim() !== '' && (lines[i] ?? '').includes('|')) i++
  return { block: { kind: 'table', text: lines.slice(start, i).join('\n') }, next: i }
}

export function extractBlocks(markdown: string): Block[] {
  const lines = markdown.split('\n')
  const blocks: Block[] = []
  // The quote being collected. Blank lines go into it too, because a quote that follows
  // after them joins the same section; endQuote trims any that turned out to be trailing.
  let quote: string[] | undefined

  const endQuote = () => {
    // A bare `>` first line leaves a blank line at the head as well.
    const text = quote?.join('\n').replace(/^\s*\n/, '').trimEnd() ?? ''
    if (text !== '') blocks.push({ kind: 'quote', text })
    quote = undefined
  }

  let i = 0
  while (i < lines.length) {
    const found = readFence(lines, i) ?? (quote === undefined ? readTable(lines, i) : undefined)
    if (found !== undefined) {
      endQuote()
      blocks.push(found.block)
      i = found.next
      continue
    }

    const line = lines[i] ?? ''
    const quoted = QUOTE_LINE.exec(line)
    if (quoted !== null) {
      quote ??= []
      quote.push(quoted[1] ?? '')
    } else if (line.trim() === '') {
      quote?.push('')
    } else {
      endQuote()
    }
    i++
  }
  endQuote()

  return blocks
}

// The markdown handed to mdclip for one section. A code block goes back inside a fence, so it
// pastes as a code block, with a fence longer than any backtick run inside it.
export function blockMarkdown(block: Block): string {
  if (block.kind !== 'code') return block.text
  const longestRun = Math.max(0, ...(block.text.match(/`+/g) ?? []).map(run => run.length))
  const fence = '`'.repeat(Math.max(3, longestRun + 1))
  return `${fence}${block.lang}\n${block.text}\n${fence}`
}

export function blockLabel(block: Block): string {
  const lines = lineCount(block.text)
  const meta = blockMeta(block, lines)
  const first =
    block.kind === 'table'
      ? tableCells(block.text.split('\n')[0] ?? '').map(cell => cell.trim()).join(' · ')
      : (block.text.split('\n').find(line => line.trim() !== '')?.trim() ?? '(empty)')
  const head = first.length > LABEL_MAX ? `${first.slice(0, LABEL_MAX)}…` : first
  return `${head}  (${meta})`
}

// The parenthesized kind and size in a section's picker label.
function blockMeta(block: Block, lines: number): string {
  if (block.kind === 'table') {
    const rows = lines - 2
    return `table, ${rows} ${rows === 1 ? 'row' : 'rows'}`
  }
  const kind = block.kind === 'quote' ? 'quote' : block.lang || 'code'
  return [kind, lines > 1 ? `${lines} lines` : ''].filter(Boolean).join(', ')
}
