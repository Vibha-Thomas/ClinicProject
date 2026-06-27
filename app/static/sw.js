/**
 * service-worker.js — Maruthi Dental Clinic PWA
 *
 * STRATEGY:
 *  - Cache-FIRST for static assets (CSS, JS, fonts, icons, manifest)
 *  - Network-FIRST for ALL other requests (patient data, HTML pages, API)
 *
 * SECURITY:
 *  - Patient data and medical records are NEVER cached.
 *  - Only versioned static assets go into cache.
 *  - Cache is invalidated on every version bump (CACHE_VERSION).
 */

const CACHE_VERSION = 'mdc-static-v1';

// Only these static asset patterns are ever cached
const STATIC_PATTERNS = [
  /\/static\/css\//,
  /\/static\/js\//,
  /\/static\/icons\//,
  /\/static\/manifest\.json$/,
  // CDN fonts and icons (tailwind, alpinejs loaded from CDN)
  /fonts\.googleapis\.com/,
  /fonts\.gstatic\.com/,
];

const OFFLINE_PAGE = '/static/offline.html';

// ── Install ───────────────────────────────────────────────────────────────────
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_VERSION)
      .then(cache => cache.add(OFFLINE_PAGE))
      .then(() => self.skipWaiting())
  );
});

// ── Activate ──────────────────────────────────────────────────────────────────
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(
        keys
          .filter(key => key !== CACHE_VERSION)
          .map(key => caches.delete(key))
      )
    ).then(() => self.clients.claim())
  );
});

// ── Fetch ─────────────────────────────────────────────────────────────────────
self.addEventListener('fetch', event => {
  const url = event.request.url;
  const isStatic = STATIC_PATTERNS.some(pattern => pattern.test(url));

  // Only handle GET requests
  if (event.request.method !== 'GET') return;

  if (isStatic) {
    // Cache-first for static assets
    event.respondWith(
      caches.match(event.request).then(cached => {
        if (cached) return cached;
        return fetch(event.request).then(response => {
          // Only cache valid responses
          if (response && response.status === 200 && response.type !== 'opaque') {
            const clone = response.clone();
            caches.open(CACHE_VERSION).then(cache => cache.put(event.request, clone));
          }
          return response;
        });
      })
    );
  } else {
    // Network-first for everything else (patient data, pages, API)
    event.respondWith(
      fetch(event.request).catch(() => {
        // Offline fallback only for navigation requests (page loads)
        if (event.request.mode === 'navigate') {
          return caches.match(OFFLINE_PAGE);
        }
        return new Response('', { status: 503 });
      })
    );
  }
});
