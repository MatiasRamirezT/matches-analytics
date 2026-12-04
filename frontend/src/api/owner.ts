import { createContext } from 'react'

export const OwnerContext = createContext(false)
let token = ''

export function setOwnerToken(value: string) {
  token = value
}

export function apiFetch(url: string, options: RequestInit = {}) {
  if (!token) return fetch(url, options)
  const headers = new Headers(options.headers)
  headers.set('Authorization', 'Bearer ' + token)
  return fetch(url, { ...options, headers, redirect: 'error', cache: 'no-store' })
}
