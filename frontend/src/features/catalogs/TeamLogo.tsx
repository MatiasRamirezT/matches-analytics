import { useContext, useEffect, useState } from 'react'
import { apiFetch, OwnerContext } from '../../api/owner'

export default function TeamLogo({ url }: { url: string }) {
  const owner = useContext(OwnerContext)
  const [image, setImage] = useState('')
  useEffect(() => {
    if (!owner) return
    const controller = new AbortController()
    let objectUrl = ''
    async function load() {
      const response = await apiFetch(url, { signal: controller.signal })
      if (!response.ok) return
      const blob = await response.blob()
      if (controller.signal.aborted) return
      objectUrl = URL.createObjectURL(blob)
      setImage(objectUrl)
    }
    void load().catch(() => {})
    return () => { controller.abort(); if (objectUrl) URL.revokeObjectURL(objectUrl) }
  }, [owner, url])
  return (!owner || image) ? <img alt="" width={44} height={44} src={owner ? image : url} /> : null
}
