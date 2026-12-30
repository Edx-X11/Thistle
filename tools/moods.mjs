// Runs every mood in moods/ and writes the gallery's list:  node tools/moods.mjs site/moods/index.json
// A mood with a mistake, no name, or a picture only its author has stops it.
import fs from 'fs'; import path from 'path'; import vm from 'vm';
const root = path.resolve(import.meta.dirname, '..'), E = path.join(root, 'extension'), out = process.argv[2];
globalThis.browser = { storage: { local: { get: async d => d, set: async () => {} } } };
for (const f of ['shared/parser', 'shared/interp', 'mood/draw', 'mood/sound', 'mood/mood']) vm.runInThisContext(fs.readFileSync(path.join(E, f + '.js'), 'utf8') + (f === 'mood/mood' ? '\nglobalThis.Mood = Mood;' : ''), { filename: f + '.js' });
const list = []; let bad = 0; const names = new Set();
for (const f of fs.readdirSync(path.join(root, 'moods')).filter(f => f.endsWith('.rbis')).sort()) {
  const code = fs.readFileSync(path.join(root, 'moods', f), 'utf8'), tag = k => (new RegExp(`^\\s*//\\s*@${k}\\s+(.+)$`, 'm').exec(code) || [])[1]?.trim().slice(0, 40) || '', name = tag('name'), r = code.length > 8000 ? { error: 'Over 8,000 characters.' } : await globalThis.Mood.run(code);
  const about = code.split('\n').filter(l => /^\s*\/\//.test(l) && !/@\w+/.test(l)).slice(0, 2).map(l => l.replace(/^\s*\/\/\s*/, '')).join(' ').slice(0, 160), why = r.error || (!name ? 'It needs a line like // @name My mood' : names.has(name.toLowerCase()) ? `There is already a mood called ${name}` : '');
  if (why) { bad++; console.log(`FAIL ${f}: ${why}`); continue; } names.add(name.toLowerCase()); console.log(`ok   ${name}`); list.push({ name, author: tag('author'), about, code, colors: r.colors, picture: r.picture, effect: r.effect, sound: r.sound && r.sound.kind });
}
if (bad) process.exit(1); if (out) { fs.mkdirSync(path.dirname(out), { recursive: true }); fs.writeFileSync(out, JSON.stringify(list)); }
process.exit(0);
