// The firm's own count of visits (2026-12-17). One small message per page opened goes to Keiri Tech's counter
// (POST https://keiritech.com/api/track, api/src/routes/track.mjs in the keiritech repo): the page's path, the host of
// the site the visitor came from, the kind of device, the campaign tags of a shared link, and whether this is the
// first page of a visit (sessionStorage) and of a browser that has not been here before (localStorage). No cookie, no
// id, nothing typed or about the person; privacy.md says so. The figures are read on /traffic/ (tools/traffic.js), which is not counted itself.
// Only the live site counts: a local preview sends nothing.
(function () {
  if (!/^(www\.)?garp\.co\.in$/.test(location.hostname) || navigator.webdriver || location.pathname === '/traffic/') return;
  var v = 0, n = 0, c = '', d = 'desktop', path = location.pathname, ref = '';
  try {
    if (!sessionStorage.getItem('garp-visit')) { sessionStorage.setItem('garp-visit', '1'); v = 1; }
    if (!localStorage.getItem('garp-seen')) { localStorage.setItem('garp-seen', '1'); n = 1; }
  } catch (x) { v = 1; }
  try {
    var q = new URLSearchParams(location.search), src = q.get('utm_source');
    if (src) { c = [src, q.get('utm_medium') || '', q.get('utm_campaign') || ''].join('|').toLowerCase().slice(0, 80); }
    if (document.referrer) ref = new URL(document.referrer).hostname;
    var w = Math.min(window.innerWidth || 1e9, screen.width || 1e9);
    d = w < 768 ? 'phone' : w < 1100 && matchMedia('(pointer: coarse)').matches ? 'tablet' : 'desktop';
  } catch (x) {}
  // the "page not here" page is served at the address that was asked for: count that address as not found
  var canon = document.querySelector('link[rel=canonical]');
  if (canon && /\/404\.html$/.test(canon.href)) path = '/404' + (/^\/[\w\/.\-]{1,100}$/.test(path) ? path : '/other');
  var url = 'https://keiritech.com/api/track', body = JSON.stringify({ p: 'garp', path: path, ref: ref, v: v, n: n, d: d, c: c });
  try { if (navigator.sendBeacon && navigator.sendBeacon(url, new Blob([body], { type: 'text/plain' }))) return; } catch (x) {}
  try { fetch(url, { method: 'POST', mode: 'no-cors', credentials: 'omit', keepalive: true, headers: { 'content-type': 'text/plain' }, body: body }).catch(function () {}); } catch (x) {}
})();
