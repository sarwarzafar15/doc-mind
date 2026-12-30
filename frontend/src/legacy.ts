import type {Chat} from './api'

let db:IDBDatabase
export async function loadChats():Promise<Chat[]>{
  db=await new Promise<IDBDatabase>((resolve,reject)=>{
    const open=indexedDB.open('docmind',1)
    open.onupgradeneeded=()=>open.result.createObjectStore('chats',{keyPath:'id'})
    open.onsuccess=()=>resolve(open.result)
    open.onerror=()=>reject(open.error)
  })
  return new Promise((resolve,reject)=>{
    const request=db.transaction('chats').objectStore('chats').getAll()
    request.onsuccess=()=>resolve((request.result as Chat[]).sort((a,b)=>b.updated-a.updated))
    request.onerror=()=>reject(request.error)
  })
}
export async function persist(next:Chat[],previous:Chat[]){
  if(!db)throw Error('Database unavailable')
  return new Promise<void>((resolve,reject)=>{
    const tx=db.transaction('chats','readwrite')
    tx.oncomplete=()=>resolve()
    tx.onabort=()=>reject(tx.error)
    const store=tx.objectStore('chats')
    const ids=new Set(next.map(c=>c.id))
    const old=new Set(previous)
    for(const c of previous)if(!ids.has(c.id))store.delete(c.id)
    for(const c of next)if(!old.has(c))store.put(c)
  })
}
