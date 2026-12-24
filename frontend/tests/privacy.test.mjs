import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'

const source=readFileSync(new URL('../src/privacy.ts',import.meta.url),'utf8')
const output=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {LOCK_KEY,requiresReauth,markReauth,autoLockEnabled}=await import('data:text/javascript;base64,'+Buffer.from(output).toString('base64'))

test('reauthentication latch survives reload and contains only a marker',()=>{
  const values=new Map()
  const access=()=>({
    getItem:k=>values.get(k)??null,
    setItem:(k,v)=>values.set(k,v),
    removeItem:k=>values.delete(k),
  })
  assert.equal(requiresReauth(access),false)
  assert.equal(markReauth(access,true),true)
  assert.deepEqual([...values],[[LOCK_KEY,'1']])
  assert.equal(requiresReauth(access),true)
  assert.equal(markReauth(access,false),true)
  assert.equal(requiresReauth(access),false)
})

test('storage failures require fresh authentication on reload',()=>{
  const denied=()=>{throw new Error('denied')}
  assert.equal(requiresReauth(denied),true)
  assert.equal(markReauth(denied,true),false)
  assert.equal(markReauth(denied,false),false)
})

test('background lock is explicitly enabled only',()=>{
  for(const value of ['', 'off', 'true', 'garbage'])assert.equal(autoLockEnabled(value),false)
  assert.equal(autoLockEnabled('on'),true)
})
