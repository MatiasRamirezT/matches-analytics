import { useEffect, useRef, useState } from 'react'
import type { SubmitEvent } from 'react'
import { apiBase } from '../../api/workspaces'

export default function OwnerAccess({ onLogin }: { onLogin: (key: string) => void }) {
  const pending = useRef<AbortController | null>(null)
  useEffect(() => () => pending.current?.abort(), [])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function login(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const key = String(new FormData(form).get('key') ?? '').trim()
    pending.current?.abort()
    const controller = new AbortController()
    pending.current = controller
    setBusy(true)
    setError('')
    try {
      const response = await fetch(apiBase + '/owner/session', {
        method: 'POST', headers: { Authorization: 'Bearer ' + key }, redirect: 'error', cache: 'no-store', signal: controller.signal,
      })
      if (response.status !== 204) throw new Error(response.status === 401 ? 'Clave de propietario no válida.' : 'No se pudo verificar el acceso.')
      form.reset()
      if (!controller.signal.aborted) onLogin(key)
    } catch (err) {
      if (!controller.signal.aborted) setError(err instanceof TypeError ? 'No se pudo conectar con la API.' : (err as Error).message)
    } finally { if (!controller.signal.aborted) setBusy(false) }
  }
  return <div className="panel owner-access">
    <form onSubmit={login}><label>Clave del propietario<input name="key" type="password" autoComplete="current-password" required /></label>
      <button disabled={busy}>Entrar a edición</button>{error && <p role="alert">{error}</p>}
    </form>
  </div>
}
