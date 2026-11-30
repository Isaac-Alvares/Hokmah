// Offline support: the page and index are fetched fresh when online (cached as fallback);
// book texts are cached on first read. Bump VERSION when the Bible text changes.
const VERSION='hokmah-v1';
const CORE=['./','index.html','manifest.webmanifest','dados/indice.json','icones/icon-192.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(VERSION).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==VERSION).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=='GET'||u.origin!==location.origin)return;
  const book=u.pathname.includes('/dados/livros/');
  e.respondWith(caches.open(VERSION).then(async c=>{
    if(book){const hit=await c.match(e.request);if(hit)return hit;const r=await fetch(e.request);if(r.ok)c.put(e.request,r.clone());return r}
    try{const r=await fetch(e.request);if(r.ok)c.put(e.request,r.clone());return r}
    catch(err){return (await c.match(e.request,{ignoreSearch:true}))||(await c.match('index.html'))}
  }));
});
