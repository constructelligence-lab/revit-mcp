#!/usr/bin/env node
// Builds assets/chat-light.svg and assets/chat-dark.svg: an animated chat in which an assistant asks Revit
// questions through revit-mcp, against the SAMPLE model.
//
//   node scripts/make_chat_demo.mjs            (needs `npm install` in server/)
//
// It starts the real server over stdio (--mock), makes the calls below, and writes every number and name in the
// answers from what the server returned. The questions are written here; the answers' wording is a template filled
// from the results, the way an assistant would summarise them. The graphic says it is the sample model.
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { createRequire } from 'node:module';

const here = dirname(fileURLToPath(import.meta.url));
const server = join(here, '..', 'server');
const require = createRequire(join(server, 'package.json'));
const { Client } = await import(require.resolve('@modelcontextprotocol/sdk/client/index.js'));
const { StdioClientTransport } = await import(require.resolve('@modelcontextprotocol/sdk/client/stdio.js'));

const transport = new StdioClientTransport({ command: process.execPath, args: [join(server, 'server.mjs'), '--mock'], stderr: 'ignore' });
const client = new Client({ name: 'revit-mcp-chat-graphic', version: '0.0.0' });
await client.connect(transport);
const call = async (name, args = {}) => {
  const r = await client.callTool({ name, arguments: args });
  return { isError: !!r.isError, value: JSON.parse(r.content.filter((c) => c.type === 'text').map((c) => c.text).join('')) };
};

const overview = (await call('model_overview')).value;
const warnings = (await call('model_warnings')).value;
const dup = warnings.warnings.find((w) => /duplicate 'Mark'/.test(w.description));
const target = dup.element_ids[dup.element_ids.length - 1];
const write = await call('set_parameter', { element_id: target, parameter: 'Mark', value: 'D-999' });
await client.close();
if (!write.isError || write.value.code !== 'read_only_server') throw new Error('expected the read-only refusal');

const plural = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`;
const cats = overview.categories.map((c) => `${c.instances} ${c.name.toLowerCase()}`).join(', ');
const steps = [
  {
    ask: "What's open in Revit, and what's in it?",
    tool: 'model_overview', result: `${overview.elements} elements`,
    answer: [`${overview.document} (Revit ${overview.revit_version}): ${overview.elements} elements on ${overview.levels} levels,`,
      `${cats}. ${plural(overview.sheets, 'sheet')} and ${plural(overview.warnings, 'warning')}.`],
  },
  {
    ask: 'Anything I should fix before we issue?',
    tool: 'model_warnings', result: plural(warnings.total, 'warning'),
    answer: warnings.warnings.slice(0, 4).map((w) => `•  ${w.description.replace(/\.$/, '')}`
      + (w.element_ids.length ? ` (${w.element_ids.join(', ')})` : '')).concat(
      warnings.total > 4 ? [`and ${warnings.total - 4} more.`] : []),
  },
  {
    ask: `Renumber ${target} to D-999.`,
    tool: 'set_parameter', result: `refused: ${write.value.code}`, bad: true,
    answer: ["I can't: this server is read-only, so nothing in the model changes. Start it with --allow-writes",
      '(and enable writes in the add-in) and I will preview the change before applying it, as one undoable step.'],
  },
];

const themes = {
  light: { bg: '#ffffff', frame: '#f5f5f7', edge: '#d9d9de', text: '#1d1d1f', dim: '#6e6e73', me: '#0071e3', meText: '#ffffff',
    chip: '#f2edfc', chipEdge: '#d9ccf5', chipText: '#5b36b0', bad: '#c4342d', badBg: '#fdeeed', badEdge: '#f3c9c6' },
  dark: { bg: '#1c1c1e', frame: '#2a2a2d', edge: '#3a3a3e', text: '#f5f5f7', dim: '#98989f', me: '#0a84ff', meText: '#ffffff',
    chip: '#2c2440', chipEdge: '#4a3b70', chipText: '#c6a0ff', bad: '#ff6961', badBg: '#3a2224', badEdge: '#6b3333' },
};
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif";
const MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
const W = 900, PAD = 28, LINE = 21;
const STEP = 4.6, total = steps.length * STEP + 3;

// lay out every step top to bottom: question bubble, tool chip, answer lines
const items = [];
let y = 62;
steps.forEach((s, i) => {
  const t0 = 0.6 + i * STEP;
  const askW = Math.min(W - 2 * PAD, s.ask.length * 8.1 + 32);
  items.push({ t: t0, kind: 'ask', y, w: askW, s });
  y += 46;
  items.push({ t: t0 + 0.9, kind: 'chip', y, s });
  y += 36;
  items.push({ t: t0 + 1.8, kind: 'answer', y, s });
  y += s.answer.length * LINE + 22;
});
const H = y + 30;

function svg(name) {
  const c = themes[name];
  const css = [];
  const body = [];
  items.forEach((it, i) => {
    const a = (it.t / total * 100).toFixed(2), b = ((it.t + 0.35) / total * 100).toFixed(2);
    css.push(`.i${i}{opacity:0;animation:k${i} ${total}s linear infinite}`
      + `@keyframes k${i}{0%,${a}%{opacity:0;transform:translateY(4px)}${b}%,94%{opacity:1;transform:none}100%{opacity:0}}`);
    const s = it.s;
    if (it.kind === 'ask') {
      const x = W - PAD - it.w;
      body.push(`<g class="i${i}"><rect x="${x}" y="${it.y}" width="${it.w}" height="34" rx="17" fill="${c.me}"/>`
        + `<text x="${x + 16}" y="${it.y + 22}" font-family="${SANS}" font-size="15" fill="${c.meText}">${esc(s.ask)}</text></g>`);
    } else if (it.kind === 'chip') {
      const label = `${s.tool}  →  ${s.result}`;
      const w = label.length * 7.4 + 40;
      const fill = s.bad ? c.badBg : c.chip, edge = s.bad ? c.badEdge : c.chipEdge, ink = s.bad ? c.bad : c.chipText;
      body.push(`<g class="i${i}"><rect x="${PAD}" y="${it.y}" width="${w}" height="26" rx="6" fill="${fill}" stroke="${edge}"/>`
        + `<circle cx="${PAD + 14}" cy="${it.y + 13}" r="4" fill="${ink}"/>`
        + `<text x="${PAD + 26}" y="${it.y + 17.5}" font-family="${MONO}" font-size="12.5" fill="${ink}">${esc(label)}</text></g>`);
    } else {
      const lines = s.answer.map((l, k) => `<text x="${PAD}" y="${it.y + 14 + k * LINE}" font-family="${SANS}" font-size="15" fill="${c.text}">${esc(l)}</text>`);
      body.push(`<g class="i${i}">${lines.join('')}</g>`);
    }
  });
  const title = `${overview.document} · sample model`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-labelledby="t d">
<title id="t">An assistant asks Revit questions through revit-mcp</title>
<desc id="d">An animated chat against the revit-mcp sample model, not a live Revit session. Asked what is in the model, the assistant calls model_overview and reports ${overview.elements} elements on ${overview.levels} levels. Asked what to fix, it calls model_warnings and lists the warnings. Asked to renumber an element, it calls set_parameter and is refused, because the server is read-only by default. Every number comes from the server's real responses.</desc>
<style>${css.join('')}</style>
<rect x="0.5" y="0.5" width="${W - 1}" height="${H - 1}" rx="12" fill="${c.bg}" stroke="${c.edge}"/>
<path d="M0.5 12.5a12 12 0 0 1 12-12h${W - 25}a12 12 0 0 1 12 12v27h-${W - 1}z" fill="${c.frame}"/>
<line x1="0.5" y1="40" x2="${W - 0.5}" y2="40" stroke="${c.edge}"/>
<circle cx="22" cy="20" r="5.5" fill="#ff5f57"/><circle cx="40" cy="20" r="5.5" fill="#febc2e"/><circle cx="58" cy="20" r="5.5" fill="#28c840"/>
<text x="${W / 2}" y="25" text-anchor="middle" font-family="${SANS}" font-size="13" fill="${c.dim}">Assistant + revit-mcp  ·  ${esc(title)}</text>
${body.join('\n')}
<text x="${W - PAD}" y="${H - 12}" text-anchor="end" font-family="${SANS}" font-size="11.5" fill="${c.dim}">Real server responses on the sample model (--mock). Regenerate: node scripts/make_chat_demo.mjs</text>
</svg>
`;
}

for (const name of Object.keys(themes)) {
  const p = join(here, '..', 'assets', `chat-${name}.svg`);
  writeFileSync(p, svg(name));
  console.log('wrote', p);
}
