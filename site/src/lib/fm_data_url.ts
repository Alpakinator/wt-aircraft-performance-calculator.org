import { base } from '$app/paths';

// FM files and plane icons are synced from ../data into static/data at build time
// (scripts/sync-data.mjs), so they are served same-origin with the site.
const DATA_BASE = `${base}/data`;

export function getFmJsonUrl(version: string, basePlaneId: string): string {
	return `${DATA_BASE}/fm/fm_${encodeURIComponent(version)}/${encodeURIComponent(basePlaneId)}.json`;
}

export function getPlaneIconUrl(planeId: string): string {
	return `${DATA_BASE}/images/${encodeURIComponent(planeId)}.webp`;
}

/** Even minor versions (e.g. 2.62.x) are dev-server builds. */
export function isDevVersion(version: string): boolean {
	const minor = Number(version.split('.')[1]);
	return Number.isInteger(minor) && minor % 2 === 0;
}

export function versionLabel(version: string): string {
	return isDevVersion(version) ? `${version} (dev)` : version;
}
