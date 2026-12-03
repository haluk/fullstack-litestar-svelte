// One-off setup, run (and then deleted) by a Copier task right after the project is generated:
//   bun scripts/init-locales.mjs en,de
// - creates messages/<locale>.json for every listed locale that has no file yet, as a copy of
//   en.json (translate those copies; until then the locale shows English)
// - removes the shipped en.json / de.json when their locale is not listed
import { existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const dir = new URL('../messages/', import.meta.url).pathname;
const locales = (process.argv[2] ?? '').split(',').filter(Boolean);
const path = (locale) => join(dir, `${locale}.json`);

// en.json may already be gone when this runs again on `copier update`; any listed file will do
const template = [path('en'), ...locales.map(path)].find((file) => existsSync(file));
if (template) {
	const source = readFileSync(template, 'utf8');
	for (const locale of locales) {
		if (!existsSync(path(locale))) writeFileSync(path(locale), source);
	}
}
for (const shipped of ['en', 'de']) {
	if (!locales.includes(shipped)) rmSync(path(shipped), { force: true });
}
