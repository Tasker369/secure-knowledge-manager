import { useCallback, useEffect, useState } from 'react'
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
  const [error, setError] = useState('')

  const refresh = useCallback(async (search?: string) => {
    try {
      const path = search
        ? `/search?q=${encodeURIComponent(search)}`
        : '/notes?limit=200'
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
      await refresh(query || undefined)
      setActive(created)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create note')
    }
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
            if (e.key === 'Enter') void refresh(query || undefined)
          }}
        />
        <button onClick={() => void refresh(query || undefined)}>Search</button>
        {query && <button onClick={() => { setQuery(''); void refresh() }}>Clear</button>}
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
            void refresh(query || undefined)
          }}
          onDeleted={() => {
            setActive(null)
            void refresh(query || undefined)
          }}
        />
      </main>
    </div>
  )
}
