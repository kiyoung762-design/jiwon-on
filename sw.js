/* 「정책자금백서」 서비스 워커 — 앱 껍데기(HTML·CSS·JS·아이콘·포스터)만 캐시한다.
 * 외부 공식 기관 링크와 폰트는 건드리지 않는다. */
const CACHE = 'jiwon-on-shell-v1.2.1';
const FILES = [
  './',
  './index.html',
  './privacy.html',
  './css/app.css?v=1.2.1',
  './js/data.js?v=1.2.1',
  './js/data-startup.js?v=1.2.1',
  './js/engine.js?v=1.2.1',
  './js/app.js?v=1.2.1',
  './manifest.json',
  './assets/story_broker_smile_poster.jpg',
  './icons/icon.svg',
  './icons/favicon-32.png',
  './icons/icon-16.png',
  './icons/favicon.png',
  './icons/apple-touch-icon.png',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-192-maskable.png',
  './icons/icon-512-maskable.png'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE).then((c) => Promise.all(FILES.map((f) => c.add(f).catch(() => undefined))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return; // 외부 공식 링크는 그대로 통과

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put('./index.html', copy)).catch(() => undefined);
        return res;
      }).catch(() => caches.match('./index.html'))
    );
    return;
  }

  /* 홈 전면 드라마 영상(story_broker_smile_10s.mp4)은 첫 요청 뒤 런타임 캐시에 넣어 오프라인에서도 재생되게 한다 */
  e.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;
      return fetch(req).then((res) => {
        if (res && res.status === 200 && res.type === 'basic') {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => undefined);
        }
        return res;
      });
    })
  );
});
