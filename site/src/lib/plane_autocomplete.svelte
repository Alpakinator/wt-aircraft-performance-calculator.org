<!-- I know the !important tags are terrible -->

<script lang="ts">
	import image_names from '$data/names/vehicle_image_names.json';
	import Svelecte from 'svelecte';
	import planenames from '$data/names/central-ingame_plane_names_arr.json';
	import planeversions from '$data/names/oldest_same_fm_dict.json';
	import allversions from '$data/names/all_versions_list.json';
	import { Select, Button } from 'bits-ui';
	import CuidaCaretDownOutline from '~icons/cuida/caret-down-outline';
	import AlpaTooltip from '$lib/alpa-popover.svelte';
	import AlpaSelect from '$lib/alpa-select.svelte';
	import { DEFAULT_FUEL_PERCENT } from '$lib/calculator_defaults';
	import { base } from '$app/paths';
	import { getFmJsonUrl, getPlaneIconUrl, shortVersionLabel } from '$lib/fm_data_url';
	import { cacheFetch } from '$lib/cache';

	const planesWithIcons = new Set<string>(image_names.map((name: string) => name.replace(/\.png$/, '')));
	// import type {PlaneData} from './types';
	// export let performance_type: string;

	let {
		chosenplanes = $bindable([]),
		chosenplanes_ingame = $bindable([]),
		fuel_percents = $bindable([]),
		include_boosters = $bindable([]),
		plane_versions = $bindable([]),
		vs_mode = $bindable(false),
		performance_type = $bindable(),
		colour_set = []
	} = $props();

	const MAX_PLANES = 20;

	// Developer test/tutorial entries from the datamine are not real planes.
	const HIDDEN_PLANE = /(^|_)(test|tutorial)(_|$)|^dummy_plane$/;

	type PlaneEntry = { id: string; name: string; nogap: string };

	/** Hide test planes and tell planes with identical in-game names apart. */
	function preparePlaneList(list: PlaneEntry[]): PlaneEntry[] {
		const visible = list.filter((plane) => !HIDDEN_PLANE.test(plane.id));
		const nameCounts = new Map<string, number>();
		for (const plane of visible) nameCounts.set(plane.name, (nameCounts.get(plane.name) ?? 0) + 1);
		return visible.map((plane) =>
			(nameCounts.get(plane.name) ?? 0) > 1 ? { ...plane, name: `${plane.name} (${plane.id})` } : plane
		);
	}

	const powerPlanes = preparePlaneList([...planenames.piston, ...planenames.turboprop]);
	const thrustPlanes = preparePlaneList(planenames.jet);

	let filtered_planes = $derived(
		performance_type === 'power/weight' || performance_type === 'power'
			? powerPlanes
			: performance_type === 'thrust' || performance_type === 'thrust/weight'
				? thrustPlanes
				: []
	);

	/**
	 * Apply a new selection from the search box. Svelecte moves duplicates
	 * ("id:2", which aren't options) to the end and knows nothing about the
	 * per-plane settings, so keep the existing order and carry each plane's
	 * fuel, booster and version settings along with it.
	 */
	function applySelection(next: string[] | null | undefined) {
		const nextIds = (next ?? []).slice(0, vs_mode ? 2 : MAX_PLANES);
		const nextSet = new Set(nextIds);
		const kept = chosenplanes.filter((id) => nextSet.has(id));
		const added = nextIds.filter((id) => !chosenplanes.includes(id));
		const ordered = [...kept, ...added];
		if (ordered.length === chosenplanes.length && ordered.every((id, i) => id === chosenplanes[i])) {
			return;
		}
		const oldIndex = new Map(chosenplanes.map((id, i) => [id, i]));
		const carry = <T,>(values: T[]) =>
			ordered.map((id) => {
				const i = oldIndex.get(id);
				return i === undefined ? undefined : values[i];
			}) as T[];
		fuel_percents = carry(fuel_percents);
		include_boosters = carry(include_boosters);
		plane_versions = carry(plane_versions);
		for (const id of chosenplanes) {
			if (!nextSet.has(id)) {
				planeVersionBySelectionId.delete(id);
				boosterMetaBySelectionId.delete(id);
			}
		}
		chosenplanes = ordered;
	}

	function toggleVsMode() {
		if (!vs_mode && chosenplanes.length > 2) {
			// Trim first: the search box rejects (and clears) a value longer than its new max.
			chosenplanes = chosenplanes.slice(0, 2);
			fuel_percents = fuel_percents.slice(0, 2);
			include_boosters = include_boosters.slice(0, 2);
			plane_versions = plane_versions.slice(0, 2);
		}
		vs_mode = !vs_mode;
	}

	let planeVersionBySelectionId = new Map<string, string>();
	let boosterMetaBySelectionId = $state(
		new Map<string, { hasBooster: boolean; defaultInclude: boolean }>()
	);
	let boosterMetaByFmKey = new Map<string, { hasBooster: boolean; defaultInclude: boolean }>();
	let selectionCompatibilityNotice = $state('');
	let clearSelectionCompatibilityNoticeTimeout: number | undefined;

	function showSelectionCompatibilityNotice(removedCount: number) {
		selectionCompatibilityNotice = `Removed ${removedCount} incompatible plane${removedCount === 1 ? '' : 's'} for selected graph type.`;

		if (clearSelectionCompatibilityNoticeTimeout) {
			clearTimeout(clearSelectionCompatibilityNoticeTimeout);
		}

		clearSelectionCompatibilityNoticeTimeout = window.setTimeout(() => {
			selectionCompatibilityNotice = '';
		}, 3500);
	}

	function extractBoosterMetaFromFm(fm: any): { hasBooster: boolean; defaultInclude: boolean } {
		if (!fm || typeof fm !== 'object') {
			return { hasBooster: false, defaultInclude: false };
		}

		const hasEngineTypeSchema = Object.keys(fm).some((key) => /^EngineType\d+$/.test(key));
		const engineKeys = Object.keys(fm).filter((key) =>
			hasEngineTypeSchema ? /^EngineType\d+$/.test(key) : /^Engine\d+$/.test(key)
		);
		let hasBooster = false;
		let hasIntegratedBooster = false;

		for (const engineKey of engineKeys) {
			const engineObj = fm[engineKey];
			if (
				engineObj?.Booster === true &&
				engineObj?.Main?.Type === 'Rocket'
			) {
				hasBooster = true;
				if (engineObj?.External !== true) {
					hasIntegratedBooster = true;
				}
			}
		}

		return {
			hasBooster,
			defaultInclude: hasIntegratedBooster
		};
	}

	async function getBoosterMetaForSelection(
		planeId: string,
		selectedVersion: string
	): Promise<{ hasBooster: boolean; defaultInclude: boolean }> {
		const baseId = planeId.split(':')[0];
		const cacheKey = `${selectedVersion}_${baseId}`;

		if (boosterMetaByFmKey.has(cacheKey)) {
			return boosterMetaByFmKey.get(cacheKey)!;
		}

		try {
			// Same cache key as graphs.ts, so the FM file is fetched once and reused for the graph.
			const fm = await cacheFetch<any>(cacheKey, () => fetch(getFmJsonUrl(selectedVersion, baseId)));
			const parsedMeta = extractBoosterMetaFromFm(fm);
			boosterMetaByFmKey.set(cacheKey, parsedMeta);
			return parsedMeta;
		} catch {
			const fallbackMeta = { hasBooster: false, defaultInclude: false };
			boosterMetaByFmKey.set(cacheKey, fallbackMeta);
			return fallbackMeta;
		}
	}

	function getNextDuplicateSuffix(baseId) {
		let maxSuffix = 1;
		for (const planeId of chosenplanes) {
			const [currentBaseId, suffix] = planeId.split(':');
			if (currentBaseId !== baseId) continue;
			if (!suffix) {
				maxSuffix = Math.max(maxSuffix, 1);
				continue;
			}
			const parsedSuffix = Number(suffix);
			if (Number.isFinite(parsedSuffix)) {
				maxSuffix = Math.max(maxSuffix, parsedSuffix);
			}
		}
		return maxSuffix + 1;
	}

	const giveDisplayNamesFromPlaneCodes = (planes) => {
		return planes.map((planeId) => {
			const [baseId, suffix] = planeId.split(':');
			const matchingPlane = filtered_planes.find((plane) => plane.id === baseId);
			const baseName = matchingPlane ? matchingPlane.name : '';
			return suffix ? `${baseName} (${suffix})` : baseName;
		});
	};

	function getVersionOptionsForSelection(planeId: string) {
		const baseId = planeId.split(':')[0];
		const versions = planeversions[baseId] ?? [allversions[0]];
		return generateVersionOptions(versions);
	}

	function getDefaultVersionForSelection(planeId: string): string {
		return getVersionOptionsForSelection(planeId)[0]?.value ?? allversions[0];
	}

	function normalizeVersionForSelection(planeId: string, versionCandidate?: string): string {
		const versionOptions = getVersionOptionsForSelection(planeId);
		if (versionCandidate && versionOptions.some((option) => option.value === versionCandidate)) {
			return versionCandidate;
		}
		return versionOptions[0]?.value ?? allversions[0];
	}

	$effect(() => {
		const validBaseIds = new Set(filtered_planes.map((plane) => plane.id));
		const keptIndices: number[] = [];
		const removedSelectionIds: string[] = [];

		chosenplanes.forEach((selectionId, index) => {
			const baseId = selectionId.split(':')[0];
			if (validBaseIds.has(baseId)) {
				keptIndices.push(index);
			} else {
				removedSelectionIds.push(selectionId);
			}
		});

		if (removedSelectionIds.length === 0) {
			return;
		}

		removedSelectionIds.forEach((selectionId) => {
			planeVersionBySelectionId.delete(selectionId);
			boosterMetaBySelectionId.delete(selectionId);
		});

		chosenplanes = keptIndices.map((index) => chosenplanes[index]);
		fuel_percents = keptIndices.map((index) => fuel_percents[index]);
		include_boosters = keptIndices.map((index) => include_boosters[index]);
		plane_versions = keptIndices.map((index) => plane_versions[index]);

		showSelectionCompatibilityNotice(removedSelectionIds.length);
	});

	$effect(() => {
		if (vs_mode && chosenplanes.length > 2) {
			chosenplanes = chosenplanes.slice(0, 2);
			fuel_percents = fuel_percents.slice(0, 2);
			include_boosters = include_boosters.slice(0, 2);
			plane_versions = plane_versions.slice(0, 2);
		}

		chosenplanes_ingame = giveDisplayNamesFromPlaneCodes(chosenplanes);

		const nextFuelPercents = chosenplanes.map((_, index) => {
			// null = the field is being edited and is empty right now; leave it alone
			if (fuel_percents[index] === null) return null;
			const rawFuel = Number(fuel_percents[index]);
			if (!Number.isFinite(rawFuel)) {
				return DEFAULT_FUEL_PERCENT;
			}

			return Math.min(Math.max(rawFuel, 0), 100);
		});

		const fuelChanged =
			fuel_percents.length !== nextFuelPercents.length ||
			nextFuelPercents.some((fuelValue, index) => fuel_percents[index] !== fuelValue);

		if (fuelChanged) {
			fuel_percents = nextFuelPercents;
		}

		const nextIncludeBoosters = chosenplanes.map((planeId, index) => {
			const currentValue = include_boosters[index];
			if (typeof currentValue === 'boolean') {
				return currentValue;
			}

			const meta = boosterMetaBySelectionId.get(planeId);
			return meta?.defaultInclude ?? false;
		});

		const boostersChanged =
			include_boosters.length !== nextIncludeBoosters.length ||
			nextIncludeBoosters.some((value, index) => include_boosters[index] !== value);

		if (boostersChanged) {
			include_boosters = nextIncludeBoosters;
		}

		const nextPlaneVersions = chosenplanes.map((planeId, index) => {
			const rememberedVersion = planeVersionBySelectionId.get(planeId);
			const indexedVersion = plane_versions[index];
			const normalizedVersion = normalizeVersionForSelection(
				planeId,
				rememberedVersion ?? indexedVersion
			);
			planeVersionBySelectionId.set(planeId, normalizedVersion);
			return normalizedVersion;
		});

		for (const selectionId of [...planeVersionBySelectionId.keys()]) {
			if (!chosenplanes.includes(selectionId)) {
				planeVersionBySelectionId.delete(selectionId);
			}
		}

		const versionsChanged =
			plane_versions.length !== nextPlaneVersions.length ||
			nextPlaneVersions.some((version, index) => plane_versions[index] !== version);

		if (versionsChanged) {
			plane_versions = nextPlaneVersions;
		}
	});

	$effect(() => {
		let cancelled = false;

		const requestData = chosenplanes.map((planeId, index) => {
			const selectedVersion =
				normalizeVersionForSelection(
					planeId,
					planeVersionBySelectionId.get(planeId) ?? plane_versions[index]
				) ?? allversions[0];
			return { planeId, selectedVersion };
		});

		(async () => {
			const resolved = await Promise.all(
				requestData.map(async ({ planeId, selectedVersion }) => {
					const meta = await getBoosterMetaForSelection(planeId, selectedVersion);
					return { planeId, meta };
				})
			);

			if (cancelled) {
				return;
			}

			const nextMetaMap = new Map<string, { hasBooster: boolean; defaultInclude: boolean }>();
			resolved.forEach(({ planeId, meta }) => {
				nextMetaMap.set(planeId, meta);
			});
			boosterMetaBySelectionId = nextMetaMap;

			const nextIncludeBoosters = chosenplanes.map((planeId, index) => {
				const currentValue = include_boosters[index];
				if (typeof currentValue === 'boolean') {
					return currentValue;
				}

				return nextMetaMap.get(planeId)?.defaultInclude ?? false;
			});

			const boostersChanged =
				include_boosters.length !== nextIncludeBoosters.length ||
				nextIncludeBoosters.some((value, index) => include_boosters[index] !== value);

			if (boostersChanged) {
				include_boosters = nextIncludeBoosters;
			}
		})();

		return () => {
			cancelled = true;
		};
	});

	// $effect(() => {

	// });

	function getPlaneColour(index) {
		if (!Array.isArray(colour_set) || colour_set.length === 0) {
			return 'transparent';
		}
		return colour_set[index % colour_set.length];
	}

	function makeIngameIcon(plane, selectionSectionOrTraceColor: boolean | string = false) {
		const traceColor =
			typeof selectionSectionOrTraceColor === 'string'
				? selectionSectionOrTraceColor
				: 'transparent';
		var optionText = plane.name;

		if (
			[
				'p-63a-10',
				'p-63a-10_ussr',
				'p-63a-5',
				'p-63a-5_ussr',
				'p-63c-5',
				'p-63c-5_france',
				'p-63c-5_kingcobra_animal_version',
				'p-63c-5_ussr',
				'tu-1'
			].includes(plane.id)
		) {
			optionText = plane.name + ' INACCURATE!';
		}
		// var backgrimageUrl = "images/item_own_2.png";

		const unknownPlaneUrl = `${base}/images/unknown_plane.png`;
		const planeimageUrl = planesWithIcons.has(plane.id) ? getPlaneIconUrl(plane.id) : unknownPlaneUrl;
		const altText = String(optionText).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
		// Create WT icon for each plane
		var wt_comp_icon =
			'<div class="WT_icon" style = "position: relative; grid-column: 1 / span 4; grid-row: 1 / span 2; background-color: rgba(47, 62, 73, 1); width: 100%; aspect-ratio: 3.1; border-left: 0.2rem solid ' +
			traceColor +
			';"/>' +
			'<img style ="position: absolute; bottom: 0%; left: 3%; height: 90%; width: auto;" src="' +
			planeimageUrl +
			'" class="plane_image_WT_icon" loading="lazy" decoding="async" onerror="this.onerror=null;this.src=\'' +
			unknownPlaneUrl +
			'\'" alt="' +
			altText +
			'"/>' +
			'<span style ="position: absolute; text-align: right; top: 2%; right: 3%; width: 75%; height: 80%; white-space: break-spaces; color: rgb(205, 215, 225); font-weight: 450; font-size:0.91rem; font-family: inherit;" class="overlay_text_WT_icon" >' +
			optionText +
			'</span>' +
			'</div>';

		return wt_comp_icon;
	}

	/** @typedef {object} SearchProps
	 *  @property {boolean} [wordsOnly]
	 */

	// Define the props object with the desired property values
	// const searchProps = {
	// 	wordsOnly: true,
	// 	allowEditing: true
	// };
	const searchProps = {
		fields: ['id', 'name', 'nogap'],
		wordsOnly: false // Allow partial word matches
		// conjunction: "and",
	};

	function removePlane(index) {
		planeVersionBySelectionId.delete(chosenplanes[index]);
		boosterMetaBySelectionId.delete(chosenplanes[index]);
		chosenplanes = chosenplanes.filter((_, i) => i !== index);
		fuel_percents = fuel_percents.filter((_, i) => i !== index);
		include_boosters = include_boosters.filter((_, i) => i !== index);
		plane_versions = plane_versions.filter((_, i) => i !== index);
	}

	function duplicatePlane(index) {
		if (chosenplanes.length >= (vs_mode ? 2 : MAX_PLANES)) {
			return;
		}

		const planeToDuplicate = chosenplanes[index];
		const fuelToDuplicate = fuel_percents[index];
		const boosterToDuplicate = include_boosters[index];
		const versionToDuplicate = normalizeVersionForSelection(
			planeToDuplicate,
			planeVersionBySelectionId.get(planeToDuplicate) ?? plane_versions[index]
		);

		// Get the base ID of the plane (without suffix)
		const baseId = planeToDuplicate.split(':')[0];

		// Always pick the next free numeric suffix based on current selection state
		const nextSuffix = getNextDuplicateSuffix(baseId);
		const newPlaneId = `${baseId}:${nextSuffix}`;

		// Find the last index of the exact base plane (not substring matches)
		let insertIndex = index;
		for (let i = 0; i < chosenplanes.length; i++) {
			const currentPlane = chosenplanes[i];
			const currentBaseId = currentPlane.split(':')[0];
			if (currentBaseId === baseId) {
				insertIndex = i;
			}
		}

		// Insert the new plane after the last found position
		chosenplanes = [
			...chosenplanes.slice(0, insertIndex + 1),
			newPlaneId,
			...chosenplanes.slice(insertIndex + 1)
		];

		fuel_percents = [
			...fuel_percents.slice(0, insertIndex + 1),
			fuelToDuplicate,
			...fuel_percents.slice(insertIndex + 1)
		];

		include_boosters = [
			...include_boosters.slice(0, insertIndex + 1),
			typeof boosterToDuplicate === 'boolean' ? boosterToDuplicate : false,
			...include_boosters.slice(insertIndex + 1)
		];

		plane_versions = [
			...plane_versions.slice(0, insertIndex + 1),
			versionToDuplicate,
			...plane_versions.slice(insertIndex + 1)
		];

		planeVersionBySelectionId.set(newPlaneId, versionToDuplicate);
	}

	function generateVersionOptions(planeFmVersions) {
		const sortedAllVersions = [...allversions].sort((a, b) =>
			b.localeCompare(a, undefined, { numeric: true })
		);
		const sortedFmVersions = [...planeFmVersions].sort((a, b) =>
			b.localeCompare(a, undefined, { numeric: true })
		);
		const span = (from: string, to: string) =>
			from === to ? shortVersionLabel(from) : `${shortVersionLabel(from)} – ${shortVersionLabel(to)}`;

		// Each FM version is valid from its own patch until the patch before the next change.
		return sortedFmVersions.map((version, index) => {
			const until =
				index === 0
					? sortedAllVersions[0]
					: sortedAllVersions[sortedAllVersions.indexOf(sortedFmVersions[index - 1]) + 1];
			return {
				value: version,
				label: `v${sortedFmVersions.length - index}: ${span(version, until ?? version)}`
			};
		});
	}
</script>

<grid-item class="autocomplete_panel">
	<grid-item></grid-item>
	<label id="autocomplete_title">
		Planes:
		<span id="plane_mode_hint">
			<span>power - no jets,</span>
			<span>thrust - no props</span>
		</span>
		<button
			type="button"
			id="vs_button"
			data-state={vs_mode ? 'checked' : 'unchecked'}
			onclick={toggleVsMode}
			title="VS mode: compare first plane minus second plane"
		>
			VS
		</button>
		<div id="plane_autocomplete">
			<Svelecte
				class="plane-names"
				valueField="id"
				labelField="name"
				multiple
				renderer={makeIngameIcon}
				options={filtered_planes}
				placeholder="Search by typing"
				resetOnSelect={false}
				max={vs_mode ? 2 : MAX_PLANES}
				keepSelectionInList={false}
				strictMode={false}
				deselectMode="native"
				searchable
				collapseSelection="always"
				{searchProps}
				bind:value={() => chosenplanes, applySelection}
			></Svelecte>
		</div>
	</label>
	{#if selectionCompatibilityNotice}
		<div id="plane_compatibility_notice">{selectionCompatibilityNotice}</div>
	{/if}

	{#each chosenplanes as plane, index (`${plane}-${index}`)}
		<grid-plane class="plane_bar">
			{@html makeIngameIcon(
				{ id: plane.split(':')[0], name: chosenplanes_ingame[index] },
				getPlaneColour(index)
			)}
			{#if performance_type === 'power/weight' || performance_type === 'thrust/weight'}
				<label id="fuel-percent">
					<input
						class="input-field"
						type="number"
						style="width: 3ch"
						bind:value={fuel_percents[index]}
						min="0"
						max="100"
						defaultValue={String(DEFAULT_FUEL_PERCENT)}
						onchange={(e) => {
							const target = e.target as HTMLInputElement | null;
							if (target) {
								fuel_percents[index] =
									target.value === ''
										? DEFAULT_FUEL_PERCENT
										: Math.min(Math.max(Number(target.value), 0), 100);
							}
						}}
					/>
					% fuel
				</label>
			{/if}
			{#if (performance_type === 'thrust' || performance_type === 'thrust/weight') &&
				(boosterMetaBySelectionId.get(plane)?.hasBooster ?? false)}
				<label id="booster-toggle">
					<input
						type="checkbox"
						checked={include_boosters[index] ?? false}
						onchange={(e) => {
							const target = e.target as HTMLInputElement | null;
							if (!target) return;

							include_boosters = include_boosters.map((value, includeIndex) =>
								includeIndex === index ? target.checked : (value ?? false)
							);
						}}
					/>
					include boosters
				</label>
			{/if}
			<label id="version-select">
				ver:&nbsp;
				<AlpaSelect
					value={plane_versions[index] || getDefaultVersionForSelection(plane)}
					onValueChange={(value) => {
						const nextVersion = normalizeVersionForSelection(plane, value ?? allversions[0]);
						planeVersionBySelectionId.set(plane, nextVersion);
						plane_versions = plane_versions.map((version, versionIndex) =>
							versionIndex === index ? nextVersion : version
						);
					}}
					options={getVersionOptionsForSelection(plane)}
					style="width: 15rem"
					aria-label="game version"
				/>
				{#if index === 0}
					<AlpaTooltip>
						Flight model versions of this plane, newest first. Each game version is the newest
						build of that major patch; "dev" means the dev server.<br />
						Flight models almost always change only between major patches, not during them.<br />
						So "v4: 2.35 – 2.39" means this flight model came in patch 2.35, stayed the same
						through 2.37 and 2.39, and was changed in 2.41.
					</AlpaTooltip>
				{/if}
			</label>

			<button class="remove-btn" onclick={() => removePlane(index)}>×</button>
			{#if !plane.includes(':')}
				<button class="add-btn" onclick={() => duplicatePlane(index)}>+</button>
			{/if}
		</grid-plane>
	{/each}
</grid-item>

<style>
	.autocomplete_panel {
		overflow: visible;
		margin-top: 0.2rem;
		display: grid;
		grid-template-columns: repeat(8, 1fr);
		grid-template-rows: min-content;
		--sv-dropdown-offset: 0.1rem 0;
	}

	#autocomplete_title {
		background-color: rgb(30, 38, 46);
		display: flex;
		align-items: center;
		gap: 0;
		grid-column: 1 / span 8;
		grid-row: 2;
		align-self: start;
		border-bottom: 0.2rem solid rgb(13, 17, 22);
	}

	#plane_mode_hint {
		font-size: 0.78rem;
		color: rgb(174, 177, 184);
		margin-left: 0.5rem;
		display: flex;
		flex-direction: column;
		line-height: 1.05;
		flex-shrink: 0;
	}

	#plane_mode_hint > span {
		display: block;
		white-space: nowrap;
	}

	#plane_compatibility_notice {
		grid-column: 1 / span 8;
		font-size: 0.82rem;
		padding: 0.2rem 0.5rem;
		color: rgb(255, 210, 137);
		background-color: rgba(30, 38, 46, 0.9);
		border-bottom: 0.1rem solid rgba(255, 210, 137, 0.35);
	}

	#vs_button {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		margin-left: auto;
		margin-right: 0;
		width: 2rem;
		height: 100%;
		align-self: stretch;
		margin-right: 0.2rem;
		background-color: rgb(30, 38, 46);
		color: rgb(205, 215, 225);
		overflow: hidden;
		line-height: normal;
	}

	#vs_button[data-state='checked'] {
		background-color: rgba(0, 111, 161, 1);
	}

	#plane_autocomplete {
		margin-left: 0;
		align-self: right;
		width: 51%;
	}

	.plane_bar {
		border-bottom: 0.5rem solid rgb(13, 17, 22);
		display: grid;
		grid-template-columns: subgrid;
		grid-template-rows: 1fr 1fr minmax(1.4rem, auto);
		grid-gap: 0.08rem;
		position: relative;
		width: 100%;
		/* background-color: rgb(30, 38, 46); */
		text-align: center;
		grid-column: 1 / -1;
	}

	#fuel-percent {
		display: flex;
		align-items: center;
		grid-column: 5 / span 2;
		grid-row: 1;
		background-color: rgb(30, 38, 46);
	}

	#booster-toggle {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.25rem;
		grid-column: 7 / span 2;
		grid-row: 1;
		background-color: rgb(30, 38, 46);
		font-size: 85%;
	}

	.remove-btn,
	.add-btn {
		grid-row: 3;
		color: rgba(255, 255, 255, 0.8);
		display: flex;
		align-items: center;
		justify-content: center;
	}
	.remove-btn {
		grid-column: 1;
		background-color: rgba(255, 0, 0, 0.4);
	}
	.add-btn {
		grid-column: 2;
		background-color: rgba(0, 111, 161, 0.6);
	}
	.remove-btn:hover {
		background-color: rgba(255, 0, 0, 0.7);
	}
	.add-btn:hover {
		background-color: rgba(0, 111, 161, 1);
	}

	:global(#version-select) {
		white-space: nowrap;
		min-width: 0;
		font-size: 85%;
		background-color: rgb(30, 38, 46);
		grid-column: 3 / span 6;
		grid-row: 3;
	}
	:global(#version-select-dropdown) {
		font-size: 85%;
	}

	:global(.svelecte.plane-names .sv-control--selection.has-items span:not([class]):not([id])) {
    display: none;
	}
	:global(.svelecte.plane-names .sv-buttons) {
		margin-left: auto;
		justify-content: flex-end;
	}

	.input-field,
	:global(.sv-item--content) {
		outline: 0.1rem solid transparent;
		transition: outline-color 0.2s;
		width: 100%;
	}
	:global(.svelecte.plane-names .sv-input--sizer),
	:global(.svelecte.plane-names .sv-input--text) {
		text-align: left;
	}

	:global(.sv-item--content),
	:global([data-placeholder]:not([data-value])),
	:global(.sv-input--sizer) {
		font-size: 90%;
		color: rgb(174, 177, 184);
	}

	:global(.sv-item--content:hover),
	:global(.sv-control.s-vSkvoVfekCDZ:hover),
	/* :global(.sv-input--sizer.s-vSkvoVfekCDZ:hover), */
	:global(.svelecte.plane-names.s-vSkvoVfekCDZ.is-valid.is-tainted.is-focused), 
	:global(.svelecte.plane-names.s-vSkvoVfekCDZ.is-valid.is-tainted:hover), 
	:global(.sv-item--wrap.in-dropdown.s-vSkvoVfekCDZ.sv-dd-item-active) {
		outline: 0.1rem solid rgba(13, 136, 9, 1);
		cursor: pointer;
	}
	:global(.sv-item--wrap.in-selection.is-multi) {
		padding: 0;
	}

	:global(.svelecte.plane-names .sv-buttons) {
		display: flex !important;
	}
	:global(.sv-item--wrap) {
		margin: 0.2rem 0.3rem 0rem 0.25rem !important;
	}
	:global(.sv-dropdown-scroll.s-vSkvoVfekCDZ.s-vSkvoVfekCDZ.s-vSkvoVfekCDZ) {
		padding: 0 !important;
	}
	:global(.sv-input--text) {
		color: rgb(174, 177, 184);
	}

	input::-webkit-outer-spin-button,
	input::-webkit-inner-spin-button {
		/* display: none; <- Crashes Chrome on hover */
		-webkit-appearance: none;
	}

	/* .colour_plane{
		width: 100%;
		background-color: rgb(30, 38, 46);
		text-align: center;
		grid-column: 2;
	} */
	/* :global(.sv-control.s-vSkvoVfekCDZ){
		max-height: 3rem;
	} */

	/* :global(.sv-item--container) {
		order: 1;
		display: none !important; 1frportant;
		padding: 0.2rem 0.2rem !important;
		margin: 0.2rem !important;
	} */

	/* :global(.sv-control--selection.s-vSkvoVfekCDZ.s-vSkvoVfekCDZ.s-vSkvoVfekCDZ) {
		gap: 0 !important;
	} */

	/* :global(.sv-input--sizer.s-vSkvoVfekCDZ) {
		position: relative !important;
		padding: 0.35rem;
	} */
	/* :global(.sv_dropdown.s-vSkvoVfekCDZ) {
		position: absolute;
		left: 11.7rem;
	} */

	@media (max-width: 900px) and (hover: none) and (pointer: coarse) {
		.autocomplete_panel {
			grid-template-columns: 1fr;
		}

		:global(.svelecte.plane-names .sv_dropdown) {
			top: calc(100% + 0.1rem) !important;
			bottom: auto !important;
		}

		#autocomplete_title {
			grid-column: 1;
			padding-left: 0.3rem;
			padding-right: 0.3rem;
		}

		#plane_mode_hint {
			font-size: 0.72rem;
			margin-left: 0.35rem;
		}

		#plane_autocomplete {
			width: 50%;
		}

		.plane_bar {
			grid-template-columns: repeat(8, 1fr);
			grid-template-rows: 1fr 1fr minmax(1.4rem, auto);
		}

		#fuel-percent {
			grid-column: 5 / span 2;
			justify-content: center;
		}

		#booster-toggle {
			grid-column: 7 / span 2;
			justify-content: center;
		}

		:global(#version-select) {
			grid-column: 3 / span 6;
			padding-left: 0;
			padding-right: 0;
		}

		.remove-btn {
			grid-column: 1;
		}

		.add-btn {
			grid-column: 2;
		}
	}
</style>
