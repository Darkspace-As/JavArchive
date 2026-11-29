import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
const source=readFileSync(new URL('../public/sw.js',import.meta.url),'utf8')
function harness(){
  const handlers={}, stores=new Map(), calls=[]
  let online=true, claimed=false
  const caches={keys:async()=>[...stores.keys()],delete:async key=>stores.delete(key),open:async key=>{
    if(!stores.has(key))stores.set(key,new Map())
    const store=stores.get(key)
    return {put:async(k,v)=>store.set(k,v.clone()),match:async k=>store.get(k)?.clone()}
  }}
  runInNewContext(source,{URL,Response,Error,caches,self:{location:{origin:'https://example.test'},clients:{claim:async()=>{claimed=true}},addEventListener:(k,fn)=>{handlers[k]=fn}},fetch:async(req,options)=>{
    calls.push([req,options]);if(!online)throw Error('network unavailable')
    return new Response(req==='/offline.html'?'STATIC OFFLINE':'NETWORK DATA',{headers:{'content-type':'text/html'}})
  }})
  function lifecycle(k){let p;handlers[k]({waitUntil:v=>{p=v}});return p}
  function request(path,method='GET',mode='navigate'){let p;handlers.fetch({request:{url:new URL(path,'https://example.test').href,method,mode},respondWith:v=>{p=v}});return p}
  return {stores,calls,caches,lifecycle,request,offline:()=>{online=false},claimed:()=>claimed}
}
test('install caches only fixed offline page without credentials',async()=>{
  const h=harness();await h.lifecycle('install')
  assert.deepEqual([...h.stores.values()].flatMap(s=>[...s.keys()]),['/offline.html'])
  assert.equal(h.calls[0][1].credentials,'omit')
})
test('API, cross-origin, writes and asset requests are not intercepted',async()=>{
  const h=harness();for(const args of [['/api'],['/api/v1/personal/export'],['/api/v1/auth/me'],['/','POST'],['/assets/index.js','GET','cors'],['https://other.test/']])assert.equal(h.request(...args),undefined)
  assert.equal(h.calls.length,0)
})
test('online navigation is never written into offline cache; offline returns static notice',async()=>{
  const h=harness();await h.lifecycle('install')
  assert.equal(await(await h.request('/')).text(),'NETWORK DATA')
  h.offline();assert.equal(await(await h.request('/')).text(),'STATIC OFFLINE')
  assert.deepEqual([...h.stores.values()].flatMap(s=>[...s.keys()]),['/offline.html'])
})
test('activation removes only obsolete application caches',async()=>{
  const h=harness();await h.lifecycle('install');await h.caches.open('javarchive-offline-old');await h.caches.open('other-app')
  await h.lifecycle('activate');assert.equal(h.stores.has('javarchive-offline-old'),false);assert.equal(h.stores.has('other-app'),true);assert.equal(h.claimed(),true)
})
test('missing offline asset yields explicit unavailable response',async()=>{
  const h=harness();h.offline();assert.equal((await h.request('/')).status,503)
})
