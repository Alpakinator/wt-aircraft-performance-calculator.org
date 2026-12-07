// Copies the generated data in ../data into static/data so it is served
// same-origin with the site. FM JSON is minified, plane icons become WebP.
// Incremental: only files whose source is newer than the output are rewritten,
// and outputs whose source disappeared are removed.
import { readdir, readFile, writeFile, mkdir, stat, rm, copyFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const siteDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dataDir = path.resolve(siteDir, '..', 'data');
const outDir = path.join(siteDir, 'static', 'data');

let sharp = null;
try {
	sharp = (await import('sharp')).default;
} catch {
	console.warn('[sync-data] sharp not available, plane icons are copied as PNG');
}
const iconExt = sharp ? '.webp' : '.png';

async function mtime(file) {
	try {
		return (await stat(file)).mtimeMs;
	} catch {
		return -1;
	}
}

async function* walk(dir) {
	for (const entry of await readdir(dir, { withFileTypes: true })) {
		const full = path.join(dir, entry.name);
		if (entry.isDirectory()) yield* walk(full);
		else yield full;
	}
}

async function pruneStale(dir, keep) {
	if (!existsSync(dir)) return 0;
	let removed = 0;
	for await (const file of walk(dir)) {
		if (!keep.has(file)) {
			await rm(file);
			removed++;
		}
	}
	return removed;
}

async function mapLimit(items, limit, fn) {
	let i = 0;
	const workers = Array.from({ length: limit }, async () => {
		while (i < items.length) await fn(items[i++]);
	});
	await Promise.all(workers);
}

async function syncFm() {
	const src = path.join(dataDir, 'fm');
	const dst = path.join(outDir, 'fm');
	const keep = new Set();
	const jobs = [];
	for await (const file of walk(src)) {
		if (!file.endsWith('.json')) continue;
		const target = path.join(dst, path.relative(src, file));
		keep.add(target);
		jobs.push([file, target]);
	}
	let written = 0;
	await mapLimit(jobs, 32, async ([file, target]) => {
		if ((await mtime(target)) >= (await mtime(file))) return;
		await mkdir(path.dirname(target), { recursive: true });
		await writeFile(target, JSON.stringify(JSON.parse(await readFile(file, 'utf8'))));
		written++;
	});
	const removed = await pruneStale(dst, keep);
	return { total: jobs.length, written, removed };
}

async function syncImages() {
	const src = path.join(dataDir, 'images');
	const dst = path.join(outDir, 'images');
	const keep = new Set();
	const jobs = [];
	for (const name of await readdir(src)) {
		if (!name.endsWith('.png')) continue;
		const target = path.join(dst, name.replace(/\.png$/, iconExt));
		keep.add(target);
		jobs.push([path.join(src, name), target]);
	}
	let written = 0;
	await mkdir(dst, { recursive: true });
	await mapLimit(jobs, 8, async ([file, target]) => {
		if ((await mtime(target)) >= (await mtime(file))) return;
		if (sharp) await sharp(file).webp({ quality: 90, alphaQuality: 100, effort: 6 }).toFile(target);
		else await copyFile(file, target);
		written++;
	});
	const removed = await pruneStale(dst, keep);
	return { total: jobs.length, written, removed };
}

async function syncMeta() {
	const src = path.join(dataDir, 'meta.json');
	const target = path.join(outDir, 'meta.json');
	if (existsSync(src)) {
		await mkdir(outDir, { recursive: true });
		await copyFile(src, target);
	} else if (existsSync(target)) {
		await rm(target);
	}
}

const t0 = performance.now();
const [fm, images] = await Promise.all([syncFm(), syncImages(), syncMeta()]);
console.log(
	`[sync-data] fm: ${fm.written}/${fm.total} written, ${fm.removed} removed; ` +
		`icons: ${images.written}/${images.total} written, ${images.removed} removed ` +
		`(${Math.round(performance.now() - t0)} ms)`
);
