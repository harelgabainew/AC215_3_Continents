import { access, readFile } from 'node:fs/promises';
import ts from 'typescript';

const appRoot = new URL('../', import.meta.url);
const modules = new Map();

async function localModule(specifier, parent) {
  const url = specifier.startsWith('@/')
    ? new URL(specifier.slice(2), appRoot)
    : new URL(specifier, parent);
  for (const suffix of ['', '.tsx', '.ts', '.mjs', '.js']) {
    const candidate = new URL(url.href + suffix);
    try {
      await access(candidate);
      return candidate;
    } catch {
      /* Try the next source extension. */
    }
  }
  throw new Error(`Missing test import: ${url.href}`);
}

/** Compile local TSX imports in memory; bare imports use the app's installed packages. */
async function moduleUrl(url) {
  if (modules.has(url.href)) return modules.get(url.href);
  const compiled = (async () => {
    const source = await readFile(url, 'utf8');
    const { outputText } = ts.transpileModule(source, {
      compilerOptions: {
        jsx: ts.JsxEmit.ReactJSX,
        module: ts.ModuleKind.ESNext,
        target: ts.ScriptTarget.ES2022,
      },
    });
    const imports = [...outputText.matchAll(/from (["'])([^"']+)\1/g)];
    const replacements = await Promise.all(
      imports.map(async (match) => {
        const specifier = match[2];
        const resolved =
          specifier.startsWith('.') || specifier.startsWith('@/')
            ? await moduleUrl(await localModule(specifier, url))
            : import.meta.resolve(specifier);
        return `from ${JSON.stringify(resolved)}`;
      }),
    );
    let js = outputText;
    for (let index = imports.length - 1; index >= 0; index--) {
      const match = imports[index];
      js =
        js.slice(0, match.index) +
        replacements[index] +
        js.slice(match.index + match[0].length);
    }
    return `data:text/javascript;base64,${Buffer.from(js).toString('base64')}`;
  })();
  modules.set(url.href, compiled);
  return compiled;
}

/** React rendering tests, not browser automation or a substitute for visual QA. */
export async function loadComponent(url, name = 'default') {
  return (await import(await moduleUrl(url)))[name];
}
