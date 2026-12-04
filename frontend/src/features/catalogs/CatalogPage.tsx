import TeamLogo from './TeamLogo'
import { OwnerContext } from '../../api/owner'
import { useContext, useState } from 'react'
import { useForm } from 'react-hook-form'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { zodResolver } from '@hookform/resolvers/zod'
import { fetchWorkspaces } from '../../api/workspaces'
import { catalogUrl, changeCatalog, listCatalog, nameSchema } from '../../api/catalogs'
import type { CatalogAction, CatalogItem, CatalogKind } from '../../api/catalogs'
import './catalog.css'

const labels = {
  teams: { singular: 'equipo', plural: 'equipos', create: 'Crear equipo' },
  competitions: { singular: 'competición', plural: 'competiciones', create: 'Crear competición' },
}

export default function CatalogPage({ kind }: { kind: CatalogKind }) {
  const spaces = useQuery({ queryKey: ['workspaces'], queryFn: ({ signal }) => fetchWorkspaces(signal) })
  const [selection, setSelection] = useState<number>()
  if (!spaces.data) {
    if (spaces.isError) return <div className="panel notice" role="alert">No se pudieron cargar los espacios. <button onClick={() => void spaces.refetch()}>Reintentar</button></div>
    return <p role="status">{spaces.isPaused ? 'Esperando conexión.' : 'Cargando espacios.'}</p>
  }
  if (!spaces.data.length) return <p className="panel" role="status">Todavía no hay espacios de trabajo.</p>
  const active = spaces.data.find(space => space.id === selection) ?? spaces.data[0]
  return <div className="catalog-manager">
    <label className="workspace-select">Espacio de trabajo
      <select value={active.id} onChange={event => setSelection(Number(event.target.value))}>
        {spaces.data.map(space => <option key={space.id} value={space.id}>{space.name}</option>)}
      </select>
    </label>
    <CatalogEditor key={kind + active.id} kind={kind} workspace={active.id} />
  </div>
}

function CatalogEditor({ kind, workspace }: { kind: CatalogKind; workspace: number }) {
  const owner = useContext(OwnerContext)
  const label = labels[kind]
  const cache = useQueryClient()
  const key = [kind, workspace]
  const catalog = useQuery({ queryKey: key, queryFn: ({ signal }) => listCatalog(kind, workspace, signal) })
  const [editing, setEditing] = useState<number | null>(null)
  const [removing, setRemoving] = useState<{ id: number; action: 'delete' | 'removeLogo' } | null>(null)
  const [notice, setNotice] = useState('')
  const [fileError, setFileError] = useState('')
  const form = useForm<{ name: string }>({ resolver: zodResolver(nameSchema), defaultValues: { name: '' } })
  const mutation = useMutation({
    mutationFn: (change: CatalogAction) => changeCatalog(kind, workspace, change),
    onMutate: () => { setNotice(''); setFileError('') },
    onSuccess: async (_, change) => {
      if (change.action === 'create' || change.action === 'rename' || change.action === 'delete' && change.id === editing) {
        setEditing(null)
        form.reset({ name: '' })
      }
      setRemoving(null)
      setNotice(change.action === 'delete' ? 'Registro eliminado.' : 'Cambios guardados.')
      await cache.invalidateQueries({ queryKey: key })
    },
  })

  function edit(item: CatalogItem) {
    setEditing(item.id)
    setRemoving(null)
    mutation.reset()
    setFileError('')
    setNotice('')
    form.reset({ name: item.name })
    form.setFocus('name')
  }

  return <>
    {owner && <section className="panel">
      <h2>{editing === null ? label.create : 'Editar ' + label.singular}</h2>
      <form onSubmit={form.handleSubmit(({ name }) => mutation.mutate(editing === null
        ? { action: 'create', name } : { action: 'rename', id: editing, name }))}>
        <fieldset className="name-form" disabled={mutation.isPending}>
          <label>Nombre<input {...form.register('name')} maxLength={150} aria-invalid={!!form.formState.errors.name}
            aria-describedby={form.formState.errors.name ? 'name-error' : undefined} /></label>
          <button className="primary">{editing === null ? label.create : 'Guardar nombre'}</button>
          {editing !== null && <button type="button" onClick={() => { setEditing(null); form.reset({ name: '' }); mutation.reset() }}>Cancelar edición</button>}
        </fieldset>
        {form.formState.errors.name && <p role="alert" id="name-error">{form.formState.errors.name.message}</p>}
      </form>
    </section>}
    {mutation.isError && <p className="feedback" role="alert">{mutation.error.message}</p>}
    {fileError && <p className="feedback" role="alert">{fileError}</p>}
    {notice && <p className="feedback" role="status">{notice}</p>}
    <section className="panel">
      <h2>{kind === 'teams' ? 'Equipos registrados' : 'Competiciones registradas'}</h2>
      {catalog.isLoading && <p role="status">Cargando registros…</p>}
      {catalog.isPaused && <p role="status">Esperando conexión.</p>}
      {catalog.isError && <p role="alert">No se pudo actualizar la lista. <button onClick={() => void catalog.refetch()}>Reintentar</button></p>}
      {catalog.data?.length === 0 && <p>Todavía no hay {label.plural} en este espacio.</p>}
      {owner && kind === 'teams' && !!catalog.data?.length && <p className="hint">Escudos en PNG, JPEG o WebP, hasta 2 MiB.</p>}
      <ul>{catalog.data?.map(item => (
        <li key={item.id} className="record">
          <div className="identity">
            {kind === 'teams' && (item.logo_path
              ? <TeamLogo key={item.logo_path} url={catalogUrl(kind, workspace, '/' + item.id + '/logo') + '&v=' + encodeURIComponent(item.logo_path)} />
              : <span aria-hidden="true" className="initial">{item.name.slice(0, 1).toUpperCase()}</span>)}
            <strong>{item.name}</strong>
          </div>
          {owner && <div className="actions">
            <button disabled={mutation.isPending} aria-label={'Editar ' + item.name} onClick={() => edit(item)}>Editar</button>
            {kind === 'teams' && <label className="file-action">{item.logo_path ? 'Cambiar escudo' : 'Subir escudo'}
              <input type="file" accept="image/png,image/jpeg,image/webp" disabled={mutation.isPending}
                aria-label={'Escudo de ' + item.name} onChange={event => {
                  const file = event.target.files?.[0]
                  event.target.value = ''
                  if (!file) return
                  if (file.size > 2 * 1024 * 1024 || (file.type && !['image/png', 'image/jpeg', 'image/webp'].includes(file.type))) {
                    mutation.reset()
                    setNotice('')
                    setFileError('Selecciona un escudo PNG, JPEG o WebP de hasta 2 MiB.')
                    return
                  }
                  mutation.mutate({ action: 'logo', id: item.id, file })
                }} />
            </label>}
            {kind === 'teams' && item.logo_path && <button disabled={mutation.isPending}
              aria-label={'Quitar escudo de ' + item.name}
              onClick={() => { setRemoving({ id: item.id, action: 'removeLogo' }); mutation.reset() }}>Quitar escudo</button>}
            <button disabled={mutation.isPending} aria-label={'Eliminar ' + item.name}
              onClick={() => { setRemoving({ id: item.id, action: 'delete' }); setNotice(''); mutation.reset() }}>Eliminar</button>
          </div>}
          {owner && removing?.id === item.id && <div className="confirm">
            <p>{removing.action === 'delete' ? '¿Eliminar «' + item.name + '» de este espacio?' : '¿Quitar el escudo de «' + item.name + '»?'}</p>
            <button className="primary" disabled={mutation.isPending} onClick={() => mutation.mutate(removing)}>Confirmar eliminación</button>
            <button disabled={mutation.isPending} onClick={() => { setRemoving(null); mutation.reset() }}>Cancelar</button>
          </div>}
        </li>
      ))}</ul>
    </section>
  </>
}
