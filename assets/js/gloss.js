/* kaiversus — chú thích thuật ngữ: hover / focus / tap vào thuật ngữ để xem giải thích ngắn.
 *
 * Nguồn chú thích (theo thứ tự ưu tiên):
 *   1. Inline trong bài:      [[thuật ngữ::giải thích ngắn]]
 *      (dùng `::` chứ không dùng `|` vì kramdown coi dòng có `|` là bảng)
 *   2. Tra từ điển chung:     [[PE]]   hoặc  <abbr>PE</abbr>   hoặc  <abbr data-term="pe">file PE</abbr>
 *   3. Abbreviation kramdown: *[PE]: Portable Executable   (tự gắn cho mọi chữ "PE" trong bài)
 *      hoặc HTML:             <abbr title="giải thích">PE</abbr>
 *   4. Front matter `glossary: true` → tự chú thích LẦN XUẤT HIỆN ĐẦU TIÊN của mỗi
 *      thuật ngữ có trong _data/glossary.yml.
 */
(function () {
  'use strict';
  var prose = document.getElementById('prose');
  if (!prose) return;
  document.documentElement.classList.add('js');

  /* ── từ điển ── */
  var RAW = window.GLOSSARY || {};
  var dict = {};      // key thường → entry
  var autoKeys = [];  // các chuỗi (giữ nguyên hoa/thường) dùng cho chế độ auto
  Object.keys(RAW).forEach(function (k) {
    var v = RAW[k];
    if (v == null) return;
    if (typeof v !== 'object') v = { desc: String(v) };
    var e = { term: k, full: v.full || '', desc: v.desc || '', link: v.link || '' };
    var names = [k].concat(Array.isArray(v.aliases) ? v.aliases : []);
    names.forEach(function (n) {
      n = String(n).trim();
      if (!n) return;
      dict[n.toLowerCase()] = e;
      autoKeys.push(n);
    });
  });
  function lookup(t) { return t ? dict[String(t).trim().toLowerCase()] || null : null; }

  var SKIP = 'pre, code, kbd, a, abbr, script, style, h1, h2, h3, h4, h5, h6, .gloss, .katex, svg';
  function textNodes(root) {
    var out = [], w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        var p = n.parentElement;
        if (!n.nodeValue.trim() || !p || p.closest(SKIP)) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    while (w.nextNode()) out.push(w.currentNode);
    return out;
  }

  function makeTerm(label, data) {
    var el = document.createElement('span');
    el.className = 'gloss';
    el.textContent = label;
    setData(el, data);
    return el;
  }
  function setData(el, d) {
    el.classList.add('gloss');
    el.tabIndex = 0;
    el.setAttribute('data-gloss-term', d.term || el.textContent);
    if (d.full) el.setAttribute('data-gloss-full', d.full);
    el.setAttribute('data-gloss-desc', d.desc || '');
    if (d.link) el.setAttribute('data-gloss-link', d.link);
  }

  /* Thay các khớp regex trong một text node bằng phần tử do `build` trả về (null = giữ nguyên). */
  function replaceIn(node, re, build) {
    var s = node.nodeValue, m, last = 0, frag = null;
    re.lastIndex = 0;
    while ((m = re.exec(s))) {
      var r = build(m);
      if (!r) continue;
      frag = frag || document.createDocumentFragment();
      var start = m.index + (r.offset || 0);
      if (start > last) frag.appendChild(document.createTextNode(s.slice(last, start)));
      frag.appendChild(r.el);
      last = start + r.len;
    }
    if (!frag) return;
    if (last < s.length) frag.appendChild(document.createTextNode(s.slice(last)));
    node.parentNode.replaceChild(frag, node);
  }

  /* 1+2. cú pháp [[term]] / [[term::giải thích]] */
  var INLINE = /\[\[([^\[\]\n]+?)(?:::([^\[\]\n]+?))?\]\]/g;
  textNodes(prose).forEach(function (n) {
    if (n.nodeValue.indexOf('[[') < 0) return;
    replaceIn(n, INLINE, function (m) {
      var label = m[1].trim(), desc = m[2] && m[2].trim();
      var d = desc ? { term: label, desc: desc } : lookup(label);
      if (!d) { console.warn('[gloss] không tìm thấy thuật ngữ:', label); return { el: document.createTextNode(label), len: m[0].length }; }
      return { el: makeTerm(label, d), len: m[0].length };
    });
  });

  /* 3. <abbr> (kramdown abbreviation hoặc HTML) */
  Array.prototype.forEach.call(prose.querySelectorAll('abbr'), function (a) {
    if (a.closest('pre, code')) return;
    var title = a.getAttribute('title');
    var e = lookup(a.getAttribute('data-term')) || lookup(a.textContent);
    var d;
    if (title && title.trim()) {
      // nếu title chỉ là tên đầy đủ và từ điển có mô tả → gộp cho đầy đủ
      d = e && e.desc && e.full && e.full.toLowerCase() === title.trim().toLowerCase()
        ? e : { term: a.textContent, desc: title.trim() };
    } else if (e) {
      d = e;
    } else return;
    a.removeAttribute('title'); // tránh tooltip mặc định của trình duyệt chồng lên
    setData(a, d);
  });

  /* 4. auto: lần xuất hiện đầu tiên của mỗi thuật ngữ trong từ điển */
  if (window.GLOSSARY_AUTO && autoKeys.length) {
    var used = {};
    Array.prototype.forEach.call(prose.querySelectorAll('.gloss'), function (g) {
      var e = lookup(g.getAttribute('data-gloss-term'));
      if (e) used[e.term] = 1;
    });
    var esc = function (s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); };
    var sorted = autoKeys.slice().sort(function (a, b) { return b.length - a.length; });
    var AUTO;
    try {
      AUTO = new RegExp('(^|[^\\p{L}\\p{N}_])(' + sorted.map(esc).join('|') + ')(?![\\p{L}\\p{N}_])', 'gu');
    } catch (_) {
      AUTO = new RegExp('(^|[^A-Za-z0-9_\\u00C0-\\u1EF9])(' + sorted.map(esc).join('|') + ')(?![A-Za-z0-9_\\u00C0-\\u1EF9])', 'g');
    }
    textNodes(prose).forEach(function (n) {
      replaceIn(n, AUTO, function (m) {
        var e = lookup(m[2]);
        if (!e || used[e.term]) return null;
        used[e.term] = 1;
        return { el: makeTerm(m[2], e), len: m[2].length, offset: m[1].length };
      });
    });
  }

  var terms = prose.querySelectorAll('.gloss');
  if (!terms.length) return;

  /* ── tooltip ── */
  var tip = document.createElement('div');
  tip.className = 'gloss-tip';
  tip.id = 'gloss-tip';
  tip.setAttribute('role', 'tooltip');
  tip.hidden = true;
  document.body.appendChild(tip);

  var cur = null, showT, hideT;
  var canHover = window.matchMedia && matchMedia('(hover: hover)').matches;

  function escHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fmt(s) { return escHtml(s).replace(/`([^`]+)`/g, '<code>$1</code>'); }

  function render(el) {
    var term = el.getAttribute('data-gloss-term') || el.textContent;
    var full = el.getAttribute('data-gloss-full');
    var desc = el.getAttribute('data-gloss-desc') || '';
    var link = el.getAttribute('data-gloss-link');
    var h = '<div class="gt-head"><b class="gt-term">' + escHtml(term) + '</b>' +
      (full ? '<span class="gt-full">' + escHtml(full) + '</span>' : '') + '</div>';
    if (desc) h += '<p class="gt-desc">' + fmt(desc) + '</p>';
    if (link && /^(https?:\/\/|\/)/i.test(link)) {
      h += '<a class="gt-link" href="' + escHtml(link) + '" target="_blank" rel="noopener">đọc thêm ↗</a>';
    }
    tip.innerHTML = h;
  }

  function place(el) {
    var rects = el.getClientRects();
    var r = rects.length ? rects[0] : el.getBoundingClientRect();
    tip.style.left = '0px'; tip.style.top = '0px';
    var tw = tip.offsetWidth, th = tip.offsetHeight, gap = 10, pad = 8;
    var vw = document.documentElement.clientWidth;
    var below = r.top - th - gap < pad;           // không đủ chỗ phía trên → lật xuống dưới
    if (below && rects.length > 1) r = rects[rects.length - 1];
    var cx = r.left + r.width / 2;
    var left = Math.max(pad, Math.min(cx - tw / 2, vw - tw - pad));
    var top = below ? r.bottom + gap : r.top - th - gap;
    tip.style.left = (left + scrollX) + 'px';
    tip.style.top = (top + scrollY) + 'px';
    tip.style.setProperty('--gt-arrow', (cx - left) + 'px');
    tip.classList.toggle('is-below', below);
  }

  function show(el) {
    clearTimeout(hideT); clearTimeout(showT);
    if (cur && cur !== el) cur.classList.remove('is-open');
    cur = el;
    render(el);
    tip.hidden = false;
    place(el);
    el.classList.add('is-open');
    el.setAttribute('aria-describedby', 'gloss-tip');
    requestAnimationFrame(function () { tip.classList.add('is-on'); });
  }
  function hide() {
    clearTimeout(showT); clearTimeout(hideT);
    if (cur) { cur.classList.remove('is-open'); cur.removeAttribute('aria-describedby'); }
    cur = null;
    tip.classList.remove('is-on');
    tip.hidden = true;
  }
  function hideSoon() { clearTimeout(showT); clearTimeout(hideT); hideT = setTimeout(hide, 140); }

  Array.prototype.forEach.call(terms, function (el) {
    if (canHover) {
      el.addEventListener('mouseenter', function () { clearTimeout(hideT); clearTimeout(showT); showT = setTimeout(function () { show(el); }, 90); });
      el.addEventListener('mouseleave', hideSoon);
    }
    el.addEventListener('focus', function () { show(el); });
    el.addEventListener('blur', function () { if (!tip.matches(':hover')) hideSoon(); });
    el.addEventListener('click', function (ev) {
      if (canHover) return;
      ev.preventDefault(); ev.stopPropagation();
      if (cur === el) hide(); else show(el);
    });
  });
  tip.addEventListener('mouseenter', function () { clearTimeout(hideT); });
  tip.addEventListener('mouseleave', hideSoon);

  document.addEventListener('click', function (ev) { if (cur && !tip.contains(ev.target) && !cur.contains(ev.target)) hide(); });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && cur) hide(); }, true);
  addEventListener('resize', function () { if (cur) place(cur); });
  addEventListener('scroll', function () { if (cur) place(cur); }, { passive: true });
})();
