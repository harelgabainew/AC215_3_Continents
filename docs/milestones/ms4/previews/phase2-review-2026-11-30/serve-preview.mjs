// Serve only the self-contained review artifact; no app, repository or API proxy.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
const artifact = new URL('./phase2-review.html', import.meta.url);
const server = createServer(async (request, response) => {
  const path = new URL(request.url, 'http://127.0.0.1:5180').pathname;
  if (path === '/favicon.ico') { response.writeHead(204); response.end(); return; }
  if (!['/', '/phase2-review.html'].includes(path) || !['GET', 'HEAD'].includes(request.method)) {
    response.writeHead(404); response.end('Not found'); return;
  }
  const content = await readFile(artifact);
  response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store', 'Content-Length': content.length });
  response.end(request.method === 'HEAD' ? undefined : content);
});
server.listen(5180, '127.0.0.1', () => console.log('Phase 2 review: http://127.0.0.1:5180/phase2-review.html'));
