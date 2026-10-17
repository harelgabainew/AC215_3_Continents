import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import ts from 'typescript';

// Retained, unused UI templates are pending product review. Follow imports so
// any template becomes subject to the lint gate as soon as it is used.
const root = process.cwd();
const config = ts.readConfigFile('tsconfig.json', (file) =>
  ts.sys.readFile(file),
);
const { options } = ts.parseJsonConfigFileContent(config.config, ts.sys, root);
const visited = new Set();
function visit(file) {
  file = path.resolve(file);
  if (
    visited.has(file) ||
    file.includes(`${path.sep}node_modules${path.sep}`) ||
    !/\.(tsx?|mjs)$/.test(file)
  )
    return;
  visited.add(file);
  const source = ts.createSourceFile(
    file,
    fs.readFileSync(file, 'utf8'),
    ts.ScriptTarget.Latest,
    true,
  );
  function walk(node) {
    const specifier =
      (ts.isImportDeclaration(node) || ts.isExportDeclaration(node)) &&
      node.moduleSpecifier;
    if (specifier && ts.isStringLiteral(specifier)) {
      const resolved = ts.resolveModuleName(
        specifier.text,
        file,
        options,
        ts.sys,
      ).resolvedModule;
      if (resolved) visit(resolved.resolvedFileName);
    }
    if (
      ts.isCallExpression(node) &&
      node.expression.kind === ts.SyntaxKind.ImportKeyword &&
      ts.isStringLiteral(node.arguments[0])
    ) {
      const resolved = ts.resolveModuleName(
        node.arguments[0].text,
        file,
        options,
        ts.sys,
      ).resolvedModule;
      if (resolved) visit(resolved.resolvedFileName);
    }
    ts.forEachChild(node, walk);
  }
  walk(source);
}
for (const directory of [
  'app',
  'api',
  'features',
  'state',
  'demo',
  'tests',
  'scripts',
]) {
  for (const file of fs.readdirSync(directory, { recursive: true })) {
    const absolute = path.join(root, directory, file);
    if (fs.statSync(absolute).isFile()) visit(absolute);
  }
}
['vite.config.ts', 'next.config.ts', 'playwright.config.mjs'].forEach(visit);
console.log(
  `Linting ${visited.size} active source, configuration and test files.`,
);
const result = spawnSync(
  process.execPath,
  ['node_modules/oxlint/bin/oxlint', '--deny-warnings', ...visited],
  { stdio: 'inherit' },
);
process.exit(result.status ?? 1);
