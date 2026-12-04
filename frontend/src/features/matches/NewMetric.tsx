import { useState } from 'react'
import type { SubmitEvent } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { request } from '../../api/catalogs'
import { apiBase } from '../../api/workspaces'

export default function NewMetric() {
  const cache = useQueryClient()
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    setBusy(true)
    try {
      await request(apiBase + '/stat-types', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(Object.fromEntries(new FormData(form))),
      })
      form.reset()
      await Promise.all(['stat-types', 'comparison'].map(key => cache.invalidateQueries({ queryKey: [key] })))
      setMessage('Métrica disponible en todos los espacios.')
    } catch (err) { setMessage((err as Error).message) }
    finally { setBusy(false) }
  }
  return <details className="panel"><summary>Añadir métrica al catálogo global</summary>
    <form onSubmit={submit}><fieldset disabled={busy} className="name-form">
      <label>Nombre de la métrica<input required name="name" maxLength={100} /></label>
      <label>Código (p. ej. pases_clave)<input required name="code" maxLength={43} pattern="[a-z][a-z0-9_]*" /></label>
      <label>Unidad<select name="unit"><option value="count">Cantidad</option><option value="percent">Porcentaje</option></select></label>
      <label>Tipo<select name="value_kind"><option value="INTEGER">Entero</option><option value="DECIMAL">Decimal</option></select></label>
      <button className="primary">Crear métrica</button></fieldset>
      {message && <p role="status">{message}</p>}
    </form></details>
}
