// Generates .opencode/agents/*.md from .claude/agents/*.md (source of truth).
import fs from 'node:fs'; import path from 'node:path';
const src = '.claude/agents', dst = '.opencode/agents';
fs.mkdirSync(dst, { recursive: true });
const toolMap = { Read:'read', Write:'write', Edit:'edit', Bash:'bash', Glob:'glob', Grep:'grep', Agent:'task' };
for (const f of fs.readdirSync(src).filter(f => f.endsWith('.md'))) {
  const t = fs.readFileSync(path.join(src, f), 'utf8').replace(/\r\n/g, '\n');
  const m = t.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  if (!m) throw new Error('no frontmatter: ' + f);
  const get = k => ((m[1].match(new RegExp('^' + k + ':[ \t]*(.*)$', 'm')) || [])[1] || '').trim();
  const tools = get('tools').split(',').map(s => s.trim()).filter(Boolean);
  // MCP tools: Claude name mcp__<server>__<tool> -> opencode name <server>_<tool>
  const mcp = tools.filter(x => x.startsWith('mcp__')).map(x => x.slice(5).replace('__', '_'));
  const on = new Set(tools.map(x => toolMap[x]).filter(Boolean));
  const orch = get('name') === 'orchestrator';
  const lines = ['---', 'description: ' + JSON.stringify(get('description')), 'mode: ' + (orch ? 'all' : 'subagent'), 'temperature: 0.1', 'tools:'];
  for (const k of ['read','write','edit','bash','glob','grep','task']) lines.push(`  ${k}: ${on.has(k)}`);
  for (const k of mcp) lines.push(`  ${JSON.stringify(k)}: true`);
  lines.push('---', '');
  fs.writeFileSync(path.join(dst, f), lines.join('\n') + m[2]);
}
console.log('synced', fs.readdirSync(dst).length, 'agents');
