import axios from 'axios'
import { create } from 'zustand'
import Markdown from 'react-markdown'
import '@fontsource-variable/inter'

export const useUI = create(set => ({
  dark: localStorage.theme === 'dark', collapsed: localStorage.sidebar === 'closed',
  toggleTheme() { set(s => ({ dark: (localStorage.theme = s.dark ? 'light' : 'dark') === 'dark' })) },
  toggleSidebar() { set(s => ({ collapsed: (localStorage.sidebar = s.collapsed ? 'open' : 'closed') === 'closed' })) }
}))
export function Answer({children}) {
  return <Markdown skipHtml disallowedElements={['img','a']} unwrapDisallowed>{children}</Markdown>
}
export async function post(url, data, headers={}) {
  try { return (await axios.post(url, data, {timeout: 150000, headers})).data }
  catch (e) {
    throw Object.assign(new Error(e.response?.data?.detail || 'Cannot reach DocMind. The service may be waking up. Try again.'), { status: e.response?.status })
  }
}
