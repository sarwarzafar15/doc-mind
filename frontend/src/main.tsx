import {loadChats,persist,cloud,importLocal,clearLegacy} from './storage'
import {useState,useRef,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {BookOpenText,PanelLeft,Plus,Search,Settings,Moon,Sun,Trash2,Pencil,MessageSquare,FileText,Upload,ArrowUp,Copy,RotateCw,ListChecks,Lightbulb,AlignLeft,LoaderCircle,X,Monitor,ShieldCheck} from 'lucide-react'
import {ask,upload,forget,type Chat,type Mode} from './api'
import {Answer,useUI} from './runtime'
import './style.css'

const actions = [['summary','Summarize',AlignLeft],['insights','Key insights',Lightbulb],['actions','Action items',ListChecks]] as const
const blank=():Chat=>({id:crypto.randomUUID(),title:'New chat',updated:Date.now(),turns:[]})
function group(time:number){
  const now=new Date(), then=new Date(time)
  if(now.toDateString()===then.toDateString())return 'Today'
  now.setDate(now.getDate()-1)
  return now.toDateString()===then.toDateString()?'Yesterday':'Earlier'
}
function App({initial}:{initial:Chat[]}){
 const {dark,collapsed,toggleTheme,toggleSidebar}=useUI()
 const [chats,setChats]=useState<Chat[]>(()=>initial.length?initial:[blank()])
 const [active,setActive]=useState(chats.find(c=>c.id===localStorage.active)?.id??chats[0].id)
 const [error,fail]=useState(''),[busy,wait]=useState(''),[query,search]=useState('')
 const questionForm=useRef<HTMLFormElement>(null)
 const [mobile,show]=useState(false),[drag,highlight]=useState(false)
 const [copied,mark]=useState(-1)
 const input=useRef<HTMLInputElement>(null),modal=useRef<HTMLDialogElement>(null),bottom=useRef<HTMLDivElement>(null)
 const chat=chats.find(c=>c.id===active)??chats[0], doc=chat.doc
 useEffect(()=>{bottom.current?.scrollIntoView({block:'end'})},[active,chat.turns.length,busy])
 function select(id:string){setActive(id);show(false);fail('');questionForm.current?.reset();mark(-1)}
 function update(next:Chat){
   setChats(all=>[next,...all.filter(c=>c.id!==next.id)])
 }
 function add(){const c=blank();update(c);search('');select(c.id)}
 function remove(items:Chat[]){
   if(!confirm(items.length===1?'Delete this conversation and its document?':'Clear all conversations and documents?'))return
   const keep=chats.filter(c=>!items.includes(c))
   if(!keep.length)keep.push(blank())
   setChats(keep)
   if(!keep.some(c=>c.id===active))select(keep[0].id)
   items.forEach(c=>{if(c.doc)void forget(c.doc.handle)})
   modal.current?.close()
 }
 async function attach(file?:File){
   if(!file||doc||busy)return
   if(!/\.(pdf|docx|txt)$/i.test(file.name)||file.size>5242880||!file.size)return fail('Choose a nonempty PDF, DOCX or TXT up to 5 MB.')
   wait('Reading and indexing your document…');fail('')
   try{
     const doc=await upload(file)
     update({...chat,doc,title:chat.title==='New chat'?file.name.replace(/\.[^.]+$/,''):chat.title,updated:Date.now()})
   }catch(e){fail((e as Error).message)}finally{wait('')}
 }
 async function send(mode:Mode,question:string,retry=false){
   if(!doc||busy)return
   if(!question.trim())return fail('Enter a question before sending.')
   wait(mode==='ask'?'Finding evidence…':'Reviewing all sections…');fail('')
   try{
     const turns=retry?chat.turns.slice(0,-1):chat.turns
     const result=await ask(doc,turns,mode,question.trim())
     update({...chat,doc:result.doc,turns:[...turns,{question:question.trim(),mode,...result.reply}],updated:Date.now()})
     if(mode==='ask'&&!retry)questionForm.current?.reset()
   }catch(e){fail((e as Error).message)}finally{wait('')}
 }
 const [storageError,storageFail]=useState('')
 const [saving,setSaving]=useState(false)
 const [attempt,retrySave]=useState(0)
 useEffect(()=>{localStorage.active=active},[active])
 useEffect(()=>{
   let current=true
   setSaving(true)
   void persist(chats).then(()=>{
     if(current)storageFail('')
   }).catch(e=>{
     if(current)storageFail('Changes unsaved. '+e.message)
   }).finally(()=>{if(current)setSaving(false)})
   return ()=>{current=false}
 },[chats,attempt])
 useEffect(()=>{
   if(!saving&&!storageError)return
   const warn=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=true}
   window.addEventListener('beforeunload',warn)
   return ()=>window.removeEventListener('beforeunload',warn)
 },[saving,storageError])
 async function migrate(clear=false){
   if(!confirm(clear?'Permanently delete all old browser copies? Neon chats will remain.':'Copy old chats and extracted text from this browser to Neon? Use public files only.'))return
   modal.current?.close()
   wait('Updating history…')
   try{
     if(clear){await clearLegacy();alert('Old browser copies deleted.')}
     else {
       const merged=await importLocal(chats)
       setChats(merged)
       alert((merged.length-chats.length)+' conversations imported. Old browser copies remain until you remove them in Settings.')
     }
   }catch(e){fail((e as Error).message)}finally{wait('')}
 }
 const filtered=chats.filter(c=>[c.title,c.doc?.name,...c.turns.flatMap(t=>[t.question,t.answer])].join(' ').toLowerCase().includes(query.toLowerCase()))
 const theme=<button title="Toggle theme" onClick={toggleTheme}>{dark?<Sun/>:<Moon/>}</button>
 return <div className={'app '+(dark?'dark ':'')+(collapsed?'closed ':'')+(mobile?'mobile':'')}>
 {mobile&&<button className="shade" aria-label="Close sidebar" onClick={()=>show(false)}/>}
 <aside>
  <div className="brand"><b><BookOpenText/></b>DocMind<button className="ml-auto" title="Collapse sidebar" onClick={()=>mobile?show(false):toggleSidebar()}><PanelLeft/></button></div>
  <button className="primary w-full" disabled={!!busy} onClick={add}><Plus/>New chat</button>
  <label className="search"><Search/><input placeholder="Search chats" value={query} onChange={e=>search(e.target.value)}/></label>
  <nav>{['Today','Yesterday','Earlier'].map(g=>{
   const items=filtered.filter(c=>group(c.updated)===g)
   return items.length?<section key={g}><h3>{g}</h3>{items.map(c=><div key={c.id} className={'row '+(chat===c?'current':'')}>
    <button className="flex-1 min-w-0" disabled={!!busy} onClick={()=>select(c.id)}><MessageSquare/><span className="truncate">{c.title}</span></button>
    <button title="Rename" disabled={!!busy} onClick={()=>{const name=prompt('Chat title',c.title)?.trim();if(name)update({...c,title:name.slice(0,100),updated:Date.now()})}}><Pencil/></button>
    <button title="Delete" disabled={!!busy} onClick={()=>remove([c])}><Trash2/></button>
   </div>)}</section>:null
  })}{!filtered.length&&<p>No matching chats</p>}</nav>
  <div className="settings"><button onClick={()=>modal.current?.showModal()}><Settings/>Settings</button>{theme}</div>
 </aside>
 <main>
  <header><button className="expand" title="Show sidebar" onClick={()=>matchMedia('(max-width: 760px)').matches?show(true):toggleSidebar()}><PanelLeft/></button>
   <span className="truncate font-semibold">{chat.title}</span>
   <small className="ml-auto flex items-center gap-2 whitespace-nowrap"><Monitor/> {saving?'Saving…':storageError?'Unsaved':cloud?'Neon · This profile':'This browser only'}</small>
  </header>
  <div className="scroll">
  {!doc?<div className="welcome">
   <div className="papers" aria-hidden><i/><i/><b><FileText/></b></div>
   <h1>Chat with your document</h1>
   <p>Explore the details, find answers and check the sources.</p>
   <div className={'drop '+(drag?'drag':'')} onDragOver={e=>{e.preventDefault();highlight(true)}} onDragLeave={()=>highlight(false)} onDrop={e=>{e.preventDefault();highlight(false);void attach(e.dataTransfer.files[0])}}>
    <h2>Drop a document here</h2><p>PDF, DOCX or TXT · Up to 5 MB · 50 PDF pages</p>
    <input hidden type="file" ref={input} accept=".pdf,.docx,.txt" onChange={e=>{void attach(e.target.files?.[0]);e.target.value=''}}/>
    <button className="primary" disabled={!!busy} onClick={()=>input.current?.click()}><Upload/>Choose file</button>
   </div>
   <div className="features">{actions.map(([key,label,Icon])=><span key={key}><Icon/>{label}</span>)}</div>
  </div>:<article>
   <div className="attachment"><FileText/><div className="min-w-0"><h2 className="truncate">{doc.name}</h2>
   <small>{Math.ceil(doc.bytes/1024)} KB · {doc.sections.reduce((n,s)=>n+s.text.split(/\s+/).length,0).toLocaleString()} words · {doc.chunks} chunks {doc.sections[0].page?' · '+doc.sections.length+' text pages':''}</small></div></div>
   <div className="features">{actions.map(([key,label,Icon])=><button disabled={!!busy} key={key} onClick={()=>send(key,label)}><Icon/>{label}</button>)}</div>
   {chat.turns.map((t,i)=><section key={i}>
    <div className="question">{t.question}</div>
    <h2 className="flex items-center gap-2"><BookOpenText/>DocMind</h2>
    <div className="answer"><Answer>{t.answer}</Answer></div>
    {t.sources.map(s=><details key={s.id}><summary>[{s.id}] {s.page?'Page '+s.page:'Passage '+s.id}</summary>{s.text}</details>)}
    <div className="flex"><button onClick={async()=>{try{await navigator.clipboard.writeText(t.answer);mark(i);setTimeout(()=>mark(-1),1800)}catch{fail('Clipboard unavailable. Select the text to copy.')}}}><Copy/>{copied===i?'Copied':'Copy'}</button>
    {i===chat.turns.length-1&&<button disabled={!!busy} onClick={()=>send(t.mode,t.question,true)}><RotateCw/>Regenerate</button>}</div>
   </section>)}
   <div ref={bottom}/>
  </article>}
  </div>
  <footer>{storageError&&<p role="alert">{storageError}<button disabled={saving} onClick={()=>retrySave(n=>n+1)}>Retry save</button></p>}
  {busy&&<p role="status"><LoaderCircle className="animate-spin"/>{busy}</p>}
  {error&&<p role="alert">{error}</p>}
  <form ref={questionForm} onSubmit={e=>{e.preventDefault();void send('ask',String(new FormData(e.currentTarget).get('question')??''))}}>
   <input aria-label="Question" disabled={!doc||!!busy} name="question" required maxLength={1500} placeholder={doc?'Ask about your document…':'Upload a document to start chatting'}/>
   <button className="primary" type="submit" title="Send" aria-label="Send question" disabled={!doc||!!busy}><ArrowUp/></button>
  </form>
  <small><ShieldCheck/>{cloud?'Neon stores chats and extracted text. ':''}Gemini receives questions and excerpts. Document-wide actions send all text in batches. Use public files only.</small>
  </footer>
 </main>
 <dialog ref={modal}><button className="float-right" title="Close" onClick={()=>modal.current?.close()}><X/></button><h2>Settings</h2>
 <p>{cloud?'Neon stores chats and extracted text. This browser holds the only access token. Clearing site data loses access. Delete chats here first.':'Neon is not configured. Chats stay in this browser.'} Anyone using this profile can read them. The server processes uploads and holds temporary indexes. Gemini receives excerpts and recent context.</p>
 {cloud&&<>
 <button disabled={!!busy||saving||!!storageError} onClick={()=>migrate()}>Import old browser chats to Neon</button>
 <button disabled={!!busy||saving||!!storageError} onClick={()=>migrate(true)}>Delete old browser copies</button>
 </>}
 <button disabled={!!busy} onClick={()=>remove(chats)}><Trash2/>Clear all chats and documents</button></dialog>
 </div>
}
const root=createRoot(document.getElementById('root')!)
async function start(){
  root.render(<p className="p-6">Loading your chats…</p>)
  try{root.render(<App initial={await loadChats()}/>)}catch{
    root.render(<div className="p-6" role="alert">Could not load chat history. Check the API and database connection.
      <button className="primary" onClick={start}>Retry</button></div>)
  }
}
void start()
