const test = require('node:test');
const assert = require('node:assert/strict');
const { alignDatasets } = require('../web/time-align.js');

test('places every series on the same sorted time grid', () => {
  const aligned = alignDatasets([
    { label: 'red', data: [{ x: 0, y: 10 }, { x: 600000, y: 30 }] },
    { label: 'green', data: [{ x: 300000, y: 100 }, { x: 900000, y: 160 }] },
  ]);

  assert.deepEqual(aligned[0].data.map(point => point.x), [0, 300000, 600000, 900000]);
  assert.deepEqual(aligned[1].data.map(point => point.x), [0, 300000, 600000, 900000]);
});

test('keeps measured values and interpolates values at shared timestamps', () => {
  const aligned = alignDatasets([
    { label: 'red', data: [{ x: 0, y: 10 }, { x: 600000, y: 30 }] },
    { label: 'green', data: [{ x: 300000, y: 100 }, { x: 900000, y: 160 }] },
  ]);

  assert.deepEqual(aligned[0].data.map(point => point.y), [10, 20, 30, null]);
  assert.deepEqual(aligned[1].data.map(point => point.y), [null, 100, 130, 160]);
});

test('rounds interpolated viewer counts to whole people', () => {
  const aligned = alignDatasets([
    { label: 'red', data: [{ x: 0, y: 10 }, { x: 600000, y: 11 }] },
    { label: 'green', data: [{ x: 300000, y: 50 }] },
  ]);

  assert.equal(aligned[0].data[1].y, 11);
});

test('does not extrapolate or interpolate across gaps longer than ten minutes', () => {
  const aligned = alignDatasets([
    { label: 'sparse', data: [{ x: 0, y: 10 }, { x: 900000, y: 40 }] },
    { label: 'other', data: [{ x: 300000, y: 20 }, { x: 600000, y: 30 }] },
  ]);

  assert.deepEqual(aligned[0].data.map(point => point.y), [10, null, null, 40]);
});
