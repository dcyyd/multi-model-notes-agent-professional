import { defineStore } from 'pinia'
import { request } from '../api/http'
import type { Note } from '../api/types'

interface NotesState {
  notes: Note[]
  activeNoteId: number | null
  loading: boolean
}

export const useNotesStore = defineStore('notes', {
  state: (): NotesState => ({ notes: [], activeNoteId: null, loading: false }),
  getters: {
    activeNote(state): Note | null {
      return state.notes.find((note) => note.id === state.activeNoteId) || state.notes[0] || null
    }
  },
  actions: {
    async fetchNotes() {
      this.loading = true
      try {
        this.notes = await request<Note[]>('/api/notes')
        if (!this.activeNoteId && this.notes.length) this.activeNoteId = this.notes[0].id
      } finally {
        this.loading = false
      }
    },
    async createNote() {
      const note = await request<Note>('/api/notes', {
        method: 'POST',
        body: JSON.stringify({ title: '未命名笔记', content: '<h1>新笔记</h1><p>开始记录你的想法...</p>' })
      })
      this.notes.unshift(note)
      this.activeNoteId = note.id
    },
    async updateNote(id: number, payload: { title?: string; content?: string }) {
      const note = await request<Note>(`/api/notes/${id}`, { method: 'PUT', body: JSON.stringify(payload) })
      const index = this.notes.findIndex((item) => item.id === id)
      if (index >= 0) this.notes[index] = note
    },
    async deleteNote(id: number) {
      await request<boolean>(`/api/notes/${id}`, { method: 'DELETE' })
      this.notes = this.notes.filter((note) => note.id !== id)
      this.activeNoteId = this.notes[0]?.id || null
    }
  }
})
