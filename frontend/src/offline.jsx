// Local preview only when the npm registry is unavailable.
import {useState} from 'react'
export function useUI(){
  const [dark,setDark]=useState(localStorage.theme==='dark')
  const [collapsed,setCollapsed]=useState(localStorage.sidebar==='closed')
  return {dark,collapsed,toggleTheme(){localStorage.theme=dark?'light':'dark';setDark(!dark)},
    toggleSidebar(){localStorage.sidebar=collapsed?'open':'closed';setCollapsed(!collapsed)}}
}
export function Answer({children}){return <p style={{whiteSpace:'pre-wrap'}}>{children}</p>}
export async function post(url,data,headers={}){
  const file=data instanceof FormData
  const res=await fetch(url,{method:'POST',headers:file?headers:{...headers,'Content-Type':'application/json'},
    body:file?data:JSON.stringify(data),signal:AbortSignal.timeout(150000)})
  const body=await res.json()
  if(!res.ok)throw Object.assign(new Error(body.detail),{status:res.status})
  return body
}
