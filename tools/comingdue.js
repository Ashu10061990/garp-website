// Home page, "Coming due": the next due dates from today, from the compliance calendar's data (CAL, CALX, CALW,
// written in by tools/build.py as on /compliance-calendar/). A date extended by a confirmed notice (CALX) is listed on
// its new date only; a date with a notice not confirmed for everyone (CALW) carries "Extension notified".
(function () {
  var box = document.getElementById('cdue'); if (!box) return;
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], SHOW = 5;
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var today = new Date(); today.setHours(0, 0, 0, 0);
  var t = iso(today), list = [], byW = {};
  CAL.forEach(function (r) { byW[r.w] = r; });
  for (var i = 0; i < 3; i++) {
    var y = today.getFullYear(), mo = today.getMonth() + i; y += Math.floor(mo / 12); mo %= 12;
    var last = new Date(y, mo + 1, 0).getDate();
    CAL.forEach(function (r) {
      if (r.m !== 'Every month' && r.m.split(/\s*,\s*/).indexOf(MON[mo]) < 0) return;
      var at = y + '-' + pad(mo + 1) + '-' + pad(Math.min(r.d, last));
      if (at < t || CALX.some(function (x) { return x.w === r.w && x.due === at; })) return;
      list.push({ at: at, r: r, flag: CALW.filter(function (x) { return x.w === r.w && x.due === at; })[0] });
    });
  }
  CALX.forEach(function (x) { if (x.to >= t && byW[x.w]) list.push({ at: x.to, r: byW[x.w], ext: x }); });
  list.sort(function (a, b) { return a.at < b.at ? -1 : a.at > b.at ? 1 : 0; });
  box.innerHTML = '<ol class="cdue">' + list.slice(0, SHOW).map(function (x) {
    var p = x.at.split('-'), tag = x.ext ? '<span class="cext">Extended</span>' : x.flag ? '<span class="cflag">Extension notified</span>' : '';
    var u = x.ext ? x.ext.u : x.flag ? x.flag.u : '';
    return '<li><span class="cdd"><b>' + (+p[2]) + '</b>' + MON[+p[1] - 1] + '</span><span><strong>' + esc(x.r.w) + '</strong><em>' + esc(x.r.l) +
      (tag ? ' · ' + tag + ' <a href="' + esc(u) + '" target="_blank" rel="noopener noreferrer">notice</a>' : '') + '</em></span></li>';
  }).join('') + '</ol>';
})();
