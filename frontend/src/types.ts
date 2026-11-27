export interface Tag {
  id: number
  name: string
}

export interface NoteSummary {
  id: number
  title: string
  tags: Tag[]
  updated_at: string
}

export interface Note extends NoteSummary {
  content: string
  created_at: string
}
