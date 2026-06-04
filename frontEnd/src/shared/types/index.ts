export interface Patient {
  id: string
  name: string
  gender: 'male' | 'female'
  age: number
}

export interface Encounter {
  id: string
  patientId: string
  createdAt: string
  documentId: string | null
}

export interface Document {
  id: string
  encounterId: string
  patientId: string
  content: object
  version: number
  status: 'draft' | 'submitted'
  createdAt: string
  updatedAt: string
}

export type EmEditRole = 'writer' | 'readonly'

export interface EmEditContext {
  patientId: string
  encounterId: string
  documentId: string | null
  doctorId: string
  role: EmEditRole
  templateId?: string
}

export type EmEditEvent =
  | { type: 'document:saved'; documentId: string; version: number }
  | { type: 'document:submitted'; documentId: string }
  | { type: 'qc:failed'; issues: QCIssue[] }
  | { type: 'qc:passed' }

export interface QCIssue {
  field: string
  message: string
  level: 'error' | 'warning'
}
