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

  // the header over the home photograph turns solid once the page scrolls
  var top = document.querySelector('.top.over');
  if (top) { var hd = function () { top.classList.toggle('solid', window.scrollY > 40); }; hd(); window.addEventListener('scroll', hd, { passive: true }); }
  // sections rise into view; figures under the home photograph count up (years such as 2013 are left as they are)
  var still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (still || !('IntersectionObserver' in window)) return;
  var count = function (b) {
    var m = /^(\d+)(\D*)$/.exec(b.dataset.count || ''); if (!m || +m[1] >= 1000) return;
    var n = +m[1], t0 = null;
    var step = function (t) { t0 = t0 || t; var k = Math.min(1, (t - t0) / 1400); b.textContent = Math.round(n * (1 - Math.pow(1 - k, 3))) + m[2]; if (k < 1) requestAnimationFrame(step); };
    b.textContent = '0' + m[2]; requestAnimationFrame(step);
  };
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (en) {
      if (!en.isIntersecting) return;
      en.target.classList.add('in'); io.unobserve(en.target);
      if (en.target.matches('.fact')) count(en.target.querySelector('b'));
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: .08 });
  document.querySelectorAll('.sec h2, .sechead, .scard, .seccard, .icard, .person, .office, .fact, .sub, .block, .stepline li, .framed, .srow, .panel, .gcard, .pa, .peer, .lgroup, .ucol').forEach(function (el) {
    var sib = el.parentNode ? [].indexOf.call(el.parentNode.children, el) : 0;
    el.classList.add('rv'); el.style.transitionDelay = Math.min(sib, 6) * 70 + 'ms'; io.observe(el);
  });
})();
