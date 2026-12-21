const API = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '')
export async function request<T>(path:string, init?:RequestInit):Promise<T> {
  const controller = new AbortController()
  const timeout = window.setTimeout(()=>controller.abort(), path.startsWith('/ml/') || path.startsWith('/models/') ? 60000 : 15000)
  try {
    const response = await fetch(`${API}${path}`, {...init, signal:controller.signal})
    if (!response.ok) { const data = await response.json().catch(()=>({detail:'Request failed'})); throw new Error(data.detail || `Request failed (${response.status})`) }
    return await response.json()
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw new Error('The backend took too long to respond. Check the Workscope PowerShell window and retry.')
    if (error instanceof TypeError) throw new Error('Could not connect to the Workscope backend. Keep its PowerShell window open and retry.')
    throw error
  } finally { window.clearTimeout(timeout) }
}
export const apiUrl = API
