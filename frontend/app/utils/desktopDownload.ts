/** UI hint only. Never use this marker for authorization. */
export function isDentalDeskDesktop(): boolean {
  return typeof window !== 'undefined'
    && (window as Window & { __DENTAL_DESK_DESKTOP__?: boolean }).__DENTAL_DESK_DESKTOP__ === true
}

/** Same-origin authenticated blob has already been fetched by the caller.
 * Keep the URL alive long enough for WebView2 to start saving it.
 * No filesystem permissions, native IPC or public attachment URL.
 */
export function saveDownloadedBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = Array.from(filename, char => char.charCodeAt(0) < 32 || '<>:"/\\|?*'.includes(char) ? '_' : char).join('') || 'download'
  anchor.rel = 'noopener'
  document.body.appendChild(anchor)
  try {
    anchor.click()
  } finally {
    anchor.remove()
    setTimeout(() => URL.revokeObjectURL(url), 60_000)
  }
}
