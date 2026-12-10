import {readFile,writeFile} from 'node:fs/promises';
const root = new URL('./', import.meta.url);
let html = await readFile(new URL('index.html',root),'utf8');
const css = await readFile(new URL('style.css',root),'utf8');
html = html.replace('<link rel="stylesheet" href="style.css">', `<style>${css}</style>`);
for (const file of ['model.js','guide.js','app.js']) {
  const source = await readFile(new URL(file,root),'utf8');
  html=html.replace(`<script src="${file}"></script>`,`<script>${file==='model.js'?'globalThis.NoteOffline=true;\n':''}${source.replace(/<\/script/gi,'<\\/script')}</script>`);
}
if (/<script\b[^>]*\bsrc\s*=|<link\b[^>]*rel=["']stylesheet/i.test(html)) throw new Error('Offline viewer still contains an external runtime asset.');
await writeFile(new URL('offline.html',root),html);
process.stdout.write(`Self-contained viewer: ${Buffer.byteLength(html)} bytes\n`);
