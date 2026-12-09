import { useState } from 'react'

interface ShareLinkProps {
  url: string
}

export function ShareLink({ url }: ShareLinkProps) {
  const [copied, setCopied] = useState(false)

  async function copy() {
    try {
      await navigator.clipboard.writeText(url)
      setCopied(true)
    } catch {
      // Clipboard can be blocked; the link is still visible to copy by hand.
    }
  }

  return (
    <div className="row">
      <input className="grow" readOnly value={url} aria-label="Share link" />
      <button type="button" onClick={() => void copy()}>
        {copied ? 'Copied' : 'Copy link'}
      </button>
    </div>
  )
}
