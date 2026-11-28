import { useCallback, useEffect, useRef, useState } from 'react'
import { apiFetch, getMe, logout } from './api/client'
import { NoteEditor } from './components/NoteEditor'
import { NoteList } from './components/NoteList'
import { Login } from './pages/Login'
import type { Note, NoteSummary } from './types'

export default function App() {
  const [authenticated, setAuthenticated] = useState<boolean | null>(null)
  const [username, setUsername] = useState('')
  const [notes, setNotes] = useState<NoteSummary[]>([])
  const [active, setActive] = useState<Note | null>(null)
  const [query, setQuery] = useState('')
  const [tagFilter, setTagFilter] = useState('')
  const [semantic, setSemantic] = useState(false)
  const [error, setError] = useState('')

  // Keep the refresh callback stable so the auth check does not re-run on
  // every keystroke, while still reading the latest filters.
  const filters = useRef({ query, tagFilter, semantic })
  filters.current = { query, tagFilter, semantic }

  const refresh = useCallback(async () => {
    const { query: q, tagFilter: tag, semantic: ai } = filters.current
    let path: string
    if (tag.trim()) {
      path = `/notes?tag=${encodeURIComponent(tag.trim())}&limit=200`
    } else if (q.trim()) {
      path = ai
        ? `/search/semantic?q=${encodeURIComponent(q.trim())}`
        : `/search?q=${encodeURIComponent(q.trim())}`
    } else {
      path = '/notes?limit=200'
    }
    try {
      const list = await apiFetch<NoteSummary[]>(path)
      setNotes(list)
      setError('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load notes')
    }
  }, [])

  useEffect(() => {
    getMe()
      .then((me) => {
        setUsername(me.username)
        setAuthenticated(true)
        void refresh()
      })
      .catch(() => setAuthenticated(false))
  }, [refresh])

  async function openNote(id: number) {
    try {
      setActive(await apiFetch<Note>(`/notes/${id}`))
      setError('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not open note')
    }
  }

  async function createNote() {
    try {
      const created = await apiFetch<Note>('/notes', {
        method: 'POST',
        body: JSON.stringify({
          title: 'Untitled note',
          content: '',
          tags: [],
        }),
      })
      await refresh()
      setActive(created)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create note')
    }
  }

  function clearQuery() {
    setQuery('')
    filters.current.query = ''
    void refresh()
  }

  function clearTag() {
    setTagFilter('')
    filters.current.tagFilter = ''
    void refresh()
  }

  function toggleSemantic() {
    const next = !semantic
    setSemantic(next)
    filters.current.semantic = next
    void refresh()
  }

  async function doLogout() {
    try {
      await logout()
    } finally {
      setAuthenticated(false)
      setActive(null)
      setNotes([])
    }
  }

  if (authenticated === null) return <div className="loading">Loading…</div>
  if (!authenticated) return <Login onSuccess={() => { setAuthenticated(true); void refresh() }} />

  return (
    <div className="app-shell">
      <header className="topbar">
        <strong>PKM</strong>
        <input
          className="search"
          placeholder="Search notes…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') void refresh()
          }}
        />
        <button onClick={() => void refresh()}>Search</button>
        <input
          className="tag-filter"
          placeholder="Filter by tag…"
          value={tagFilter}
          onChange={(e) => setTagFilter(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') void refresh()
          }}
        />
        {tagFilter && <button onClick={clearTag}>Clear tag</button>}
        <button
          className={semantic ? 'active-filter' : ''}
          onClick={toggleSemantic}
          title="Vector search (requires AI to be enabled)"
        >
          AI search
        </button>
        {query && <button onClick={clearQuery}>Clear</button>}
        <span className="spacer" />
        <span className="muted">{username}</span>
        <button onClick={() => void doLogout()}>Log out</button>
      </header>

      {error && <div className="error-banner">{error}</div>}

      <main className="workspace">
        <NoteList
          notes={notes}
          activeId={active?.id ?? null}
          onSelect={(id) => void openNote(id)}
          onNew={() => void createNote()}
        />
        <NoteEditor
          note={active}
          onSaved={(note) => {
            setActive(note)
            void refresh()
          }}
          onDeleted={() => {
            setActive(null)
            void refresh()
          }}
        />
      </main>
    </div>
  )
}
