import type { NoteSummary } from '../types'

interface Props {
  notes: NoteSummary[]
  activeId: number | null
  onSelect: (id: number) => void
  onNew: () => void
}

export function NoteList({ notes, activeId, onSelect, onNew }: Props) {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <strong>Notes</strong>
        <button onClick={onNew} title="New note">
          + New
        </button>
      </div>
      <div className="note-list">
        {notes.length === 0 && <p className="muted">No notes yet.</p>}
        {notes.map((note) => (
          <button
            key={note.id}
            className={`note-item ${note.id === activeId ? 'active' : ''}`}
            onClick={() => onSelect(note.id)}
          >
            <span className="note-title">{note.title}</span>
            <span className="note-tags">
              {note.tags.map((tag) => `#${tag.name}`).join(' ')}
            </span>
          </button>
        ))}
      </div>
    </aside>
  )
}
