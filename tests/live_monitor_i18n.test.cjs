const test = require('node:test');
const assert = require('node:assert/strict');

function loadI18n(savedLanguage = null) {
  const values = new Map();
  if (savedLanguage) values.set('yt-live-monitor-language', savedLanguage);
  global.localStorage = {
    getItem: key => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, String(value)),
  };
  const modulePath = require.resolve('../web/i18n.js');
  delete require.cache[modulePath];
  return require(modulePath);
}

test('defaults to Thai when no language preference is saved', () => {
  const i18n = loadI18n();
  assert.equal(i18n.getLanguage(), 'th');
  assert.equal(i18n.t('tabOverview'), 'ภาพรวม');
});

test('switches to English and persists the preference', () => {
  const i18n = loadI18n();
  i18n.setLanguage('en');
  assert.equal(i18n.getLanguage(), 'en');
  assert.equal(i18n.t('tabOverview'), 'Overview');
  assert.equal(i18n.t('days', { count: 7 }), '7 days');
  assert.equal(global.localStorage.getItem('yt-live-monitor-language'), 'en');
});

test('restores a saved English preference and interpolates values', () => {
  const i18n = loadI18n('en');
  assert.equal(i18n.getLanguage(), 'en');
  assert.equal(i18n.t('datePrevious'), 'Previous day');
  assert.equal(i18n.t('liveStreamsCount', { count: 3, channels: 2 }), '3 live streams · 2 channels');
});

test('uses the official YouTube handle for English channel labels', () => {
  const i18n = loadI18n();
  i18n.setLanguage('en');
  assert.equal(i18n.channelLabel('ข่าวช่อง8'), '@thaich8news');
});

test('keeps Thai channel names in Thai mode and unknown names unchanged', () => {
  const i18n = loadI18n();
  assert.equal(i18n.channelLabel('ข่าวช่อง8'), 'ข่าวช่อง8');
  i18n.setLanguage('en');
  assert.equal(i18n.channelLabel('Unlisted channel'), 'Unlisted channel');
});

test('ignores unsupported language codes', () => {
  const i18n = loadI18n();
  i18n.setLanguage('xx');
  assert.equal(i18n.getLanguage(), 'th');
});
