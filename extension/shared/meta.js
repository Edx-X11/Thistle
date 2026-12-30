/* The comment header of a page script, and which pages it matches. (MIT)
     // @name   Calm YouTube
     // @match  *://*.youtube.com/*
     // @net    api.example.com          (sites http.get may talk to) */
(function (root) {
'use strict';
const PAT = /^(\*|https?):\/\/(\*|(?:\*\.)?[^/*:\s]+)(\/\S*)$/;
function parse(code) {
  const m = { name: '', description: '', version: '', author: '', match: [], exclude: [], net: [], run: 'end', errors: [] };
  for (const line of String(code).split('\n')) {
    if (/^\s*$/.test(line) || line.startsWith('#!')) continue;
    const c = /^\s*\/\/(.*)$/.exec(line); if (!c) break;
    const h = /^\s*@(\w+)\s*(.*?)\s*$/.exec(c[1]); if (!h) continue;
    const [, k, v] = h;
    if (k === 'match' || k === 'exclude') { if (PAT.test(v)) m[k].push(v); else m.errors.push(`"${v}" isn't a page pattern. They look like *://*.example.com/*`); }
    else if (k === 'net') { for (const x of v.split(/[\s,]+/).filter(Boolean)) if (/^(\*\.)?[a-z0-9.-]+$/i.test(x)) m.net.push(x.toLowerCase()); else m.errors.push(`"${x}" isn't a site name for @net.`); }
    else if (k === 'run') { if (v === 'start' || v === 'end') m.run = v; else m.errors.push('@run is start or end.'); }
    else if (['name', 'description', 'version', 'author'].includes(k)) m[k] = v.slice(0, 200);
  }
  if (!m.name) m.errors.unshift('Give the script a name: // @name My script');
  if (!m.match.length) m.errors.push('Say which pages it runs on: // @match *://*.example.com/*');
  return m;
}
const esc = s => s.replace(/[.+?^${}()|[\]\\]/g, '\\$&');
function test(p, href) {
  const m = PAT.exec(p); if (!m) return false; let u; try { u = new URL(href); } catch { return false; }
  if (m[1] === '*' ? !/^https?:$/.test(u.protocol) : u.protocol !== m[1] + ':') return false;
  const h = m[2].toLowerCase(); if (h !== '*' && !(h.startsWith('*.') ? u.hostname === h.slice(2) || u.hostname.endsWith(h.slice(1)) : u.hostname === h)) return false;
  return new RegExp('^' + esc(m[3]).replace(/\*/g, '.*') + '$').test(u.pathname + u.search);
}
const matches = (s, href) => s.match.some(p => test(p, href)) && !(s.exclude || []).some(p => test(p, href));
const netAllowed = (list, u) => /^https?:$/.test(u.protocol) && (list || []).some(h => h.startsWith('*.') ? u.hostname === h.slice(2) || u.hostname.endsWith(h.slice(1)) : u.hostname === h);
root.ThistleMeta = { parse, matches, test, netAllowed };
})(globalThis);
