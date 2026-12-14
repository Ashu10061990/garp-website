// Every page. The notice on the first visit (ICAI: the visitor confirms they came of their own accord), the phone
// menu, the services menu by keyboard, and "Copy link" on insights. Without JavaScript the pages read as they are.
(function () {
  var g = document.getElementById('gate'), k = 'garp-notice-2026';
  var seen = false; try { seen = localStorage.getItem(k) === 'yes'; } catch (x) {}
  if (g && !seen) {
    g.hidden = false; document.body.classList.add('gated'); document.getElementById('gate-ok').focus();
    document.getElementById('gate-ok').onclick = function () {
      try { localStorage.setItem(k, 'yes'); } catch (x) {}
      g.hidden = true; document.body.classList.remove('gated');
    };
    document.getElementById('gate-no').onclick = function () {
      if (history.length > 1) history.back(); else location.href = 'https://www.icai.org';
    };
  }
  var t = document.getElementById('navt');
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && t) t.checked = false; });
  document.querySelectorAll('.copylink').forEach(function (b) {
    b.addEventListener('click', function () {
      var done = function () { b.textContent = 'Link copied'; setTimeout(function () { b.textContent = 'Copy link'; }, 2000); };
      if (navigator.clipboard) navigator.clipboard.writeText(b.dataset.url).then(done, function () { prompt('Copy this link', b.dataset.url); });
      else prompt('Copy this link', b.dataset.url);
    });
  });
})();
