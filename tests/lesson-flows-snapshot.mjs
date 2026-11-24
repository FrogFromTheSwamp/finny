import { readFileSync, writeFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { pathToFileURL } from 'node:url';

export const snapshotURL = new URL('./lesson-flows.snapshot.json', import.meta.url);
const catalogURL = new URL('../content/lessons.json', import.meta.url);
const flowURL = new URL('../src/features/learning/lessonFlows.ts', import.meta.url);
let loadNumber = 0;

export function readCatalog() {
  return JSON.parse(readFileSync(catalogURL, 'utf8'));
}

export async function buildFlows(catalog = readCatalog()) {
  // Node загружает реальный сборщик. Вместо ресурсов Metro используем их пути.
  const hooks = registerHooks({
    resolve(specifier, context, next) {
      if (context.parentURL?.startsWith(flowURL.href)) {
        let value;
        if (specifier.endsWith('.png')) value = specifier;
        if (specifier === '../../../content/lessons.json') value = catalog;
        if (value !== undefined) {
          const source = 'export default ' + JSON.stringify(value);
          return { shortCircuit: true, url: 'data:text/javascript,' + encodeURIComponent(source) };
        }
      }
      return next(specifier, context);
    },
  });
  try {
    // Отдельный экземпляр модуля для каждой копии каталога.
    return (await import(flowURL.href + '?run=' + ++loadNumber)).LESSON_FLOWS;
  } finally {
    hooks.deregister();
  }
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  writeFileSync(snapshotURL, JSON.stringify(await buildFlows(), null, 2) + '\n', { flag: 'wx' });
}
