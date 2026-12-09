// npm runs a package's bin through a symlink (node_modules/.bin/revit-mcp). The server once compared the symlink path with its
// own real path, decided it was only being imported, and exited without starting, so `npx revit-mcp` did nothing at all.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, symlinkSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';

const real = join(dirname(fileURLToPath(import.meta.url)), '..', 'server.mjs');

function ask(path) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [path, '--mock'], { stdio: ['pipe', 'pipe', 'ignore'] });
    let out = '';
    const timer = setTimeout(() => { child.kill(); reject(new Error('no answer: the server never started')); }, 8000);
    child.stdout.on('data', (d) => {
      out += d;
      if (out.includes('\n')) { clearTimeout(timer); child.kill(); resolve(JSON.parse(out.split('\n')[0])); }
    });
    child.on('exit', () => { if (!out) { clearTimeout(timer); reject(new Error('exited without answering: the server never started')); } });
    child.stdin.write(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 't', version: '0' } } }) + '\n');
  });
}

test('the server starts when run directly', async () => {
  assert.equal((await ask(real)).result.serverInfo.name, 'revit-mcp');
});

test('the server starts when run through a symlink, as npm and npx do', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'revit-mcp-bin-'));
  const link = join(dir, 'revit-mcp');
  symlinkSync(real, link);
  try {
    assert.equal((await ask(link)).result.serverInfo.name, 'revit-mcp');
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
