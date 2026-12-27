// 앱 화면과 회원 사진을 휴대폰에 저장해 두어 코트에서 인터넷이 약해도 열리게 함
const C='samhwan-v100';
const FILES=['./','index.html','og.png','manifest.json','config.js','icon-192.png','icon-512.png','icon-maskable-512.png','firebase-app-compat.js','firebase-firestore-compat.js',...Array.from({length:23},(_,i)=>`p/${String(i+1).padStart(2,'0')}.jpg`),...Array.from({length:23},(_,i)=>`pf/${String(i+1).padStart(2,'0')}.jpg`)];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES)));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('samhwan-')&&x!==C).map(x=>caches.delete(x)))));self.clients.claim()});
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
  e.respondWith(fetch(e.request).then(r=>{const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp));return r}).catch(()=>caches.match(e.request,{ignoreSearch:true})))});
