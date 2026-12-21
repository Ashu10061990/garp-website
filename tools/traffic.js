// The firm's traffic page (/traffic/, 2026-12-17): how the website is used, for the firm only. The sign-in is a Keiri
// Tech account in its admin group (Amazon Cognito, called directly; the two ids below are public by design), and the
// figures come from GET https://keiritech.com/api/track/report?site=garp (the keiritech repo, api/src/routes/track.mjs),
// which refuses anyone else. The password goes to Amazon only. The session is kept in this tab (sessionStorage) and
// ends when the tab is closed or on Sign out. The page is in no menu, sitemap or search index, and is marked noindex.
(function () {
  var COGNITO = 'https://cognito-idp.ap-south-1.amazonaws.com/', CLIENT = '2fh794t0g11d1411s1fs8i196d';
  var REPORT = 'https://keiritech.com/api/track/report', VISITS = 'https://keiritech.com/api/track/visits', KEY = 'garp-traffic';
  var $ = function (id) { return document.getElementById(id); }, box = $('tf'), days = 30, metric = 'visits', data = null, log = null, find = '', open = {}, S = null, seq = 0;
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var fmt = function (n) { return Number(n || 0).toLocaleString('en-IN'); };
  var pct = function (n, t) { return t ? Math.round(100 * n / t) + '%' : '0%'; };
  var METRICS = { views: 'Page views', visits: 'Visits', newVisitors: 'First-time visitors' };

  // ---- sign-in
  function fail(msg, code) { var e = new Error(msg); e.code = code; return e; }
  var WRONG = { NotAuthorizedException: 'The e-mail or password is not correct.', UserNotFoundException: 'The e-mail or password is not correct.',
    CodeMismatchException: 'That code is not right. Wait for the next one and try again.', PasswordResetRequiredException: 'This account needs a new password. Set one at keiritech.com, then sign in here.',
    UserNotConfirmedException: 'This account is not confirmed yet. Confirm it at keiritech.com, then sign in here.',
    TooManyRequestsException: 'Too many attempts. Please wait a few minutes.', LimitExceededException: 'Too many attempts. Please wait a few minutes.' };
  function cognito(op, body) {
    return fetch(COGNITO, { method: 'POST', headers: { 'content-type': 'application/x-amz-json-1.1', 'x-amz-target': 'AWSCognitoIdentityProviderService.' + op }, body: JSON.stringify(body) })
      .catch(function () { throw fail('Could not reach the sign-in service. Check your connection and try again.', 'NETWORK'); })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) {
          if (r.ok) return j;
          var t = String(j.__type || '').split('#').pop(); throw fail(WRONG[t] || 'The sign-in did not go through. Please try again.', t);
        });
      });
  }
  function keep(a, refresh) {
    S = { id: a.IdToken, refresh: a.RefreshToken || refresh, exp: Date.now() + (a.ExpiresIn || 3600) * 1000 };
    try { sessionStorage.setItem(KEY, JSON.stringify(S)); } catch (x) {}
  }
  function drop() { S = null; data = null; log = null; try { sessionStorage.removeItem(KEY); } catch (x) {} }
  function token() {
    if (!S) return Promise.reject(fail('Please sign in again.', 'SIGNIN'));
    if (S.exp - Date.now() > 60000) return Promise.resolve(S.id);
    var r = S.refresh;
    return cognito('InitiateAuth', { ClientId: CLIENT, AuthFlow: 'REFRESH_TOKEN_AUTH', AuthParameters: { REFRESH_TOKEN: r } })
      .then(function (j) { keep(j.AuthenticationResult, r); return S.id; }, function (e) { throw e.code === 'NETWORK' ? e : fail('Your sign-in has ended. Please sign in again.', 'SIGNIN'); });
  }
  function signInForm(msg) {
    seq++;
    box.innerHTML = '<form class="tf-in" id="tf-form"><h2>Sign in</h2><p class="small">This page is for the firm only. Use the account that is the administrator at Keiri Tech, which keeps the counts for the firm.</p>' +
      '<div class="form-group"><label for="tf-mail">E-mail</label><input id="tf-mail" type="email" autocomplete="username" required></div>' +
      '<div class="form-group"><label for="tf-pass">Password</label><input id="tf-pass" type="password" autocomplete="current-password" required></div>' +
      '<p class="form-status err" role="alert" id="tf-msg">' + esc(msg || '') + '</p><button class="btn" type="submit">Sign in</button></form>';
    $('tf-form').addEventListener('submit', function (ev) {
      ev.preventDefault();
      var mail = $('tf-mail').value.trim().toLowerCase(), b = ev.target.querySelector('button');
      b.disabled = true; $('tf-msg').textContent = '';
      cognito('InitiateAuth', { ClientId: CLIENT, AuthFlow: 'USER_PASSWORD_AUTH', AuthParameters: { USERNAME: mail, PASSWORD: $('tf-pass').value } }).then(function (j) {
        if (j.ChallengeName === 'SOFTWARE_TOKEN_MFA') return codeForm(mail, j.Session);
        if (!j.AuthenticationResult) throw fail('This account needs attention. Sign in once at keiritech.com, then come back.');
        keep(j.AuthenticationResult); load();
      }).catch(function (e) { b.disabled = false; $('tf-msg').textContent = e.message; });
    });
  }
  function codeForm(mail, session) {
    box.innerHTML = '<form class="tf-in" id="tf-form"><h2>Authenticator code</h2><div class="form-group"><label for="tf-code">The 6-digit code in your authenticator app</label>' +
      '<input id="tf-code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" required></div><p class="form-status err" role="alert" id="tf-msg"></p><button class="btn" type="submit">Continue</button></form>';
    $('tf-code').focus();
    $('tf-form').addEventListener('submit', function (ev) {
      ev.preventDefault(); var b = ev.target.querySelector('button'); b.disabled = true;
      cognito('RespondToAuthChallenge', { ClientId: CLIENT, ChallengeName: 'SOFTWARE_TOKEN_MFA', Session: session, ChallengeResponses: { USERNAME: mail, SOFTWARE_TOKEN_MFA_CODE: $('tf-code').value.trim() } })
        .then(function (j) { if (!j.AuthenticationResult) throw fail(WRONG.CodeMismatchException); keep(j.AuthenticationResult); load(); })
        .catch(function (e) { if (e.code === 'NotAuthorizedException') return signInForm('The code took too long. Please sign in again.'); b.disabled = false; $('tf-msg').textContent = e.message; });
    });
  }

  // ---- the report
  function load() {
    var mine = ++seq;
    box.innerHTML = '<p class="small">Loading the last ' + days + ' days…</p>';
    var visits;
    token().then(function (t) {
      // the visits one by one (at most 30 days); the rest of the page does not wait on them or fail with them
      visits = fetch(VISITS + '?site=garp&limit=800&days=' + Math.min(30, days), { headers: { authorization: 'Bearer ' + t }, credentials: 'omit' })
        .then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
      return fetch(REPORT + '?site=garp&days=' + days, { headers: { authorization: 'Bearer ' + t }, credentials: 'omit' }).catch(function () { throw fail('Could not load the figures. Check your connection and try again.'); });
    }).then(function (r) {
      if (r.status === 401) throw fail('Your sign-in has ended. Please sign in again.', 'SIGNIN');
      if (r.status === 403) throw fail('This account may not see the figures. Sign in with the administrator account.', 'SIGNIN');
      if (!r.ok) throw fail('Could not load the figures. Please try again.');
      return r.json();
    }).then(function (j) {
      if (mine !== seq) return;
      data = j; log = undefined; draw();
      return visits.then(function (l) { if (mine === seq) { log = l; drawLog(); } });
    }).catch(function (e) {
      if (mine !== seq) return;
      if (e.code === 'SIGNIN') { drop(); return signInForm(e.message); }
      box.innerHTML = '<p class="form-status err" role="alert">' + esc(e.message) + '</p><p><button class="btn" type="button" id="tf-again">Try again</button></p>';
      $('tf-again').onclick = load;
    });
  }
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function day(d) { return +d.slice(8) + ' ' + MON[+d.slice(5, 7) - 1]; }
  function dayList() { var out = [], end = Date.parse(data.to + 'T00:00:00Z'); for (var i = data.days - 1; i >= 0; i--) out.push(new Date(end - i * 864e5).toISOString().slice(0, 10)); return out; }
  var SITES = [[/(^|\.)google\.|^com\.google\.android\.googlequick/, 'Google'], [/(^|\.)linkedin\.com$|^com\.linkedin\./, 'LinkedIn'], [/(^|\.)bing\.com$/, 'Bing'], [/(^|\.)(facebook|fb)\.com$/, 'Facebook'],
    [/whatsapp/, 'WhatsApp'], [/(^|\.)icai\.org$/, 'ICAI'], [/(^|\.)(chatgpt|openai)\.com$/, 'ChatGPT'], [/(^|\.)keiritech\.com$/, 'Keiri Tech']];
  function source(h) { for (var i = 0; i < SITES.length; i++) if (SITES[i][0].test(h)) return SITES[i][1] + ' (' + h + ')'; return h; }
  function bars(vals, names, every) {
    var max = Math.max.apply(null, vals.concat(1));
    return '<div class="tf-bars">' + vals.map(function (v, i) {
      return '<span title="' + esc(names[i] + ': ' + fmt(v)) + '"><i style="height:' + (v ? Math.max(2, 100 * v / max) : 0) + '%"></i>' + (i % every === 0 ? '<em>' + esc(names[i]) + '</em>' : '') + '</span>';
    }).join('') + '</div><p class="small">Highest: ' + fmt(Math.max.apply(null, vals)) + '</p>';
  }
  function table(head, rows, none) {
    return '<table class="tf-t"><thead><tr>' + head.map(function (h, i) { return '<th' + (i ? ' class="n"' : '') + '>' + h + '</th>'; }).join('') + '</tr></thead><tbody>' +
      (rows.map(function (r) { return '<tr>' + r.map(function (c, i) { return '<td' + (i ? ' class="n"' : '') + '>' + c + '</td>'; }).join('') + '</tr>'; }).join('') || '<tr><td colspan="' + head.length + '" class="small">' + none + '</td></tr>') + '</tbody></table>';
  }
  function seg(name, opts, on) {
    return '<span class="tf-seg" role="group">' + opts.map(function (o) { return '<button type="button" data-' + name + '="' + o[0] + '" aria-pressed="' + (String(o[0]) === String(on)) + '">' + o[1] + '</button>'; }).join('') + '</span>';
  }
  function when(iso) {
    var d = new Date(iso); if (isNaN(d)) return '';
    return d.toLocaleString('en-IN', { timeZone: 'Asia/Kolkata', day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit' });
  }
  function enquiryList(l) {
    return '<h2>Enquiries received</h2><p class="small">From the contact form, newest first. Each was also mailed to office@garp.co.in; the message is in that mail.</p>' +
      table(['Received (IST)', 'Name', 'Organisation', 'E-mail', 'Phone', 'Subject'], (l || []).map(function (e) {
        return [esc(when(e.at)), esc(e.name), esc(e.company || '-'), e.email ? '<a href="mailto:' + esc(e.email) + '">' + esc(e.email) + '</a>' : '-', e.phone ? '<a href="tel:' + esc(e.phone.replace(/[^\d+]/g, '')) + '">' + esc(e.phone) + '</a>' : '-', esc(e.topic || 'No subject chosen')];
      }), 'No enquiry in this period.').replace('class="tf-t"', 'class="tf-t tf-enq"');
  }
  // every visit (2026-12-21): the pages in order and what was done on each; a visitor is a random id, never a name
  var DEVICE = { phone: 'Phone', tablet: 'Tablet', desktop: 'Computer' };
  function stay(v) { return v.acts.reduce(function (s, a) { return s + (a.n === 'leave' ? parseInt(a.x, 10) || 0 : 0); }, 0); }
  function dur(s) { return !s ? '-' : s < 60 ? s + ' s' : s < 3600 ? Math.floor(s / 60) + ' min ' + s % 60 + ' s' : (s / 3600).toFixed(1) + ' h'; }
  function from(v) { return v.camp ? v.camp.split('|').filter(Boolean).join(' · ') : v.ref ? source(v.ref) : 'Direct or not known'; }
  function done(v) { return v.acts.filter(function (a) { return a.n !== 'leave'; }); }
  function named(v) { return 'Visitor ' + (v.visitor || v.vid).slice(-4); }
  function steps(v) {
    var by = {}, out = [], used = {};
    v.acts.forEach(function (a) { (by[a.p] = by[a.p] || []).push(a); });
    v.pages.forEach(function (g) { out.push([g.t, '<b>' + esc(g.p) + '</b>']); if (!used[g.p]) { used[g.p] = 1; add(g.p); } });
    Object.keys(by).forEach(function (p) { if (!used[p]) { out.push([by[p][0].t, '<b>' + esc(p) + '</b>']); add(p); } });
    function add(p) { (by[p] || []).forEach(function (a) { out.push(['', (a.n === 'leave' ? esc(a.x) : a.n === 'submit' ? 'Sent the form' : 'Clicked ' + esc(a.x))]); }); }
    return '<ol class="tf-steps">' + out.map(function (s) { return '<li' + (s[0] ? '' : ' class="did"') + '>' + (s[0] ? '<span>' + esc(new Date(s[0]).toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata' })) + '</span> ' : '') + s[1] + '</li>'; }).join('') + '</ol>';
  }
  function drawLog() {
    var el = $('tf-log'); if (!el) return;
    if (!log) { el.innerHTML = '<h2>Visits, one by one</h2><p class="small">' + (log === undefined ? 'Loading…' : 'The visits could not be loaded. Refresh the page to try again.') + '</p>'; return; }
    var V = log.visits, times = {}, stays = V.map(stay).filter(Boolean), sum = function (a) { return a.reduce(function (x, y) { return x + y; }, 0); };
    V.forEach(function (v) { if (v.visitor) times[v.visitor] = (times[v.visitor] || 0) + 1; });
    var tile = function (n, t) { return '<div><b>' + n + '</b><span>' + t + '</span></div>'; };
    el.innerHTML = '<h2>Visits, one by one</h2><p class="small">' + fmt(V.length) + (V.length >= log.limit ? ' newest visits' : ' visits') + ' in the last ' + log.days + ' days. Click a visit for its pages and what was done on each.</p>' +
      '<div class="tf-tiles">' + tile(fmt(V.length), 'visits logged') + tile(fmt(V.filter(function (v) { return done(v).length; }).length), 'did something on a page') +
      tile(V.length ? (sum(V.map(function (v) { return v.pages.length; })) / V.length).toFixed(1) : '0', 'pages a visit') + tile(dur(stays.length ? Math.round(sum(stays) / stays.length) : 0), 'a visit, on average') +
      tile(fmt(Object.keys(times).filter(function (k) { return times[k] > 1; }).length), 'browsers that came back') + '</div>' +
      '<div class="form-group"><label for="tf-find">Filter</label><input id="tf-find" type="search" placeholder="A page, a source, a place, a button…"></div><div id="tf-rows"></div>' +
      '<p class="small">Logged since 21 December 2026 and kept for 180 days. A visitor is a random code kept in the browser, never a name. Many visits from abroad with no time and no action are programs that read websites, not people.</p>';
    $('tf-find').value = find;
    $('tf-find').oninput = function () { find = this.value; rows(); };
    rows();
    function rows() {
      var q = find.trim().toLowerCase(), hit = V.filter(function (v) {
        return !q || [named(v), DEVICE[v.device], v.city, v.state, from(v)].concat(v.pages.map(function (g) { return g.p; }), v.acts.map(function (a) { return a.x; })).join(' ').toLowerCase().indexOf(q) >= 0;
      }), some = hit.slice(0, 300);
      $('tf-rows').innerHTML = '<p class="small" role="status">' + fmt(hit.length) + ' found' + (hit.length > 300 ? ', the newest 300 shown' : '') + '</p><table class="tf-t tf-enq tf-v"><thead><tr>' +
        ['Began (IST)', 'Who', 'Came from', 'Device', 'Place', 'Pages', 'Stayed', 'Actions'].map(function (h) { return '<th>' + h + '</th>'; }).join('') + '</tr></thead><tbody>' + some.map(function (v, i) {
          var cell = function (h, x) { return '<td data-h="' + h + '">' + x + '</td>'; }, last = v.pages[v.pages.length - 1];
          return '<tr><td><button type="button" data-i="' + i + '" aria-expanded="' + !!open[v.vid] + '">' + esc(when(v.start)) + '</button></td>' +
            cell('Who', esc(named(v)) + (times[v.visitor] > 1 ? ' <em>' + times[v.visitor] + ' visits</em>' : '') + (v.newVisitor ? ' <em>first time</em>' : '')) + cell('Came from', esc(from(v))) + cell('Device', DEVICE[v.device] || '-') + cell('Place', esc(v.city || v.state || '-')) +
            cell('Pages', v.pages.length ? '<b>' + v.pages.length + '</b> ' + esc(v.pages[0].p) + (v.pages.length > 1 ? ' → ' + esc(last.p) : '') : '-') + cell('Stayed', dur(stay(v))) + cell('Actions', fmt(done(v).length)) + '</tr>' +
            (open[v.vid] ? '<tr class="tf-open"><td colspan="8">' + steps(v) + '</td></tr>' : '');
        }).join('') + (some.length ? '' : '<tr><td colspan="8" class="small">' + (V.length ? 'No visit matches the filter.' : 'No visit logged yet.') + '</td></tr>') + '</tbody></table>';
      [].forEach.call($('tf-rows').querySelectorAll('button'), function (b) {
        b.closest('tr').onclick = function () { var v = some[b.dataset.i], i = b.dataset.i; open[v.vid] = !open[v.vid]; rows(); $('tf-rows').querySelector('[data-i="' + i + '"]').focus({ preventScroll: true }); };
      });
    }
  }
  function draw() {
    var p = data.products[0] || { views: 0, visits: 0, newVisitors: 0, days: {}, pages: [], refs: [], devices: {}, hours: {}, camps: [], cities: [], states: [] }, q = data.enquiries, ds = dayList();
    var lost = p.pages.filter(function (x) { return x[0].indexOf('/404/') === 0; }), pages = p.pages.filter(function (x) { return lost.indexOf(x) < 0; });
    var known = p.refs.reduce(function (s, r) { return s + r[1]; }, 0), dev = { phone: 'Phone', tablet: 'Tablet', desktop: 'Computer' }, devs = Object.keys(dev).map(function (k) { return [k, p.devices[k] || 0]; });
    var refs = p.refs.map(function (r) { return [esc(source(r[0])), fmt(r[1]), pct(r[1], p.visits)]; });
    if (p.visits > known) refs.push(['Direct or not known', fmt(p.visits - known), pct(p.visits - known, p.visits)]);
    var hours = []; for (var h = 0; h < 24; h++) hours.push(h);
    var tile = function (n, t) { return '<div><b>' + n + '</b><span>' + t + '</span></div>'; };
    box.innerHTML = '<div class="tf-bar">' + seg('days', [[7, '7 days'], [30, '30 days'], [90, '90 days'], [180, '180 days']], days) + seg('metric', Object.keys(METRICS).map(function (k) { return [k, METRICS[k]]; }), metric) +
        '<button type="button" class="btn ghost" id="tf-csv">Download CSV</button><button type="button" class="btn ghost" id="tf-out">Sign out</button></div>' +
      '<div class="tf-tiles">' + tile(fmt(p.views), 'page views') + tile(fmt(p.visits), 'visits') + tile(fmt(p.newVisitors), 'first-time visitors') + tile(p.visits ? (p.views / p.visits).toFixed(1) : '0', 'pages a visit') + tile(fmt(q.total), 'enquiries from the form') + '</div>' +
      '<h2>' + METRICS[metric] + ', day by day</h2>' + bars(ds.map(function (d) { return (p.days[d] || {})[metric] || 0; }), ds.map(day), Math.ceil(ds.length / 7)) +
      '<h2>Where visitors are</h2><div class="tf-two tf-near"><div><h3>States</h3>' + table(['State', 'Visits', 'Share'], (p.states || []).map(function (x) { return [esc(x[0]), fmt(x[1]), pct(x[1], p.visits)]; }), 'Counted from 18 December 2026.') +
        '</div><div><h3>Cities</h3>' + table(['City', 'Visits', 'Share'], (p.cities || []).map(function (x) { return [esc(x[0]), fmt(x[1]), pct(x[1], p.visits)]; }), 'Counted from 18 December 2026.') + '</div></div>' +
      '<p class="small">From the internet connection, so a phone on mobile data can show the city of its network rather than where the person is. Some connections give the state but not the city.</p>' +
      '<div class="tf-two"><div><h3>Pages</h3>' + table(['Page', 'Views', 'Share'], pages.map(function (x) { return ['<a href="' + esc(x[0] === '/privacy' ? '/privacy.html' : x[0] === '/' ? '/' : x[0] + '/') + '">' + esc(x[0]) + '</a>', fmt(x[1]), pct(x[1], p.views)]; }), 'Nothing counted in this period.') +
        (lost.length ? '<h3>Addresses not found</h3>' + table(['Address', 'Views'], lost.map(function (x) { return [esc(x[0].slice(4)), fmt(x[1])]; })) : '') + '</div>' +
        '<div><h3>Where visits came from</h3>' + table(['Source', 'Visits', 'Share'], refs, 'No visit in this period.') +
        '<h3>Links with a label</h3>' + table(['Label', 'Visits'], p.camps.map(function (x) { return [esc(x[0].split('|').filter(Boolean).join(' · ')), fmt(x[1])]; }), 'None in this period.') +
        '<h3>Devices</h3>' + table(['Device', 'Views', 'Share'], devs.map(function (x) { return [dev[x[0]], fmt(x[1]), pct(x[1], p.views)]; })) +
        '<h3>Enquiries by subject</h3>' + table(['Subject', 'Enquiries'], q.topics.map(function (x) { return [esc(x[0]), fmt(x[1])]; }), 'No enquiry in this period.') + '</div></div>' +
      enquiryList(q.list) + '<div id="tf-log"></div>' +
      '<h3>Hour of the day (IST), page views</h3>' + bars(hours.map(function (k) { return p.hours[k] || 0; }), hours.map(function (k) { return k + ':00'; }), 3) +
      '<p class="small">' + day(data.from) + ' to ' + day(data.to) + ' ' + data.to.slice(0, 4) + '. A visit is the first page of a browser session; a first-time visitor is a browser not seen before. Counted since 17 December 2026. Some browsers block the count, so the true figures are a little higher. No visitor is named; only an enquiry carries a name.</p>';
    [].forEach.call(box.querySelectorAll('[data-days]'), function (b) { b.onclick = function () { days = +b.dataset.days; load(); }; });
    [].forEach.call(box.querySelectorAll('[data-metric]'), function (b) { b.onclick = function () { metric = b.dataset.metric; draw(); }; });
    drawLog();
    $('tf-out').onclick = function () { var r = S && S.refresh; drop(); signInForm(); if (r) cognito('RevokeToken', { ClientId: CLIENT, Token: r }).catch(function () {}); };
    $('tf-csv').onclick = function () {
      var rows = [['day', 'page_views', 'visits', 'first_time_visitors', 'enquiries']];
      ds.forEach(function (d) { var x = p.days[d] || {}; rows.push([d, x.views || 0, x.visits || 0, x.newVisitors || 0, q.days[d] || 0]); });
      [[['page', 'views'], p.pages], [['source', 'visits'], p.refs], [['label', 'visits'], p.camps], [['state', 'visits'], p.states || []], [['city', 'visits'], p.cities || []], [['device', 'views'], devs], [['hour_ist', 'views'], hours.map(function (k) { return [k, p.hours[k] || 0]; })], [['enquiry_subject', 'enquiries'], q.topics]]
        .forEach(function (l) { rows.push([], l[0]); rows = rows.concat(l[1]); });
      rows.push([], ['visit_began', 'visitor', 'first_time', 'came_from', 'device', 'place', 'pages', 'seconds_in_view', 'actions']);
      ((log && log.visits) || []).forEach(function (v) { rows.push([when(v.start), named(v), v.newVisitor, from(v), DEVICE[v.device] || '', v.city || v.state, v.pages.map(function (g) { return g.p; }).join(' > '), stay(v), done(v).length]); });
      // a cell that starts like a formula is kept as text: addresses and labels come from outside
      var cell = function (v) { v = String(v); if (/^[=+@\-\t\r]/.test(v)) v = "'" + v; return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
      var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([rows.map(function (r) { return r.map(cell).join(','); }).join('\n')], { type: 'text/csv' }));
      a.download = 'garp-website-traffic-' + data.from + '-to-' + data.to + '.csv'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    };
  }
  try { S = JSON.parse(sessionStorage.getItem(KEY) || 'null'); } catch (x) {}
  if (S) load(); else signInForm();
})();
