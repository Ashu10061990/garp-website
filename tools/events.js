// Professional events: a photograph opens large over the page, with previous / next (buttons, arrow keys) within its
// event. Without JavaScript a photograph is a link to its file.
(function () {
  var box = document.getElementById('evbox');
  if (!box || !box.showModal) return;
  var img = box.querySelector('img'), cap = box.querySelector('figcaption'), set = [], at = 0;
  var show = function (i) {
    at = (i + set.length) % set.length;
    img.src = set[at].href; img.alt = set[at].querySelector('img').alt;
    cap.textContent = img.alt + (set.length > 1 ? ' (' + (at + 1) + ' of ' + set.length + ')' : '');
  };
  document.querySelectorAll('.evg').forEach(function (g) {
    var links = [].slice.call(g.querySelectorAll('a'));
    links.forEach(function (a, i) {
      a.addEventListener('click', function (ev) {
        if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
        ev.preventDefault(); set = links; show(i);
        box.querySelector('.evp').hidden = box.querySelector('.evn').hidden = links.length < 2;
        box.showModal();
      });
    });
  });
  box.querySelector('.evx').onclick = function () { box.close(); };
  box.querySelector('.evp').onclick = function () { show(at - 1); };
  box.querySelector('.evn').onclick = function () { show(at + 1); };
  box.addEventListener('click', function (ev) { if (ev.target.tagName === 'FIGURE') box.close(); });
  box.addEventListener('close', function () { img.removeAttribute('src'); if (set[at]) set[at].focus(); });
  box.addEventListener('keydown', function (ev) {
    if (ev.key === 'ArrowLeft') show(at - 1); else if (ev.key === 'ArrowRight') show(at + 1);
  });
})();
