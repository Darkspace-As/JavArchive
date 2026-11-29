import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import ts from 'typescript'

const root = new URL('../src/', import.meta.url)
const src = file => readFileSync(new URL(file, root), 'utf8')
const parse = file => ts.createSourceFile(file, src(file), ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX)
const dictionary = new Map()
function walk(node, visit) { visit(node); ts.forEachChild(node, child => walk(child, visit)) }
walk(parse('i18n.tsx'), n => {
  if (!ts.isVariableDeclaration(n) || n.name.getText() !== 'translations') return
  assert.ok(ts.isObjectLiteralExpression(n.initializer))
  for (const p of n.initializer.properties) {
    assert.ok(ts.isPropertyAssignment(p) && ts.isStringLiteral(p.name))
    assert.ok(ts.isArrayLiteralExpression(p.initializer))
    const key = p.name.text
    assert.ok(!dictionary.has(key), 'Duplicate key: '+key)
    assert.equal(p.initializer.elements.length, 2)
    dictionary.set(key, p.initializer.elements.map(v => {
      assert.ok(ts.isStringLiteral(v) && v.text.trim())
      return v.text
    }))
  }
})
const placeholders = s => [...s.matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort()

test('Chinese keys have complete English and Japanese pairs and preserve placeholders', () => {
  assert.ok(dictionary.size >= 300)
  for (const [key, pair] of dictionary) for (const value of pair)
    assert.deepEqual(placeholders(value), placeholders(key), key)
})

test('all literal translation calls refer to defined entries', () => {
  const files = ['main.tsx','components.tsx','pwa.tsx', ...readdirSync(new URL('pages/',root)).filter(n=>n.endsWith('.tsx')).map(n=>'pages/'+n)]
  const missing = []
  for (const file of files) walk(parse(file), n => {
    if (ts.isCallExpression(n) && ts.isIdentifier(n.expression) &&
        ['t','tr'].includes(n.expression.text) && n.arguments.length && ts.isStringLiteral(n.arguments[0])) {
      const key = n.arguments[0].text
      if (!dictionary.has(key)) missing.push(file+': '+key)
    }
  })
  assert.deepEqual(missing, [])
})

test('navigation validates route names and never persists arbitrary state', async () => {
  const output = ts.transpileModule(src('navigation.ts'), {compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
  const {readView,writeView} = await import('data:text/javascript;base64,'+Buffer.from(output).toString('base64'))
  const allowed = ['home','works','settings']
  assert.equal(readView(null, allowed),'home')
  assert.equal(readView({javarchiveView:'works',id:'private'},allowed),'works')
  assert.equal(readView({javarchiveView:'unknown'},allowed),'home')
  const calls=[]
  const history = {pushState:(...a)=>calls.push(['push',...a]),replaceState:(...a)=>calls.push(['replace',...a])}
  writeView(history,'works')
  writeView(history,'home',true)
  assert.deepEqual(calls,[['push',{javarchiveView:'works'},''],['replace',{javarchiveView:'home'},'']])
})
