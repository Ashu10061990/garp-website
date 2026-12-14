// Compliance calendar: CAL (written in by tools/build.py from content/compliance-calendar.md) is one row per due
// date: m = "Every month" or month names ("Jun, Sep, Dec, Mar"), d = day, w = what, l = law, a = applies to.
// Shows twelve months from this one; each month can be saved as an .ics file for Outlook or Google Calendar.
(function () {
  var NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var ms = document.getElementById('cmonth'), law = document.getElementById('claw'), box = document.getElementById('cal');
  var now = new Date(), start = new Date(now.getFullYear(), now.getMonth(), 1);
  for (var i = 0; i < 12; i++) {
    var d = new Date(start.getFullYear(), start.getMonth() + i, 1), o = document.createElement('option');
    o.value = d.getFullYear() + '-' + d.getMonth(); o.textContent = NAMES[d.getMonth()] + ' ' + d.getFullYear(); ms.appendChild(o);
  }
  var p = new URLSearchParams(location.search); if (p.get('law')) law.value = p.get('law');
  function due(y, mo) {
    var last = new Date(y, mo + 1, 0).getDate(), short = NAMES[mo].slice(0, 3);
    return CAL.filter(function (r) {
      return (r.m === 'Every month' || r.m.split(/\s*,\s*/).indexOf(short) >= 0) && (!law.value || r.l === law.value);
    }).map(function (r) { return { day: Math.min(r.d, last), r: r }; }).sort(function (a, b) { return a.day - b.day; });
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ics(y, mo, list) {
    var L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//garp.co.in//compliance calendar//EN', 'CALSCALE:GREGORIAN'];
    list.forEach(function (x, i) {
      var dt = y + pad(mo + 1) + pad(x.day), nx = new Date(y, mo, x.day + 1);
      L.push('BEGIN:VEVENT', 'UID:' + dt + '-' + i + '@garp.co.in', 'DTSTAMP:' + dt + 'T000000Z', 'DTSTART;VALUE=DATE:' + dt,
        'DTEND;VALUE=DATE:' + nx.getFullYear() + pad(nx.getMonth() + 1) + pad(nx.getDate()),
        'SUMMARY:' + (x.r.l + ': ' + x.r.w).replace(/[,;]/g, '\\$&'), 'DESCRIPTION:' + ('Applies to: ' + x.r.a + '. Check for extensions before relying on this date. www.garp.co.in/compliance-calendar/').replace(/[,;]/g, '\\$&'),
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
      var past = new Date(y, mo, x.day) < today;
      return '<li' + (past ? ' class="past"' : '') + '><span class="cday"><b>' + x.day + '</b>' + NAMES[mo].slice(0, 3) + '</span><span class="cw"><strong>' + esc(x.r.w) +
        '</strong><em><span class="claw">' + esc(x.r.l) + '</span> · ' + esc(x.r.a) + '</em></span></li>';
    }).join('') + '</ol>';
    box.innerHTML = h;
  }
  ms.onchange = law.onchange = draw; draw();
})();
