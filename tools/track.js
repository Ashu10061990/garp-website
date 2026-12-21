// The firm's own count of visits (2026-12-17). One small message per page opened goes to Keiri Tech's counter
// (POST https://keiritech.com/api/track, api/src/routes/track.mjs in the keiritech repo): the page's path, the host of
// the site the visitor came from, the kind of device, the campaign tags of a shared link, and whether this is the
// first page of a visit (sessionStorage) and of a browser that has not been here before (localStorage). No cookie,
// nothing typed or about the person. Since 2026-12-21 each visit is also logged one by one for 180 days: a random id for
// the visit (`garp-vid`, sessionStorage; its first eight characters are the time it began) and one for the browser
// (`garp-vis`, localStorage), and what was done on the page goes to POST /api/track/act: the label of a link or button
// clicked, that a form was sent, the seconds the page was in view and how far it was scrolled. Never what was typed or
// searched for; numbers and addresses in a label are blanked. privacy.md says all of this: change both together. The figures are read on /traffic/ (tools/traffic.js), which is not counted itself.
// Only the live site counts: a local preview sends nothing.
(function () {
  if (!/^(www\.)?garp\.co\.in$/.test(location.hostname) || navigator.webdriver || location.pathname === '/traffic/') return;
  var v = 0, n = 0, vid = '', vis = '', c = '', d = 'desktop', path = location.pathname, ref = '';
  function rnd(k) { var a = new Uint32Array(k), s = ''; crypto.getRandomValues(a); for (var i = 0; i < k; i++) s += (a[i] % 36).toString(36); return s; }
  try {
    vid = sessionStorage.getItem('garp-vid') || ''; vis = localStorage.getItem('garp-vis') || '';
    if (!/^[0-9a-z]{14}$/.test(vid)) { vid = Date.now().toString(36) + rnd(6); sessionStorage.setItem('garp-vid', vid); }
    if (!/^[0-9a-z]{10}$/.test(vis)) { vis = rnd(10); localStorage.setItem('garp-vis', vis); }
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
  function post(url, o) {
    var body = JSON.stringify(o);
    try { if (navigator.sendBeacon && navigator.sendBeacon(url, new Blob([body], { type: 'text/plain' }))) return; } catch (x) {}
    try { fetch(url, { method: 'POST', mode: 'no-cors', credentials: 'omit', keepalive: true, headers: { 'content-type': 'text/plain' }, body: body }).catch(function () {}); } catch (x) {}
  }
  var url = 'https://keiritech.com/api/track';
  post(url, { p: 'garp', path: path, ref: ref, v: v, n: n, d: d, c: c, s: vid, r: vis });
  if (!vid) return;

  var acts = [], count = 0, t0 = Date.now(), seen = document.visibilityState === 'visible' ? t0 : 0, scrolled = 0, timer = null;
  function flush() { clearTimeout(timer); timer = null; while (acts.length) post(url + '/act', { p: 'garp', s: vid, a: acts.splice(0, 30) }); }
  function act(name, x) {
    if (++count > 100) return;
    x = String(x || '').replace(/\s+/g, ' ').trim().replace(/[\w.+-]+@[\w-]+(\.[\w-]+)+/g, '[…]').replace(/\+?\d[\d\s-]{8,}\d/g, '[…]').slice(0, 120);
    acts.push({ n: name, x: x, p: path, o: Math.round((Date.now() - t0) / 1000) });
    if (!timer) timer = setTimeout(flush, 2500);
  }
  document.addEventListener('click', function (e) {
    try {
      var el = e.target.closest('a, button, summary'); if (!el) return;
      var h = el.getAttribute('href') || '', what = (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 60), to = '';
      if (/^tel:/.test(h)) what = 'Phone number'; else if (/^mailto:/.test(h)) what = 'E-mail address';
      else if (h) { var u = new URL(el.href, location.href); to = u.host === location.host ? u.pathname + u.hash : u.host; }
      if (what || to) act('click', what + (to ? ' → ' + to : ''));
    } catch (x) {}
  }, true);
  document.addEventListener('submit', function (e) { try { act('submit', e.target.getAttribute('aria-label') || e.target.id || 'form'); } catch (x) {} }, true);
  addEventListener('scroll', function () {
    var h = document.documentElement; scrolled = Math.max(scrolled, Math.min(100, Math.round(100 * scrollY / Math.max(1, h.scrollHeight - innerHeight))));
  }, { passive: true });
  // the time in view only: a tab left open in the background does not count as reading
  function leave() { if (seen) { act('leave', Math.round((Date.now() - seen) / 1000) + ' s in view, scrolled ' + scrolled + '%'); seen = 0; } flush(); }
  addEventListener('pagehide', leave);
  addEventListener('pageshow', function () { if (!seen) seen = Date.now(); });
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') leave(); else if (!seen) seen = Date.now(); });
})();
