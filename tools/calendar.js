// Compliance calendar: CAL (written in by tools/build.py from content/compliance-calendar.md) is one row per due
// date: m = "Every month" or month names ("Jun, Sep, Dec, Mar"), d = day, w = what, l = law, a = applies to.
// Shows twelve months from this one; each month can be saved as an .ics file for Outlook or Google Calendar.
// CALX: due dates extended by a notice and confirmed by the firm ({w, due, to, n, u}): the date says "extended to",
// and the item also appears on its new date (the .ics file carries the new date only). CALW: notices found by the
// daily job that extend a date but are not confirmed for everyone ({w, due, to, some, src, on, t, u}): a flag.
(function () {
  var NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var ms = document.getElementById('cmonth'), law = document.getElementById('claw'), box = document.getElementById('cal');
  var now = new Date(), start = new Date(now.getFullYear(), now.getMonth(), 1);
  for (var i = 0; i < 12; i++) {
    var d = new Date(start.getFullYear(), start.getMonth() + i, 1), o = document.createElement('option');
    o.value = d.getFullYear() + '-' + d.getMonth(); o.textContent = NAMES[d.getMonth()] + ' ' + d.getFullYear(); ms.appendChild(o);
  }
  var p = new URLSearchParams(location.search); if (p.get('law')) law.value = p.get('law');
  function iso(y, mo, d) { return y + '-' + pad(mo + 1) + '-' + pad(d); }
  function nice(s) { var p = s.split('-'); return +p[2] + ' ' + NAMES[+p[1] - 1].slice(0, 3) + ' ' + p[0]; }
  function due(y, mo) {
    var last = new Date(y, mo + 1, 0).getDate(), short = NAMES[mo].slice(0, 3), byW = {};
    CAL.forEach(function (r) { byW[r.w] = r; });
    var list = CAL.filter(function (r) {
      return (r.m === 'Every month' || r.m.split(/\s*,\s*/).indexOf(short) >= 0) && (!law.value || r.l === law.value);
    }).map(function (r) {
      var day = Math.min(r.d, last), at = iso(y, mo, day);
      return { day: day, r: r, ext: CALX.filter(function (x) { return x.w === r.w && x.due === at; })[0],
        flags: CALW.filter(function (x) { return x.w === r.w && x.due === at; }) };
    });
    CALX.forEach(function (x) {
      var r = byW[x.w];
      if (r && x.to.slice(0, 7) === iso(y, mo, 1).slice(0, 7) && (!law.value || r.l === law.value)) list.push({ day: +x.to.slice(8), r: r, moved: x });
    });
    return list.sort(function (a, b) { return a.day - b.day; });
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ics(y, mo, list) {
    var L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//garp.co.in//compliance calendar//EN', 'CALSCALE:GREGORIAN'];
    list.filter(function (x) { return !x.ext; }).forEach(function (x, i) {
      var dt = y + pad(mo + 1) + pad(x.day), nx = new Date(y, mo, x.day + 1);
      L.push('BEGIN:VEVENT', 'UID:' + dt + '-' + i + '@garp.co.in', 'DTSTAMP:' + dt + 'T000000Z', 'DTSTART;VALUE=DATE:' + dt,
        'DTEND;VALUE=DATE:' + nx.getFullYear() + pad(nx.getMonth() + 1) + pad(nx.getDate()),
        'SUMMARY:' + (x.r.l + ': ' + x.r.w + (x.moved ? ' (extended)' : '')).replace(/[,;]/g, '\\$&'), 'DESCRIPTION:' + ('Applies to: ' + x.r.a + '. ' + (x.moved ? 'Extended from ' + nice(x.moved.due) + ': ' + x.moved.u + ' ' : (x.flags && x.flags.length ? 'An extension has been notified: ' + x.flags[0].u + ' ' : '')) + 'Check for extensions before relying on this date. www.garp.co.in/compliance-calendar/').replace(/[,;]/g, '\\$&'),
        'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:Due tomorrow', 'TRIGGER:-P1D', 'END:VALARM', 'END:VEVENT');
    });
    L.push('END:VCALENDAR');
    return 'data:text/calendar;charset=utf-8,' + encodeURIComponent(L.join('\r\n'));
  }
  function draw() {
    var parts = ms.value.split('-'), y = +parts[0], mo = +parts[1], list = due(y, mo), today = new Date(); today.setHours(0, 0, 0, 0);
    var h = '<div class="calhead"><h2>' + NAMES[mo] + ' ' + y + '</h2>' + (list.length ? '<a class="btn ghost" download="due-dates-' + y + '-' + pad(mo + 1) + '.ics" href="' + ics(y, mo, list) + '">Add to calendar (.ics)</a>' : '') + '</div>';
    if (!list.length) h += '<p>Nothing falls due under the chosen law this month.</p>';
    else h += '<ol class="callist">' + list.map(function (x) {
      var past = new Date(y, mo, x.day) < today, note = '';
      function link(u, t) { return '<a href="' + esc(u) + '" target="_blank" rel="noopener noreferrer">' + esc(t) + '</a>'; }
      if (x.ext) note = '<span class="cext">Extended to ' + nice(x.ext.to) + '</span> ' + link(x.ext.u, 'Read the notice');
      else if (x.moved) note = '<span class="cext">Extended</span> from ' + nice(x.moved.due) + '. ' + link(x.moved.u, 'Read the notice');
      else if (x.flags.length) note = x.flags.map(function (f) {
        return '<span class="cflag">Extension notified</span> ' + esc(f.src.split(':')[0]) + ', ' + nice(f.on) +
          (f.some ? ' (may not apply to everyone listed here)' : f.to ? ' (to ' + nice(f.to) + ', not yet confirmed)' : '') + '. ' + link(f.u, 'Read the notice');
      }).join('<br>');
      return '<li class="' + (past ? 'past' : '') + (x.ext ? ' moved' : '') + '"><span class="cday"><b>' + x.day + '</b>' + NAMES[mo].slice(0, 3) + '</span><span class="cw"><strong>' + esc(x.r.w) +
        '</strong><em><span class="claw">' + esc(x.r.l) + '</span> · ' + esc(x.r.a) + '</em>' + (note ? '<small class="cnote">' + note + '</small>' : '') + '</span></li>';
    }).join('') + '</ol>';
    box.innerHTML = h;
  }
  ms.onchange = law.onchange = draw; draw();
})();
