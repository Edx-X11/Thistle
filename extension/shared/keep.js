/* Turns the page you're on into Markdown, and its tables into spreadsheets. Runs in the page, and sends nothing anywhere. (MIT) */
(function (root) {
'use strict';
const SKIP = /^(script|style|noscript|template|svg|canvas|iframe|object|embed|form|input|select|textarea|button|dialog|nav|footer|aside|audio|video|head)$/, BLOCK = /^(address|article|center|dd|details|div|dl|dt|fieldset|figcaption|figure|header|hgroup|main|p|section|summary)$/;
const hidden = e => { if (e.hidden || e.getAttribute('aria-hidden') === 'true') return true; if (!e.isConnected) return false; const s = root.getComputedStyle(e); return s.display === 'none' || s.visibility === 'hidden'; };
const tidy = t => t.replace(/[ \t]*\n[ \t]*/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
// Spaces and line ends that matter (code, and the start of a line in a list) wait as these two until the end, so tidying leaves them be
const SP = '\uE000', NL = '\uE001', held = t => t.replace(/ /g, SP).replace(/\t/g, SP.repeat(4)).replace(/\r?\n/g, NL), loose = t => t.replaceAll(SP, ' ').replaceAll(NL, '\n');
const flat = t => t.replace(/\s+/g, ' ').trim();
const esc = t => t.replace(/([\\`*_[\]<])/g, '\\$1');
const url = (e, k) => { try { const u = new URL(e.getAttribute(k), root.document.baseURI); return /^https?:$/.test(u.protocol) ? u.href.replace(/[()\s]/g, c => encodeURIComponent(c).replace('(', '%28').replace(')', '%29')) : ''; } catch { return ''; } };
/** A mark goes round the words, never round the spaces beside them. */
const mark = (t, m) => { const x = /^(\s*)([\s\S]*?)(\s*)$/.exec(t); return x[2] ? x[1] + m + x[2] + m + x[3] : t; };
const own = t => [...t.rows].filter(r => !hidden(r));
/** Rows of a table, all as wide as the widest, with joined cells kept in their place. */
function grid(t, say) {
  const out = []; own(t).forEach((r, y) => { let x = 0; out[y] ||= []; for (const c of r.cells) { while (out[y][x] !== undefined) x++; const w = Math.min(c.colSpan || 1, 100), h = Math.min(c.rowSpan || 1, 200), v = say(c); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) (out[y + j] ||= [])[x + i] = i || j ? '' : v; x += w; } });
  const rows = out.slice(0, own(t).length), wide = Math.max(0, ...rows.map(r => r.length)); return rows.map(r => Array.from({ length: wide }, (_, i) => r[i] ?? ''));
}
/** Tables used only to lay a page out hold other tables, or a single row or column. */
const real = t => !hidden(t) && !/^(presentation|none)$/.test(t.getAttribute('role') || '') && !t.querySelector('table') && t.rows.length > 1 && [...t.rows].some(r => r.cells.length > 1);
function walk(n, deep) {
  if (n.nodeType === 3) return esc(n.data.replace(/\s+/g, ' '));
  if (n.nodeType !== 1 && n.nodeType !== 11) return '';
  const inside = d => [...n.childNodes].map(c => walk(c, d ?? deep)).join(''); if (n.nodeType === 11) return inside();
  const tag = n.localName; if (SKIP.test(tag) || hidden(n)) return '';
  if (/^h[1-6]$/.test(tag)) { const t = flat(inside()); return t ? `\n\n${'#'.repeat(+tag[1])} ${t}\n\n` : ''; }
  switch (tag) {
    case 'br': return '\n'; case 'hr': return '\n\n---\n\n';
    case 'b': case 'strong': return mark(inside(), '**'); case 'i': case 'em': return mark(inside(), '*'); case 's': case 'del': return mark(inside(), '~~');
    case 'pre': { const t = n.textContent.replace(/\n$/, ''), f = '`'.repeat(Math.max(3, ...[...t.matchAll(/`+/g)].map(m => m[0].length + 1))); return `\n\n${f}${NL}${held(t)}${NL}${f}\n\n`; }
    case 'code': case 'kbd': case 'samp': { const t = flat(n.textContent); return !t ? '' : t.includes('`') ? `\`\` ${t} \`\`` : `\`${t}\``; }
    case 'a': { const t = flat(inside()), u = url(n, 'href'); return !t ? '' : u ? `[${t}](${u})` : t; }
    case 'img': { const u = url(n, 'src'), t = flat(n.alt || ''); return u && t ? `![${esc(t)}](${u})` : ''; }
    case 'blockquote': { const t = tidy(inside()); return t ? `\n\n${t.split(/\n|\uE001/).map(l => l ? '> ' + l : '>').join('\n')}\n\n` : ''; }
    case 'ul': case 'ol': case 'menu': { let i = tag === 'ol' ? n.start || 1 : 0; const l = [...n.children].filter(c => c.localName === 'li' && !hidden(c)).map(c => { const t = tidy([...c.childNodes].map(x => walk(x, deep + 1)).join('')), m = tag === 'ol' ? `${i++}. ` : '- '; return t ? m + t.replace(/\n+|\uE001/g, x => x + SP.repeat(m.length)) : ''; }).filter(Boolean); return l.length ? `${deep ? '\n' : '\n\n'}${l.join('\n')}${deep ? '\n' : '\n\n'}` : ''; }
    case 'table': { if (!real(n)) return [...n.rows].map(r => [...r.cells].map(c => `\n\n${walk(c, deep)}\n\n`).join('')).join(''); const g = grid(n, c => flat([...c.childNodes].map(x => walk(x, 0)).join('')).replace(/\|/g, '\\|')); return `\n\n${[g[0], g[0].map(() => '---'), ...g.slice(1)].map(r => `| ${r.join(' | ')} |`).join('\n')}\n\n`; }
  }
  return BLOCK.test(tag) ? `\n\n${inside()}\n\n` : inside();
}
/** What you've selected, or else the article, or else the page. Never what's typed into a form. */
function markdown(from) {
  const d = root.document, s = root.getSelection && root.getSelection(), picked = !from && s && s.rangeCount && !s.isCollapsed && String(s).trim();
  const arts = d.querySelectorAll('article'), top = from || (picked ? s.getRangeAt(0).cloneContents() : d.querySelector('main, [role=main]') || (arts.length === 1 ? arts[0] : d.body)); if (!top) return '';
  let t = tidy(walk(top, 0)); if (from) return loose(t); if (!t && !picked && top !== d.body) t = tidy(walk(d.body, 0));
  const title = flat(d.title); return (title && !/^# /m.test(t) ? `# ${esc(title)}\n\n` : '') + `${loose(t)}\n\nFrom <${root.location.href.replace(/[<>\s]/g, encodeURIComponent)}>\n`;
}
const tables = () => [...root.document.querySelectorAll('table')].filter(real);
/** A cell that starts like a sum is kept as words, so opening the file never runs anything a website wrote. */
const cell = v => { v = String(v); if (/^[=@\t\r]/.test(v) || /^[+-]/.test(v) && !/^[+-][\d.,\s]*%?$/.test(v)) v = "'" + v; return /[",\n\r]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v; };
const csv = rows => rows.map(r => r.map(cell).join(',')).join('\r\n') + '\r\n';
const sheets = () => tables().slice(0, 50).map(t => csv(grid(t, c => flat(c.innerText ?? c.textContent))));
const name = () => (flat(root.document.title) || root.location.hostname || 'Page').replace(/[\\/:*?"<>|\u0000-\u001f\u200e\u200f\u202a-\u202e]/g, ' ').replace(/\s+/g, ' ').replace(/^[. ]+|[. ]+$/g, '').slice(0, 80).trim() || 'Page';
root.ThistleKeep = { markdown, tables: () => tables().length, sheets, csv, name };
})(globalThis);
