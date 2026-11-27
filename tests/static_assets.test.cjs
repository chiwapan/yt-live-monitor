const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'web/live_monitor.html'), 'utf8');
const app = fs.readFileSync(path.join(root, 'web/app.py'), 'utf8');

test('page assets use the explicit Flask asset endpoint', () => {
  assert.match(html, /src="\/assets\/i18n\.js"/);
  assert.match(html, /src="\/assets\/time-align\.js"/);
});

test('Flask serves only the dashboard JavaScript assets from the web directory', () => {
  assert.match(app, /@app\.route\("\/assets\/<path:filename>"\)/);
  assert.match(app, /send_from_directory\(HERE,\s*filename,\s*mimetype="application\/javascript"\)/);
  assert.match(app, /filename not in \{"i18n\.js", "time-align\.js"\}/);
});
