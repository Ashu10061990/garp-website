
// Insights listing: search, type, practice area and year filters, kept in the address so a filtered list can be shared.
(function () {
  var q = document.getElementById('iq'), ty = document.getElementById('itype'), sv = document.getElementById('isvc'), yr = document.getElementById('iyear');
  var cards = [].slice.call(document.querySelectorAll('#ilist .icard')), count = document.getElementById('icount'), empty = document.getElementById('iempty');
  var p = new URLSearchParams(location.search);
  q.value = p.get('q') || ''; ty.value = p.get('type') || ''; sv.value = p.get('service') || ''; yr.value = p.get('year') || '';
  function run() {
    var words = q.value.toLowerCase().split(/\s+/).filter(Boolean), n = 0;
    cards.forEach(function (c) {
      var ok = words.every(function (w) { return c.dataset.text.indexOf(w) >= 0; }) &&
        (!ty.value || c.dataset.type === ty.value) && (!yr.value || c.dataset.year === yr.value) &&
        (!sv.value || (' ' + c.dataset.svcs + ' ').indexOf(' ' + sv.value + ' ') >= 0);
      c.hidden = !ok; if (ok) n++;
    });
    count.textContent = n + (n === 1 ? ' insight' : ' insights'); empty.hidden = n > 0;
    var s = new URLSearchParams();
    if (q.value) s.set('q', q.value); if (ty.value) s.set('type', ty.value); if (sv.value) s.set('service', sv.value); if (yr.value) s.set('year', yr.value);
    history.replaceState(null, '', location.pathname + (s.toString() ? '?' + s : ''));
  }
  [q, ty, sv, yr].forEach(function (el) { el.addEventListener(el === q ? 'input' : 'change', run); });
  run();
})();
