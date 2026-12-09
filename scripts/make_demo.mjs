#!/usr/bin/env node
// Builds assets/demo-light.svg and assets/demo-dark.svg: an animated terminal session against the SAMPLE model.
//
//   node scripts/make_demo.mjs            (needs `npm install` in server/)
//
// It starts the real server over stdio (--mock), makes the calls below, and draws what it really returned, trimmed.
// Nothing is typed by hand except the prompt. Every answer carries "mock": true in the real server too; the graphic
// says so in its title bar, because this is the sample model and not a live Revit session.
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
const client = new Client({ name: 'revit-mcp-demo-graphic', version: '0.0.0' });
await client.connect(transport);
const call = async (name, args = {}) => JSON.parse((await client.callTool({ name, arguments: args })).content.filter((c) => c.type === 'text').map((c) => c.text).join(''));

const status = await call('revit_status');
const overview = await call('model_overview');
const door = await call('element_details', { element_id: 100043 });
const write = await call('set_parameter', { element_id: 100043, parameter: 'Mark', value: 'D-999' });
const { tools } = await client.listTools();
await client.close();

const cats = overview.categories.slice(0, 3).map((c) => `${c.name} ${c.instances}`).join(' · ');
const trim = (s, n) => (s.length > n ? s.slice(0, n - 1) + '…' : s);

// Each step: what the person asked, the tool the assistant called, and a few lines of the real answer.
const steps = [
  { ask: 'Which model is open, and can you change it?', tool: 'revit_status', out: [
    `${status.revit.document}  ·  Revit ${status.revit.version}  ·  ${status.revit.units}`,
    `writesAllowed: ${status.writesAllowed}   levels: ${status.levels}` ] },
  { ask: 'Give me the picture of this model.', tool: 'model_overview', out: [
    `${overview.elements} elements  ·  ${overview.levels} levels  ·  ${overview.sheets} sheets  ·  ${overview.warnings} warnings`,
    cats ] },
  { ask: 'What is door 100043?', tool: 'element_details {"element_id":100043}', out: [
    `${door.element.family}: ${door.element.type}  ·  level ${door.element.level}`,
    `Mark ${door.element.parameters.Mark}  ·  Fire Rating ${door.element.parameters['Fire Rating']}` ] },
  { ask: 'Set its Mark to D-999.', tool: 'set_parameter {"element_id":100043,"parameter":"Mark","value":"D-999"}', out: [
    `refused: ${write.code}`,
    trim(write.error.replace(/\s+/g, ' '), 98) ], bad: true },
];

const themes = {
  light: { bg: '#ffffff', bar: '#f2f2f5', edge: '#d9d9de', text: '#1d1d1f', dim: '#6e6e73', ask: '#0071e3', ok: '#1a7f37', tool: '#8250df', bad: '#c4342d', shadow: 'rgba(0,0,0,.12)' },
  dark: { bg: '#1c1c1e', bar: '#2a2a2d', edge: '#3a3a3e', text: '#f5f5f7', dim: '#98989f', ask: '#4da3ff', ok: '#3ddc84', tool: '#c6a0ff', bad: '#ff6961', shadow: 'rgba(0,0,0,.5)' },
};
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const W = 900, LINE = 22, TOP = 74, FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
const STEP = 3.6;            // seconds per step
const total = steps.length * STEP + 2.4;

function svg(t) {
  let y = TOP, css = '', body = '';
  steps.forEach((s, i) => {
    const t0 = i * STEP;
    const lines = [
      { txt: `you   ${s.ask}`, fill: t.ask, at: t0 },
      { txt: `call  ${trim(s.tool, 92)}`, fill: t.tool, at: t0 + 0.7 },
      ...s.out.map((o, k) => ({ txt: `      ${o}`, fill: s.bad && k === 0 ? t.bad : t.text, at: t0 + 1.4 + k * 0.45 })),
    ];
    lines.forEach((l, k) => {
      const id = `l${i}_${k}`;
      css += `.${id}{opacity:0;animation:show ${total}s linear infinite;animation-delay:0s}@keyframes ${id}{}`;
      // reveal at l.at, stay until the loop restarts
      const a = (l.at / total * 100).toFixed(2), b = ((l.at + 0.25) / total * 100).toFixed(2);
      css += `.${id}{animation-name:k${id}}@keyframes k${id}{0%,${a}%{opacity:0;transform:translateY(3px)}${b}%,92%{opacity:1;transform:none}100%{opacity:0}}`;
      body += `<text class="${id}" x="28" y="${y}" fill="${l.fill}" font-size="14.5" font-family="${FONT}" xml:space="preserve">${esc(l.txt)}</text>`;
      y += LINE;
    });
    y += 10;
  });
  const H = y + 22;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-labelledby="t d">
<title id="t">revit-mcp: a session against the sample model</title>
<desc id="d">An animated terminal session on the sample model, not a live Revit session. An assistant asks which model is open, gets an overview, reads a door, and is refused when it tries to change a parameter, because the server is read-only by default. The answers are the server's real responses, trimmed.</desc>
<style>${css}</style>
<rect x="1" y="1" width="${W - 2}" height="${H - 2}" rx="16" fill="${t.bg}" stroke="${t.edge}"/>
<path d="M1 17a16 16 0 0 1 16-16h${W - 34}a16 16 0 0 1 16 16v26H1z" fill="${t.bar}"/>
<line x1="1" y1="43" x2="${W - 1}" y2="43" stroke="${t.edge}"/>
<circle cx="26" cy="22" r="6" fill="#ff5f57"/><circle cx="46" cy="22" r="6" fill="#febc2e"/><circle cx="66" cy="22" r="6" fill="#28c840"/>
<text x="${W / 2}" y="27" text-anchor="middle" fill="${t.dim}" font-size="13" font-family="${FONT}">revit-mcp · ${tools.length} tools · sample model, no Revit running</text>
${body}
<text x="${W - 24}" y="${H - 14}" text-anchor="end" fill="${t.dim}" font-size="11.5" font-family="${FONT}">Real server responses against the sample model, trimmed. Every answer carries "mock": true.</text>
</svg>
`;
}
for (const name of ['light', 'dark']) writeFileSync(join(here, '..', 'assets', `demo-${name}.svg`), svg(themes[name]));
console.log(`wrote assets/demo-light.svg and demo-dark.svg (${steps.length} steps, ${tools.length} tools)`);
