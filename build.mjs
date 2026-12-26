// Builds the site: src/pages/**/*.md + src/data/*.json -> *.html in this folder. No packages needed: `node build.mjs`.
import { readFileSync, writeFileSync, readdirSync, mkdirSync, copyFileSync } from 'node:fs';
import { dirname, join, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const site = {
  name: 'Media Center Open Specs',
  // Where the site is served from. "/" for <name>.github.io, "/<repo>/" for a project site. Only 404.html needs it.
  base: '/',
  // Address of the repository, for the "Edit" and "Report a mistake" links. Empty hides them.
  repo: '',
};
const sections = ['Start', 'Reference', 'Extender protocols', 'Media streaming', 'Open specs', 'About'];

const badges = {
  ms: ['Microsoft', 'Documented by Microsoft'],
  obs: ['Observed', 'Seen on the wire or in a running system by SoftSled2'],
  meta: ['Metadata', 'Read from the type information in Media Center’s own assemblies'],
  inf: ['Inferred', 'Our best explanation, not confirmed'],
  open: ['Open spec', 'Designed by this community'],
  live: ['Implemented', 'Implemented and in use'],
  design: ['Design', 'Specified, not implemented yet'],
};
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const slug = s => s.toLowerCase().replace(/<[^>]+>|&\w+;/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const json = name => JSON.parse(readFileSync(join(root, 'src/data', name + '.json'), 'utf8'));
const badge = k => `<span class="badge b-${k}" title="${badges[k][1]}">${badges[k][0]}</span>`;

function inline(text) {
  const kept = [];
  const keep = h => `\u0001${kept.push(h) - 1}\u0002`;
  text = text.replace(/`([^`]+)`/g, (_, c) => keep(`<code>${esc(c)}</code>`))
    .replace(/\[\[(.+?)\]\]/g, (_, k) => keep(keys(k)))
    .replace(/<(\/?(?:br|sup|sub|kbd|span|a|b|i|wbr)\b[^>]*)>/g, (_, t) => keep(`<${t}>`));
  text = esc(text).replace(/&amp;(\w+;)/g, '&$1')
    .replace(/\{(\w+)\}/g, (m, k) => badges[k] ? badge(k) : m)
    .replace(/\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)/g, (_, t, u) => `<a href="${u}">${t}</a>`)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[\s(])\*([^*\s][^*]*)\*/g, '$1<em>$2</em>');
  while (/\u0001/.test(text)) text = text.replace(/\u0001(\d+)\u0002/g, (_, i) => kept[i]);
  return text;
}
// "Ctrl+Shift+P / Space" -> key caps
const keys = k => k.split(' / ').map(c => c.split(/\+(?=.)/).map(p => `<kbd>${esc(p)}</kbd>`).join('<span class="plus">+</span>')).join(' <span class="or">or</span> ');

const table = (head, rows, cls = '') => `<div class="table"><table${cls && ` class="${cls}"`}><thead><tr>${head.map(h => `<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>\n${rows.map(r => `<tr${r.attr || ''}>${(r.cells || r).map(c => `<td>${c}</td>`).join('')}</tr>`).join('\n')}\n</tbody></table></div>`;
const filter = (id, label, chips = []) => `<div class="filter" data-for="${id}"><input type="search" aria-label="${label}" placeholder="${label}"><span class="count" aria-live="polite"></span>${chips.length ? `<div class="chips" role="group" aria-label="Show only">${['All', ...chips].map((c, i) => `<button type="button" aria-pressed="${!i}" data-area="${i ? esc(c) : ''}">${esc(c)}</button>`).join('')}</div>` : ''}</div>`;
const hex = (n, w = 2) => '0x' + n.toString(16).toUpperCase().padStart(w, '0');

const generated = {
  shortcuts() {
    const { shortcuts, sources } = json('keybinds');
    const areas = [...new Set(shortcuts.map(s => s.area))];
    return filter('shortcuts', 'Filter by action or key', areas) + '<div id="shortcuts">' + table(['Action', 'Keys', 'Area', 'Sources', 'Notes'],
      shortcuts.map(s => ({ attr: ` data-area="${esc(s.area)}"`, cells: [inline(s.action), keys(s.keys), esc(s.area), s.src.map(x => `<span class="src" title="${esc(sources[x])}">${x}</span>`).join(' ').replace(/^(.*)$/, '<span class="nowrap">$1</span>'), inline(s.note || '')] }))) + '</div>';
  },
  bindings: () => filter('bindings', 'Filter bindings') + '<div id="bindings">' + table(['Id', 'Keys sent', 'Button', 'Basis'], json('keybinds').bindings.map(b => [b.id, b.keys ? keys(b.keys) : '<em>none</em>', inline(b.button || '<span class="dim">Unknown</span>'), b.basis ? badge(b.basis) : '']) ) + '</div>',
  hid: () => table(['Button', 'Usage page', 'Usage', 'Report'], json('keybinds').hid.map(h => [esc(h.button), h.page, `<code>${h.usage}</code>`, `<code>${h.report}</code>`])),
  commands: () => filter('commands', 'Filter commands') + '<div id="commands">' + table(['Value', 'Command', 'MCML <code>ShortcutHandler</code>'], json('commands').map(c => [c.value, `<code>${c.name}</code>`, c.mcml ? 'Yes' : ''])) + '</div>',
  capabilities: () => filter('caps', 'Filter capabilities') + '<div id="caps">' + table(['Name', 'Meaning when true', 'SoftSled2 answers', 'Notes'], json('capabilities').map(c => [`<code>${c.name}</code>`, inline(c.meaning), c.softsled, inline(c.note || '')])) + '</div>',
  rrsp2() {
    const all = json('rrsp2'), classes = [...new Set(all.map(m => m.class))];
    return filter('rrsp2', 'Filter by class, message or field') + '<div id="rrsp2">' + classes.map(c => `<h3 id="${slug(c)}">${c}</h3>` + table(['Id', 'Message', 'Fields after the 12-byte header', 'Section'],
      all.filter(m => m.class === c).map(m => [`<span class="nowrap">${m.id} <span class="dim">${hex(m.id)}</span></span>`, `<code>${m.name}</code>`,
        (m.fields.map(f => `<span class="field"><code>${f.name}</code> <span class="type">${f.type}</span></span>`).join(' ') || '<span class="dim">none</span>') + (m.note ? `<p class="note">${inline(m.note)}</p>` : ''), m.section]), 'messages')).join('\n') + '</div>';
  },
};

function markdown(src) {
  const lines = src.split('\n'), out = [], toc = [], text = [];
  const ids = new Set();
  let here = { id: '', title: '', text: '' };
  text.push(here);
  let i = 0;
  const para = [];
  const flush = () => { if (para.length) { const p = para.join(' '); out.push(`<p>${inline(p)}</p>`); here.text += ' ' + p; para.length = 0; } };
  while (i < lines.length) {
    const l = lines[i];
    let m;
    if (!l.trim()) { flush(); i++; continue; }
    if ((m = l.match(/^```(.*)$/))) {
      flush(); const code = []; i++;
      while (i < lines.length && !lines[i].startsWith('```')) code.push(lines[i++]);
      i++; out.push(`<div class="code">${m[1] ? `<span class="lang">${esc(m[1])}</span>` : ''}<pre tabindex="0"><code>${esc(code.join('\n'))}</code></pre></div>`); here.text += ' ' + code.join(' '); continue;
    }
    if ((m = l.match(/^(#{2,4}) (.*)$/))) {
      flush(); const h = inline(m[2]), n = m[1].length; let id = slug(m[2].replace(/\{\w+\}|`/g, '')), k = 2;
      while (ids.has(id)) id = id.replace(/-\d+$/, '') + '-' + k++;
      ids.add(id); const plain = m[2].replace(/\{\w+\}/g, '').replace(/[`*]/g, '').trim();
      out.push(`<h${n} id="${id}">${h} <a class="anchor" href="#${id}" aria-label="Link to ${esc(plain)}">#</a></h${n}>`);
      if (n < 4) toc.push([n, id, plain]);
      text.push(here = { id, title: plain, text: '' }); i++; continue;
    }
    if ((m = l.match(/^\{\{(\w+)\}\}$/))) {
      flush(); const h = generated[m[1]](); out.push(h); here.text += ' ' + h.replace(/<[^>]+>/g, ' ').replace(/&\w+;/g, ' ');
      for (const g of h.matchAll(/<h3 id="([^"]+)">([^<]+)/g)) toc.push([3, g[1], g[2]]);
      i++; continue;
    }
    if (l.startsWith('|')) {
      flush(); const rows = [];
      while (i < lines.length && lines[i].startsWith('|')) rows.push(lines[i++].trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(c => c.trim().replace(/\\\|/g, '|')));
      const [head, , ...body] = rows;
      for (const r of body) if (r.length !== head.length) throw new Error(`Table row has ${r.length} cells, not ${head.length}: ${r.join(' | ')}`);
      out.push(table(head.map(inline), body.map(r => r.map(inline)))); here.text += ' ' + body.flat().join(' '); continue;
    }
    if (l.startsWith('> ')) {
      flush(); const q = []; let kind = 'note';
      while (i < lines.length && lines[i].startsWith('>')) q.push(lines[i++].replace(/^> ?/, ''));
      if ((m = q[0].match(/^\[!(\w+)\]\s*/))) { kind = m[1]; q[0] = q[0].slice(m[0].length); }
      out.push(`<aside class="callout c-${kind}">${q.join('\n').split('\n\n').map(p => `<p>${inline(p.replace(/\n/g, ' '))}</p>`).join('')}</aside>`); here.text += ' ' + q.join(' '); continue;
    }
    if (/^(- |\d+\. )/.test(l)) {
      flush(); const tag = l.startsWith('-') ? 'ul' : 'ol', items = [];
      while (i < lines.length && (/^(- |\d+\. )/.test(lines[i]) || /^  +\S/.test(lines[i]))) {
        if (/^\s/.test(lines[i])) items[items.length - 1] += ' ' + lines[i].trim(); else items.push(lines[i].replace(/^(- |\d+\. )/, ''));
        i++;
      }
      out.push(`<${tag}>${items.map(t => `<li>${inline(t)}</li>`).join('')}</${tag}>`); here.text += ' ' + items.join(' '); continue;
    }
    if (l.startsWith('<')) { flush(); const h = []; while (i < lines.length && lines[i].trim()) h.push(lines[i++]); out.push(h.join('\n')); continue; }
    para.push(l.trim()); i++;
  }
  flush();
  return { html: out.join('\n'), toc, text };
}

const walk = d => readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(join(d, e.name)) : e.name.endsWith('.md') ? [join(d, e.name)] : []);
const pages = walk(join(root, 'src/pages')).map(file => {
  const [, head, body] = readFileSync(file, 'utf8').replace(/\r/g, '').match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  const meta = Object.fromEntries(head.split('\n').map(l => [l.slice(0, l.indexOf(':')).trim(), l.slice(l.indexOf(':') + 1).trim()]));
  const src = relative(join(root, 'src/pages'), file).split(sep).join('/');
  return { ...meta, order: +meta.order, src, url: src.replace(/\.md$/, '.html'), ...markdown(body) };
}).sort((a, b) => sections.indexOf(a.section) - sections.indexOf(b.section) || a.order - b.order);
const listed = pages.filter(p => p.order);

const logo = '<svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="14" fill="none" stroke="#38b6ff" stroke-width="2"/><path d="M11 10.500h10M11 16h10M11 21.500h6" stroke="#6ee0ff" stroke-width="2.200" stroke-linecap="round"/></svg>';
const icon = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='15' fill='%23050a16' stroke='%2338b6ff' stroke-width='2'/%3E%3Cpath d='M11 10.500h10M11 16h10M11 21.500h6' stroke='%236ee0ff' stroke-width='2.400' stroke-linecap='round'/%3E%3C/svg%3E";

function page(p) {
  const up = p.src === '404.md' ? site.base : '../'.repeat(p.url.split('/').length - 1);
  const to = u => up + u.slice(1);
  const nav = sections.map(s => `<div class="group"><h2>${s}</h2><ul>${listed.filter(x => x.section === s).map(x => `<li><a href="${to('/' + x.url)}"${x === p ? ' aria-current="page"' : ''}>${esc(x.nav || x.title)}</a></li>`).join('')}</ul></div>`).join('');
  const n = listed.indexOf(p), prev = listed[n - 1], next = n >= 0 && listed[n + 1];
  const toc = p.toc.length > 2 ? `<nav class="toc" aria-label="On this page"><h2>On this page</h2><ul>${p.toc.map(([d, id, t]) => `<li class="d${d}"><a href="#${id}">${esc(t)}</a></li>`).join('')}</ul></nav>` : '';
  const repo = site.repo && p.order ? `<a href="${site.repo}/edit/main/src/pages/${p.src}">Edit this page</a> · <a href="${site.repo}/issues">Report a mistake</a> · ` : '';
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(p.url === 'index.html' ? site.name : p.title + ' – ' + site.name)}</title>
<meta name="description" content="${esc(p.desc)}">
<meta property="og:title" content="${esc(p.title)}">
<meta property="og:description" content="${esc(p.desc)}">
<meta name="color-scheme" content="dark">
<link rel="icon" href="${icon}">
<link rel="stylesheet" href="${to('/assets/site.css')}">
</head>
<body data-root="${up}">
<a class="skip" href="#main">Skip to content</a>
<header class="site"><button class="menu" type="button" aria-expanded="false" aria-controls="nav">Menu</button><a class="brand" href="${to('/index.html')}">${logo}<span>${site.name}</span></a>
<div class="search"><input id="search" type="search" placeholder="Search the specs" aria-label="Search the specs" autocomplete="off"><kbd>/</kbd><div id="results" hidden></div></div></header>
<div class="layout">
<nav id="nav" aria-label="Pages">${nav}</nav>
<main id="main"${toc ? '' : ' class="wide"'}>
<h1>${inline(p.title)}</h1>
<p class="lead">${inline(p.desc)}</p>
${p.spec ? `<p class="official"><span class="dim">Official document</span> <a href="${p.spec}">${esc(p.specname)}</a> <span class="dim">${esc(p.rev || '')}</span></p>` : ''}
${p.html.replace(/(href|src)="\/(?!\/)/g, `$1="${up}`)}
${n > 0 ? `<nav class="pager" aria-label="Previous and next">${prev ? `<a href="${to('/' + prev.url)}"><span>Previous</span>${esc(prev.nav || prev.title)}</a>` : '<span></span>'}${next ? `<a class="next" href="${to('/' + next.url)}"><span>Next</span>${esc(next.nav || next.title)}</a>` : ''}</nav>` : ''}
<footer>${repo}<a href="${to('/about.html')}">Sources and licence</a><br>A community reference, not affiliated with or endorsed by Microsoft. Windows, Windows Media Center and Xbox are trademarks of Microsoft Corporation.</footer>
</main>
${toc}
</div>
<script src="${to('/assets/search-index.js')}" defer></script>
<script src="${to('/assets/site.js')}" defer></script>
</body>
</html>
`;
}
for (const p of pages) { const f = join(root, p.url); mkdirSync(dirname(f), { recursive: true }); writeFileSync(f, page(p)); }

const clean = s => s.replace(/\{\w+\}|\[\[|\]\]|<[^>]+>/g, ' ').replace(/\]\((?:[^()]|\([^()]*\))*\)/g, ' ').replace(/[`*|\[\]]/g, '').replace(/\s+/g, ' ').trim();
writeFileSync(join(root, 'assets/search-index.js'), 'window.SPECS=' + JSON.stringify(listed.flatMap(p => p.text.filter(t => t.text.trim() || t.id).map(t => [p.url + (t.id ? '#' + t.id : ''), p.nav || p.title, t.title, clean(t.id ? t.text : p.title + ' ' + p.desc + ' ' + t.text)]))) + ';\n');
for (const f of readdirSync(join(root, 'src/data'))) copyFileSync(join(root, 'src/data', f), join(root, 'data', f));

// Every link inside the site has to lead somewhere.
const anchors = new Map(pages.map(p => [p.url, new Set([...page(p).matchAll(/ id="([^"]+)"/g)].map(m => m[1]))]));
let bad = 0;
for (const p of pages) for (const [, u] of p.html.matchAll(/href="([^"]+)"/g)) {
  if (/^https?:/.test(u)) continue;
  const [path, id] = u.split('#'), target = path ? path.slice(1) : p.url;
  if (target.startsWith('data/') || target.startsWith('assets/')) { readFileSync(join(root, target)); continue; }
  if (!u.startsWith('/') && !u.startsWith('#') || !anchors.has(target) || id && !anchors.get(target).has(id)) { console.error(`${p.src}: broken link ${u}`); bad++; }
}
console.log(`${pages.length} pages, ${bad} broken links`);
process.exitCode = bad ? 1 : 0;
