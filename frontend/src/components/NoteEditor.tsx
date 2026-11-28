import { useEffect, useState } from 'react'
import { apiFetch } from '../api/client'
import type { Note } from '../types'

interface Props {
  note: Note | null
  onSaved: (note: Note) => void
  onDeleted: (id: number) => void
}

interface Attachment {
  filename: string
  size: number
}

export function NoteEditor({ note, onSaved, onDeleted }: Props) {
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')
  const [tagText, setTagText] = useState('')
  const [message, setMessage] = useState('')
  const [aiOutput, setAiOutput] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [attachments, setAttachments] = useState<Attachment[]>([])
  const [attachmentMessage, setAttachmentMessage] = useState('')

  useEffect(() => {
    setTitle(note?.title ?? '')
    setContent(note?.content ?? '')
    setTagText(note?.tags.map((t) => t.name).join(', ') ?? '')
    setMessage('')
    setAiOutput('')
    setAttachments([])
    setAttachmentMessage('')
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

  async function uploadAttachment() {
    if (!file) return
    const form = new FormData()
    form.append('file', file)
    try {
      const result = await apiFetch<Attachment>('/attachments', {
        method: 'POST',
        body: form,
      })
      setAttachments((current) => [...current, result])
      setFile(null)
      setAttachmentMessage(`Uploaded ${result.filename}`)
    } catch (error) {
      setAttachmentMessage(error instanceof Error ? error.message : 'Upload failed')
    }
  }

  async function removeAttachment(filename: string) {
    try {
      await apiFetch(`/attachments/${encodeURIComponent(filename)}`, {
        method: 'DELETE',
      })
      setAttachments((current) => current.filter((item) => item.filename !== filename))
      setAttachmentMessage(`Removed ${filename}`)
    } catch (error) {
      setAttachmentMessage(error instanceof Error ? error.message : 'Delete failed')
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

      <div className="attachments">
        <input
          type="file"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
        <button onClick={() => void uploadAttachment()} disabled={!file}>
          Attach
        </button>
        {attachments.map((item) => (
          <span className="attachment" key={item.filename}>
            <a href={`/attachments/${encodeURIComponent(item.filename)}`} download={item.filename}>
              {item.filename}
            </a>
            <span className="muted"> {Math.ceil(item.size / 1024)} KB</span>
            <button
              className="danger attachment-remove"
              onClick={() => void removeAttachment(item.filename)}
              title="Delete attachment"
            >
              ×
            </button>
          </span>
        ))}
        {attachmentMessage && <span className="muted">{attachmentMessage}</span>}
      </div>

      <footer className="editor-footer">
        <span className="muted">{message}</span>
        {aiOutput && <pre className="ai-output">{aiOutput}</pre>}
      </footer>
    </section>
  )
}
