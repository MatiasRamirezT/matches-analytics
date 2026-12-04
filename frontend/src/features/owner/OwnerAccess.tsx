import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { apiBase } from '../../api/workspaces'
import { setOwnerToken } from '../../api/owner'

export default function OwnerAccess({ owner, onChange }: { owner: boolean; onChange: (value: boolean) => void }) {
  const cache = useQueryClient()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  function change(token: string) {
    setOwnerToken(token)
    cache.clear()
    onChange(Boolean(token))
    setError('')
  }
  async function login(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const key = String(new FormData(form).get('key') ?? '').trim()
    setBusy(true)
    setError('')
    try {
      const response = await fetch(apiBase + '/owner/session', {
        method: 'POST', headers: { Authorization: 'Bearer ' + key }, redirect: 'error', cache: 'no-store',
      })
      if (response.status !== 204) throw new Error(response.status === 401 ? 'Clave de propietario no válida.' : 'No se pudo verificar el acceso.')
      form.reset()
      change(key)
    } catch (err) {
      setError(err instanceof TypeError ? 'No se pudo conectar con la API.' : (err as Error).message)
    } finally { setBusy(false) }
  }
  if (owner) return <button className="theme-toggle" onClick={() => change('')}>Salir de edición</button>
  return <details className="owner-access"><summary>Acceso del propietario</summary>
    <form onSubmit={login}><label>Clave del propietario<input name="key" type="password" autoComplete="current-password" required /></label>
      <button disabled={busy}>Entrar a edición</button>{error && <p role="alert">{error}</p>}
    </form>
  </details>
}
