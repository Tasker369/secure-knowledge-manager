import { useEffect, useState } from 'react'
import { apiFetch } from '../api/client'
import type { Note } from '../types'

interface Props {
  note: Note | null
  onSaved: (note: Note) => void
  onDeleted: (id: number) => void
}

export function NoteEditor({ note, onSaved, onDeleted }: Props) {
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')
  const [tagText, setTagText] = useState('')
  const [message, setMessage] = useState('')
  const [aiOutput, setAiOutput] = useState('')

  useEffect(() => {
    setTitle(note?.title ?? '')
    setContent(note?.content ?? '')
    setTagText(note?.tags.map((t) => t.name).join(', ') ?? '')
    setMessage('')
    setAiOutput('')
  }, [note])

  if (!note) {
    return (
      <section className="editor empty">
        <p className="muted">Select a note or create a new one.</p>
      </section>
    )
  }

  const tags = tagText
    .split(',')
    .map((t) => t.trim())
    .filter(Boolean)

  async function save() {
    try {
      const updated = await apiFetch<Note>(`/notes/${note!.id}`, {
        method: 'PUT',
        body: JSON.stringify({ title, content, tags }),
      })
      onSaved(updated)
      setMessage('Saved')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Save failed')
    }
  }

  async function remove() {
    if (!window.confirm('Delete this note? This cannot be undone.')) return
    try {
      await apiFetch(`/notes/${note!.id}`, { method: 'DELETE' })
      onDeleted(note!.id)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Delete failed')
    }
  }

  async function callAi(endpoint: string) {
    setAiOutput('Working…')
    try {
      if (endpoint === 'summarize') {
        const result = await apiFetch<{ summary: string | null; detail?: string }>(
          '/ai/summarize',
          { method: 'POST', body: JSON.stringify({ note_id: note!.id }) },
        )
        setAiOutput(result.summary ?? result.detail ?? 'No result')
      } else {
        const result = await apiFetch<string[]>('/ai/suggest-tags', {
          method: 'POST',
          body: JSON.stringify({ note_id: note!.id }),
        })
        setAiOutput(result.length ? result.map((t) => `#${t}`).join(' ') : 'No suggestions')
      }
    } catch (error) {
      setAiOutput(error instanceof Error ? error.message : 'AI request failed')
    }
  }

  return (
    <section className="editor">
      <div className="editor-toolbar">
        <input
          className="title-input"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Note title"
        />
        <div className="toolbar-actions">
          <button onClick={save}>Save</button>
          <button onClick={() => void callAi('summarize')}>Summarize</button>
          <button onClick={() => void callAi('suggest-tags')}>Suggest tags</button>
          <button className="danger" onClick={() => void remove()}>
            Delete
          </button>
        </div>
      </div>

      <input
        className="tags-input"
        value={tagText}
        onChange={(e) => setTagText(e.target.value)}
        placeholder="tags, comma separated"
      />

      <textarea
        className="content-input"
        value={content}
        onChange={(e) => setContent(e.target.value)}
        placeholder="Write your note in Markdown…"
      />

      <footer className="editor-footer">
        <span className="muted">{message}</span>
        {aiOutput && <pre className="ai-output">{aiOutput}</pre>}
      </footer>
    </section>
  )
}
