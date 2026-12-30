import {post} from './runtime'
export const base = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')
export type Section = {page:number|null,text:string}
export type Source = Section & {id:number}
export type Mode = 'summary'|'insights'|'actions'|'ask'
export type Reply = {answer:string,sources:Source[]}
export type Turn = Reply & {question:string,mode:Mode}
export type Attachment = {name:string,bytes:number,sections:Section[],handle:string,chunks:number}
export type Chat = {id:string,title:string,updated:number,doc?:Attachment,turns:Turn[]}
function workspaceHeaders(){
  const token=localStorage.workspaceToken
  return token?{Authorization:'Bearer '+token}:{}
}
export function upload(file:File):Promise<Attachment>{
  const data=new FormData()
  data.append('file',file)
  return post(base+'/upload',data,workspaceHeaders()).then((res:Attachment)=>({...res,name:file.name,bytes:file.size}))
}
export function forget(handle:string){
  return post(base+'/forget',{handle},workspaceHeaders()).catch(()=>{})
}
export async function ask(chatId:string,doc:Attachment,turns:Turn[],mode:Mode,question:string):Promise<{reply:Reply,doc:Attachment}>{
  const history=turns.slice(-2).flatMap(t=>[t.question.slice(0,600),t.answer.slice(0,600)])
  const token=localStorage.workspaceToken
  const send=()=>post(base+'/chat',{handle:doc.handle,history,mode,question,chat_id:token?chatId:undefined},
    token?{Authorization:'Bearer '+token}:{})
  try{return {reply:await send(),doc}}
  catch(error){
    if((error as {status?:number}).status!==410)throw error
    doc={...doc,...await post(base+'/restore',{sections:doc.sections},workspaceHeaders())}
    return {reply:await send(),doc}
  }
}
