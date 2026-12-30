import {base, type Chat} from './api'
import * as local from './legacy'

let token = ''
let revision = 0
let incremental = false
export let cloud = false
let lastSaved: Chat[] = []
let queue = Promise.resolve()

async function request(path:string, body:unknown) {
  const response = await fetch(base+'/history/'+path, {
    method:'POST', cache:'no-store', signal:AbortSignal.timeout(30000),
    headers:{'Content-Type':'application/json', Authorization:'Bearer '+token},
    body:JSON.stringify(body)
  })
  const data = await response.json()
  if(!response.ok) throw new Error(data.detail || 'Database unavailable')
  return data
}

export async function loadChats():Promise<Chat[]> {
  const result = await fetch(base+'/storage',{cache:'no-store',signal:AbortSignal.timeout(30000)})
  if(!result.ok) throw Error('Storage service unavailable')
  const {mode,schema} = await result.json()
  incremental = schema==='001_relational'
  cloud = mode==='neon'
  if(!cloud){
    if(mode!=='local'||localStorage.workspaceToken) throw Error('Neon connection is not configured.')
    lastSaved = await local.loadChats()
    return lastSaved
  }
  token = localStorage.workspaceToken || Array.from(crypto.getRandomValues(new Uint8Array(32)),
    byte=>byte.toString(16).padStart(2,'0')).join('')
  localStorage.workspaceToken = token
  const snapshot = await request('load',{})
  revision = snapshot.revision
  lastSaved = snapshot.chats
  return lastSaved
}

export function persist(next:Chat[]) {
  const save = queue.then(async()=>{
    if(next===lastSaved) return
    if(cloud){
      const chats = next.filter(c=>c.doc || c.turns.length || c.title!=='New chat')
      if(!revision && !chats.length) return
      const order = chats.map(c=>c.id)
      const current = new Set(order)
      const old = new Set(lastSaved)
      const removed = lastSaved.filter(c=>!current.has(c.id)).map(c=>c.id)
      const changed = chats.filter(c=>!old.has(c))
      const result = incremental
        ? await request('patch',{revision,order,removed,chats:changed})
        : await request('save',{revision,chats})
      revision = result.revision
    } else {
      await local.persist(next,lastSaved)
    }
    lastSaved = next
  })
  queue = save.catch(()=>{})
  return save
}

export async function importLocal(current:Chat[]){
  const legacy = await local.loadChats()
  const ids = new Set(current.map(c=>c.id))
  const extra = legacy.filter(c=>!ids.has(c.id) && (c.doc || c.turns.length || c.title!=='New chat'))
  const merged = [...current,...extra]
  if(extra.length) await persist(merged)
  return merged
}

export async function clearLegacy(){
  const records = await local.loadChats()
  await local.persist([],records)
}
