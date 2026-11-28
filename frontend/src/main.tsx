import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

type Health = { status: string; database: string; version: string }

function App() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState(false)
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setHealth(null)
    setError(false)
    fetch('/api/v1/health', { signal: controller.signal, cache: 'no-store' })
      .then(async (response) => {
        const result = await response.json() as Health
        if (!['ok', 'unavailable'].includes(result.status)) throw new Error('Invalid response')
        setHealth(result)
      })
      .catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [attempt])

  return <main>
    <header><span className="brand">JavArchive</span><span className="version">v0.1.0</span></header>
    <section className="intro">
      <p className="eyebrow">SYSTEM OVERVIEW / 工程初始化</p>
      <h1>你的独立资料空间</h1>
      <p>自托管、模块化、可扩展。基础服务状态直接来自后端健康检查。</p>
    </section>
    <section className="status" aria-live="polite">
      <div><span>API 服务</span><strong>{error ? '连接失败' : health ? '已连接' : '检查中'}</strong></div>
      <div><span>数据库</span><strong>{health ? health.database === 'connected' ? '已连接' : '不可用' : '未知'}</strong></div>
      <div><span>后端版本</span><strong>{health?.version ?? '未知'}</strong></div>
    </section>
    <button onClick={() => setAttempt(x => x + 1)}>重新检查</button>
    <footer>核心资料管理 API 已加入，完整网页资料库与插件功能仍待后续版本。</footer>
  </main>
}
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
