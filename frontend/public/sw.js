/* No private API, application HTML, or user data is cached. */
const CACHE = 'javarchive-offline-v1.0.0-rc.3'
const OFFLINE = '/offline.html'
self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const response = await fetch(OFFLINE, { cache: 'reload', credentials: 'omit' })
    if (!response.ok || !response.headers.get('content-type')?.includes('text/html')) throw Error('Offline page unavailable')
    const cache = await caches.open(CACHE)
    await cache.put(OFFLINE, response)
  })())
})
self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) {
      if (name.startsWith('javarchive-offline-') && name !== CACHE) await caches.delete(name)
    }
    await self.clients.claim()
  })())
})
self.addEventListener('fetch', event => {
  const request = event.request
  const url = new URL(request.url)
  if (request.method !== 'GET' || url.origin !== self.location.origin ||
      url.pathname === '/api' || url.pathname.startsWith('/api/') || request.mode !== 'navigate') return
  event.respondWith(fetch(request).catch(async () => {
    const cache = await caches.open(CACHE)
    return (await cache.match(OFFLINE)) || new Response('Offline. Reconnect and reload.', {
      status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' }
    })
  }))
})
