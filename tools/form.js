  // Contact form (2026-12-14): sent to Keiri Tech's enquiry service, which mails office@garp.co.in with the
  // visitor as Reply-To. If that fails, the visitor's mail program opens with the message filled in.
  (function () {
    var form = document.getElementById('enquiry');
    if (!form) return;
    var status = document.getElementById('f-status'), send = document.getElementById('f-send');
    var ENDPOINT = 'https://keiritech.com/api/enquiries', TO = 'office@garp.co.in';
    function val(id) { return document.getElementById(id).value.trim(); }
    function say(msg, err) { status.textContent = msg; status.className = 'form-status' + (err ? ' err' : ''); }
    function mailto(d) {
      var body = 'Name: ' + d.name + '\nOrganisation: ' + d.company + '\nEmail: ' + d.email + '\nPhone: ' + d.phone +
        '\nService: ' + d.topic + '\n\n' + d.message;
      return 'mailto:' + TO + '?subject=' + encodeURIComponent('Website enquiry: ' + d.name) + '&body=' + encodeURIComponent(body);
    }
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var d = { kind: 'garp', name: val('f-name'), company: val('f-org'), email: val('f-email'), phone: val('f-phone'),
        topic: document.getElementById('f-service').value, message: val('f-msg'), consent: document.getElementById('f-consent').checked,
        page: location.host + location.pathname, hp: document.getElementById('f-hp').value };
      if (!d.name) return say('Please enter your name.', true);
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(d.email)) return say('Please enter a valid email address so we can reply.', true);
      if (!d.message) return say('Please tell us briefly how we can help.', true);
      if (!d.consent) return say('Please tick the box so we may contact you.', true);
      ['company', 'phone', 'topic', 'hp'].forEach(function (k) { if (!d[k]) delete d[k]; });
      send.disabled = true; say('Sending…');
      var done = false, timer = setTimeout(function () { if (!done) fail(); }, 15000);
      function fail(msg) {
        if (done) return; done = true; clearTimeout(timer); send.disabled = false;
        status.className = 'form-status err';
        status.innerHTML = '';
        status.appendChild(document.createTextNode((msg || 'We could not send your enquiry just now.') + ' '));
        var a = document.createElement('a'); a.href = mailto(d); a.textContent = 'Send it by email instead';
        status.appendChild(a); status.appendChild(document.createTextNode(' or call +91-8954841762.'));
      }
      fetch(ENDPOINT, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(d) })
        .then(function (r) {
          if (r.ok) { if (done) return; done = true; clearTimeout(timer); form.reset(); send.disabled = false;
            return say('Thank you. Your enquiry has reached our office; we will reply within one business day.'); }
          return r.json().then(function (j) { fail(j && j.error && j.error.message); }, function () { fail(); });
        }, function () { fail(); });
    });
  })();