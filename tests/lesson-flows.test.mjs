import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

import { buildFlows, readCatalog, snapshotURL } from './lesson-flows-snapshot.mjs';

test('состав и порядок шагов каждого урока совпадают со снимком', async () => {
  const catalog = readCatalog();
  const expected = JSON.parse(readFileSync(snapshotURL, 'utf8'));
  const actual = await buildFlows(catalog);
  assert.deepEqual(Object.keys(actual).sort(), catalog.lessons.map(lesson => lesson.id).sort());
  for (const [lesson, steps] of Object.entries(actual)) {
    assert.deepEqual(steps, expected[lesson], lesson);
  }
});
