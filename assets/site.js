(function () {
  var root = document.body.dataset.root, $ = function (s, e) { return (e || document).querySelector(s); }, $$ = function (s, e) { return [].slice.call((e || document).querySelectorAll(s)); };

  var menu = $('.menu'), nav = $('#nav');
  menu.addEventListener('click', function () { menu.setAttribute('aria-expanded', nav.classList.toggle('open')); });

  // Table filters
  $$('.filter').forEach(function (f) {
    var box = document.getElementById(f.dataset.for), input = $('input', f), count = $('.count', f), area = '';
    function apply() {
      var words = input.value.toLowerCase().split(/[\s+]+/).filter(Boolean), shown = 0, rows = $$('tbody tr', box);
      rows.forEach(function (r) {
        var text = r.textContent.toLowerCase();
        r.hidden = !(words.every(function (w) { return text.indexOf(w) >= 0; }) && (!area || r.dataset.area === area));
        if (!r.hidden) shown++;
      });
      $$('.table', box).forEach(function (t) {
        var empty = !$('tbody tr:not([hidden])', t), h = t.previousElementSibling;
        t.hidden = empty; if (h && h.tagName === 'H3') h.hidden = empty;
      });
      count.textContent = shown === rows.length ? rows.length + ' rows' : shown + ' of ' + rows.length + ' rows';
    }
    input.addEventListener('input', apply);
    $$('.chips button', f).forEach(function (b) {
      b.addEventListener('click', function () {
        area = b.dataset.area;
        $$('.chips button', f).forEach(function (o) { o.setAttribute('aria-pressed', o === b); });
        apply();
      });
    });
    apply();
  });

  // Search
  var search = $('#search'), results = $('#results'), on = -1;
  function esc(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;'); }
  function find() {
    var words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
    on = -1; results.hidden = !words.length;
    if (!words.length) return;
    var hits = (window.SPECS || []).map(function (e) {
      var head = (e[1] + ' ' + e[2]).toLowerCase(), text = e[3].toLowerCase(), score = 0;
      for (var i = 0; i < words.length; i++) {
        var h = head.indexOf(words[i]) >= 0, t = text.indexOf(words[i]);
        if (!h && t < 0) return null;
        score += (h ? 10 : 0) + (t >= 0 ? 1 : 0) + (new RegExp('(^|\\W)' + words[i].replace(/[^\w]/g, '\\$&') + '(\\W|$)').test(head + ' ' + text) ? 4 : 0);
      }
      return { e: e, score: score };
    }).filter(Boolean).sort(function (a, b) { return b.score - a.score; }).slice(0, 20);
    results.innerHTML = hits.map(function (h) {
      var e = h.e, at = Math.max(0, e[3].toLowerCase().indexOf(words[0]) - 40), bit = esc(e[3].substr(at, 130));
      words.forEach(function (w) { bit = bit.replace(new RegExp('(' + esc(w).replace(/[^\w]/g, '\\$&') + ')(?![^<]*>)', 'ig'), '<mark>$1</mark>'); });
      return '<a href="' + root + e[0] + '"><strong>' + esc(e[2] || e[1]) + '</strong>' + (e[2] ? ' <span class="dim">' + esc(e[1]) + '</span>' : '') + '<small>' + (at ? '…' : '') + bit + '</small></a>';
    }).join('') || '<p>Nothing found.</p>';
  }
  search.addEventListener('input', find);
  search.addEventListener('focus', find);
  search.addEventListener('keydown', function (ev) {
    var links = $$('a', results);
    if (ev.key === 'Escape') { results.hidden = true; search.blur(); }
    if ((ev.key === 'ArrowDown' || ev.key === 'ArrowUp') && links.length) {
      ev.preventDefault(); on = (on + (ev.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
      links.forEach(function (l, i) { l.classList.toggle('on', i === on); }); links[on].scrollIntoView({ block: 'nearest' });
    }
    if (ev.key === 'Enter' && links.length) links[Math.max(on, 0)].click();
  });
  results.addEventListener('click', function () { results.hidden = true; });
  document.addEventListener('click', function (ev) { if (!ev.target.closest('.search')) results.hidden = true; });
  document.addEventListener('keydown', function (ev) { if (ev.key === '/' && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { ev.preventDefault(); search.focus(); } });

  // Where you are in the page
  var toc = {}; $$('.toc a').forEach(function (a) { toc[a.getAttribute('href').slice(1)] = a; });
  if (window.IntersectionObserver) {
    var seen = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting && toc[e.target.id]) { $$('.toc a.on').forEach(function (a) { a.classList.remove('on'); }); toc[e.target.id].classList.add('on'); } }); }, { rootMargin: '-60px 0px -70% 0px' });
    $$('main h2[id], main h3[id]').forEach(function (h) { seen.observe(h); });
  }
})();
