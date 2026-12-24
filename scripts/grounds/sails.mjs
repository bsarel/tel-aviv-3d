import fs from 'fs'; // outlines of the coast agent's sails, read from its own file
const s = fs.readFileSync(process.argv[2], 'utf8').split('\n'), a = s.findIndex((l) => l.startsWith('const map = ')), b = s.findIndex((l, i) => i > a && l.startsWith('{ const P = '));
const inP = (x, y, p) => { let c = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) { const [q, r] = p[i], [d, e] = p[j]; if ((r > y) !== (e > y) && x < ((d - q) * (y - r)) / (e - r) + q) c = !c; } return c; };
const S = new Function('inP', s.slice(a, b + 1).join('\n') + '\nreturn SAIL;')(inP), o = [];
for (const q of S) for (let i = 1; i < q.l.length; i += 2) o.push(q.f(q.l[i]).map((p) => p.map((v) => +v.toFixed(1))));
fs.writeFileSync('ref/grounds/coastsails.json', JSON.stringify(o)); console.log(o.length, 'sails', o[0]);
