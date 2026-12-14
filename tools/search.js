// Site search: reads /search-index.json (written by tools/build.py) once and ranks pages in the browser.
(function () {
  var q = document.getElementById('sq'), out = document.getElementById('sresults'), count = document.getElementById('scount'), data = null;
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function snippet(x, w) {
    var i = x.toLowerCase().indexOf(w), s = Math.max(0, i - 70), t = x.slice(s, s + 200);
    return (s ? '…' : '') + esc(t) + (s + 200 < x.length ? '…' : '');
  }
  function run() {
    var words = q.value.toLowerCase().split(/\s+/).filter(function (w) { return w.length > 1; });
    history.replaceState(null, '', location.pathname + (q.value ? '?q=' + encodeURIComponent(q.value) : ''));
    if (!words.length) { out.innerHTML = ''; count.textContent = ''; return; }
    if (!data) { count.textContent = 'Loading…'; return; }
    var hits = data.map(function (d) {
      var t = d.t.toLowerCase(), x = d.x.toLowerCase(), s = 0;
      for (var i = 0; i < words.length; i++) {
        var w = words[i], inT = t.indexOf(w) >= 0, inX = x.indexOf(w) >= 0;
        if (!inT && !inX) return null;
        s += (inT ? 10 : 0) + (inX ? 1 + Math.min(4, x.split(w).length - 1) : 0);
      }
      return { d: d, s: s };
    }).filter(Boolean).sort(function (a, b) { return b.s - a.s; }).slice(0, 30);
    count.textContent = hits.length ? hits.length + (hits.length === 1 ? ' result' : ' results') : 'Nothing found. Try fewer or other words.';
    out.innerHTML = hits.map(function (h) {
      return '<li><span class="rk">' + esc(h.d.k) + '</span><a href="' + esc(h.d.u) + '">' + esc(h.d.t) + '</a><p>' + snippet(h.d.x, words[0]) + '</p></li>';
    }).join('');
  }
  q.value = new URLSearchParams(location.search).get('q') || ''; q.addEventListener('input', run); q.focus();
  fetch('/search-index.json').then(function (r) { return r.json(); }).then(function (j) { data = j; run(); }, function () { count.textContent = 'Search could not load. Try again.'; });
})();
