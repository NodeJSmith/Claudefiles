// A section /teams-copy offers besides the full response: a fenced code block or a blockquote.
export type Block =
  | { kind: 'code'; text: string; lang: string }
  | { kind: 'quote'; text: string }
  | { kind: 'table'; text: string }

// The response the open picker offers sections of.
export type PickerState = { text: string; blocks: Block[] }

declare module 'claude-code' {
  interface PluginState {
    'teams-copy': { pick: Shaped<PickerState | null> }
  }
}
