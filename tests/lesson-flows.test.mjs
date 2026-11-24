import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

import { buildFlows, readCatalog, snapshotURL } from './lesson-flows-snapshot.mjs';

const expected = JSON.parse(readFileSync(snapshotURL, 'utf8'));

test('состав и порядок шагов каждого урока совпадают со снимком', async () => {
  const catalog = readCatalog();
  const actual = await buildFlows(catalog);
  assert.deepEqual(Object.keys(actual).sort(), catalog.lessons.map(lesson => lesson.id).sort());
  for (const [lesson, steps] of Object.entries(actual)) {
    assert.deepEqual(steps, expected[lesson], lesson);
  }
});

for (const [lessonId, kind] of [['budget-4', 'swipe'], ['payments-1', 'practice']]) {
  test(`назначение задания при сборке ${lessonId} (${kind})`, async () => {
    const catalog = readCatalog();
    const task = catalog.lessons.find(lesson => lesson.id === lessonId).tasks.find(t => t.step === kind);
    task.scenario.purpose = 'lesson';
    assert.deepEqual((await buildFlows(catalog))[lessonId], expected[lessonId]);

    task.scenario.purpose = 'practice_only';
    const steps = structuredClone(expected[lessonId]);
    const items = kind === 'swipe' ? steps.find(step => step.kind === 'swipe').cards : steps;
    const index = items.findIndex(item => item.id === task.id);
    assert.notEqual(index, -1);
    items.splice(index, 1);
    assert.deepEqual((await buildFlows(catalog))[lessonId], steps);
  });
}
