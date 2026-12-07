<script lang="ts">
	import Plane_autocomplete from '$lib/plane_autocomplete.svelte';
	import { makeGraphFromForm } from './graphs.js';
	import { updated } from '$app/state';

	import { flyAndScale } from '$lib/transitions';
	import CuidaCaretDownOutline from '~icons/cuida/caret-down-outline';
	import AlpaPopover from '$lib/alpa-popover.svelte';
	import AlpaSelect from '$lib/alpa-select.svelte';
	import { Checkbox, Switch, Slider } from 'bits-ui';

	// import MaterialSymbolsLightSync from '~icons/material-symbols-light/update';
	// import MaterialSymbolsLightSyncDisabled from '~icons/material-symbols-light/update-disabled';
	// import MaterialSymbolsLightSyncDisabled from '~icons/material-symbols/sync-disabled';
	// import MaterialSymbolsLightSync from '~icons/material-symbols/sync'
	import MaterialSymbolsLightSyncDisabled from '~icons/material-symbols-light/sync-disabled';
	import MaterialSymbolsLightSync from '~icons/material-symbols-light/sync';
	import RiFullscreenLine from '~icons/ri/fullscreen-line';
	import RiFullscreenExitLine from '~icons/ri/fullscreen-exit-line';

	let performance_type = $state('thrust/weight');
	let graph_d = $state('2D');
	let autoscale = $state(true);
	let lowest_resp_var = $state(0);
	let highest_resp_var = $state(0);
	let power_unit = $state('hp');
	let thrust_unit = $state('kgf');
	let weight_unit = $state('kg');
	let power_modes = $state(['WEP']);
	let speed_type = $state('IAS');
	let speed = $state(700);
	let prev_performance_type = 'thrust/weight';
	let latestAutoAxisMin = $state(0);
	let latestAutoAxisMax = $state(0);
	let stupid = $state([0, 1, 5, 10]);
	let speed_unit = $state('km/h');
	let max_alt = $state(10000);
	let alt_unit = $state('m');
	let air_temp = $state(15);
	let air_temp_unit = $state('°C');
	let axis_layout = $state(false);
	let vs_mode = $state(false);
	let chosenplanes = $state(['mig-19s', 'lightning_f6']);
	let chosenplanes_ingame = $state([]);
	let fuel_percents = $state([]);
	let include_boosters = $state([]);
	let plane_versions = $state([]);
	// --bg-col from app.html; read at runtime in the browser, static fallback during prerender.
	let bg_col =
		typeof document === 'undefined'
			? 'rgb(13, 17, 22)'
			: getComputedStyle(document.body).getPropertyValue('--bg-col');

	// let colour_set = [
	// 	'#E41A1C',
	// 	'#006fa1',
	// 	'#4DAF4A',
	// 	'#984EA3',
	// 	'#E6CF1A',
	// 	'#FF5A00',
	// 	'#A65628',
	// 	'#2EACD4',
	// 	'#999999',
	// 	'#1B9E77',
	// 	'#D95F02',
	// 	'#7570B3',
	// 	'#E7298A',
	// 	'#82C935',
	// 	'#E6AB02',
	// 	'#A6761D',
	// 	'#379100',
	// 	'#FE5ACE',
	// 	'#FF0064'
	// ];

	let colour_set = [
		'rgba(228, 26, 28, 1)',
		'rgba(0, 111, 161, 1)',
		'rgba(77, 175, 74, 1)',
		'rgba(152, 78, 163, 1)',
		'rgba(230, 207, 26, 1)',
		'rgba(255, 90, 0, 1)',
		'rgba(166, 86, 40, 1)',
		'rgba(46, 172, 212, 1)',
		'rgba(153, 153, 153, 1)',
		'rgba(27, 158, 119, 1)',
		'rgba(217, 95, 2, 1)',
		'rgba(117, 112, 179, 1)',
		'rgba(231, 41, 138, 1)',
		'rgba(130, 201, 53, 1)',
		'rgba(230, 171, 2, 1)',
		'rgba(166, 118, 29, 1)',
		'rgba(55, 145, 0, 1)',
		'rgba(254, 90, 206, 1)',
		'rgba(255, 0, 100, 1)',
		'rgba(240, 240, 240, 1)'
	];

	let isGraphVisible = $state(true);
	let auto_calculation = $state(true);
	let fullscreen_graph = $state(false);
	let isActuallyFullscreen = $state(false);

	let performances = [
		{ value: 'power', label: `💥Power` },
		{ value: 'power/weight', label: '💥Power / ⚖️Weight' },
		{ value: 'thrust', label: `⬅️Thrust` },
		{ value: 'thrust/weight', label: '⬅️Thrust / ⚖️Weight' }
	];
	// let graph_ds = ['2D', '3D(WiP)'];

	let power_modes_list = [
		['WEP', 'War Emergency Power. 110% throttle in WT'],
		['military', '100% throttle in WT']
	];

	let speed_types = ['IAS', 'TAS'];

	let power_units = ['hp', 'kW', 'kcal/s'];
	let thrust_units = ['kgf', 'N', 'lbf', '🐎⬅️'];

	let weight_units = ['kg', 'lb', 'oz', '🐎⚖️'];

	let speed_units = ['km/h', 'm/s', 'kt', 'mph', '🐎💨'];

	let air_temp_units = ['°C', '°F', '°K', '🐎🌡️'];

	let alt_units = ['m', 'ft', 'mile', 'yard', '🐎⬆️'];

	// $inspect({chosenplanes, chosenplanes_ingame, fuel_percents, plane_versions});

	function getSpeedLimitMax(unit) {
		const speedLimitKph =
			performance_type === 'thrust' || performance_type === 'thrust/weight' ? 2000 : 1000;
		const unitToKph = {
			'km/h': 1,
			'm/s': 3.6,
			kt: 1.852,
			mph: 1.609344,
			'🐎💨': 40
		};

		if (!(unit in unitToKph)) {
			return speedLimitKph;
		}

		return Number((speedLimitKph / unitToKph[unit]).toFixed(1));
	}

	function validateSpeed(speed, unit) {
		const max = getSpeedLimitMax(unit);
		return Math.min(Math.max(speed, 0), max);
	}

	$effect(() => {
		if (!isNumber(speed)) return; // empty while typing; restored on change
		const clampedSpeed = validateSpeed(speed, speed_unit);
		if (clampedSpeed !== speed) {
			speed = clampedSpeed;
		}
	});

	const speedUnitToKph: Record<string, number> = {
		'km/h': 1,
		'm/s': 3.6,
		kt: 1.852,
		mph: 1.609344,
		'🐎💨': 40
	};

	$effect(() => {
		const current = performance_type;
		if (current !== prev_performance_type) {
			const oldDefault = prev_performance_type === 'thrust' || prev_performance_type === 'thrust/weight' ? 700 : 300;
			const newDefault = current === 'thrust' || current === 'thrust/weight' ? 700 : 300;
			const toKph = speedUnitToKph[speed_unit] ?? 1;
			if (Math.abs(speed * toKph - oldDefault) < 0.5) {
				speed = Number((newDefault / toKph).toFixed(1));
			}
			prev_performance_type = current;
		}
	});

	const altitudeLimits = {
		m: { min: 1, max: 20000 },
		ft: { min: 1, max: 65616 },
		mile: { min: 0.1, max: 12.4 },
		yard: { min: 1, max: 21872.3 },
		'🐎⬆️': { min: 1, max: 11111.1 }
	};
	const temperatureLimits = {
		'°C': { min: -100, max: 100 },
		'°F': { min: -148, max: 212 },
		'°K': { min: 173.15, max: 373.15 },
		'🐎🌡️': { min: -2.63, max: 2.63 }
	};

	function validateAltitude(alt, unit) {
		return Math.min(Math.max(alt, altitudeLimits[unit].min), altitudeLimits[unit].max);
	}

	function validateTemperature(temp, unit) {
		return Math.min(Math.max(temp, temperatureLimits[unit].min), temperatureLimits[unit].max);
	}

	const isNumber = (value: unknown): value is number =>
		typeof value === 'number' && Number.isFinite(value);

	/** False while a field holds an empty or out-of-range value (e.g. mid-typing). */
	function inputsAreValid(): boolean {
		const alt = altitudeLimits[alt_unit];
		const temp = temperatureLimits[air_temp_unit];
		return (
			isNumber(speed) &&
			speed >= 0 &&
			speed <= getSpeedLimitMax(speed_unit) &&
			isNumber(max_alt) &&
			max_alt >= alt.min &&
			max_alt <= alt.max &&
			isNumber(air_temp) &&
			air_temp >= temp.min &&
			air_temp <= temp.max &&
			fuel_percents.every((fuel) => isNumber(fuel) && fuel >= 0 && fuel <= 100)
		);
	}

	function defaultSpeedIn(unit: string): number {
		const kph = performance_type === 'thrust' || performance_type === 'thrust/weight' ? 700 : 300;
		return Number((kph / (speedUnitToKph[unit] ?? 1)).toFixed(1));
	}

	function changeSpeedUnit(event) {
		const newUnit = typeof event === 'string' ? event : event.target.value;
		if (speed_unit === newUnit) return;
		const conversions = {
			'km/h': 1,
			'm/s': 3.6,
			kt: 1.852,
			mph: 1.609344,
			'🐎💨': 40
		};
		if (!(speed_unit in conversions) || !(newUnit in conversions)) return;

		const convertedSpeed = Number(
			((speed * conversions[speed_unit]) / conversions[newUnit]).toFixed(newUnit === '🐎💨' ? 2 : 1)
		);
		speed = validateSpeed(convertedSpeed, newUnit);
		speed_unit = newUnit;
	}

	const altitudeUnitToMeters = {
		m: 1,
		ft: 0.3048,
		mile: 1609.34,
		yard: 0.9144,
		'🐎⬆️': 1.8
	};

	function changeAltitudeUnit(event) {
		const newUnit = typeof event === 'string' ? event : event.target.value;
		const conversions = altitudeUnitToMeters;
		if (alt_unit === newUnit) return;
		const converted = (max_alt * conversions[alt_unit]) / conversions[newUnit];
		max_alt = validateAltitude(Number(converted.toFixed(newUnit === 'mile' ? 3 : 1)), newUnit);
		alt_unit = newUnit;
	}

	function changeTemperatureUnit(event) {
		const newUnit = typeof event === 'string' ? event : event.target.value;
		if (air_temp_unit === newUnit) return; // ✅ Early exit without returning a value

		// First convert to Celsius
		let celsius = air_temp;
		if (air_temp_unit === '°F') {
			celsius = (air_temp - 32) / 1.8;
		} else if (air_temp_unit === '°K') {
			celsius = air_temp - 273.15;
		} else if (air_temp_unit === '🐎🌡️') {
			celsius = air_temp * 38;
		}

		// Then convert to target unit
		if (newUnit === '°F') {
			air_temp = Number((celsius * 1.8 + 32).toFixed(2));
		} else if (newUnit === '°K') {
			air_temp = Number((celsius + 273.15).toFixed(2));
		} else if (newUnit === '🐎🌡️') {
			air_temp = Number((celsius / 38).toFixed(3));
		} else {
			air_temp = Number(celsius.toFixed(2));
		}

		air_temp_unit = newUnit; // ✅ Now this always gets executed
	}

	// Utility function for graph throttling
	function createThrottle(func: Function, limit: number) {
		let lastRun = 0;
		let timeout: number | undefined;

		return function (this: void, ...args: any[]) {
			const now = Date.now();

			if (lastRun && now < lastRun + limit) {
				clearTimeout(timeout);
				timeout = window.setTimeout(() => {
					lastRun = now;
					func.apply(this, args);
				}, limit);
			} else {
				lastRun = now;
				func.apply(this, args);
			}
		};
	}

	// Create throttled version of graph maker
	const throttledGraphMaker = createThrottle(() => {
		makeGraphFromForm(
			performance_type,
			graph_d,
			power_unit,
			thrust_unit,
			weight_unit,
			power_modes,
			speed_type,
			speed,
			speed_unit,
			max_alt,
			alt_unit,
			air_temp,
			air_temp_unit,
			autoscale,
			lowest_resp_var,
			highest_resp_var,
			axis_layout,
			chosenplanes,
			chosenplanes_ingame,
			fuel_percents,
			include_boosters,
			plane_versions,
			vs_mode,
			colour_set,
			bg_col
		);
	}, 1);
	let tracker = [];
	let skipNextGraphRecalc = false;
	let lastNonSpeedSignature = '';

	function buildNonSpeedSignature() {
		return JSON.stringify({
			performance_type,
			graph_d,
			power_unit,
			thrust_unit,
			weight_unit,
			power_modes,
			speed_type,
			speed_unit,
			max_alt,
			alt_unit,
			air_temp,
			air_temp_unit,
			autoscale,
			lowest_resp_var,
			highest_resp_var,
			axis_layout,
			chosenplanes,
			chosenplanes_ingame,
			fuel_percents,
			include_boosters,
			plane_versions,
			vs_mode,
			colour_set,
			bg_col
		});
	}
	// Redraw when any input changes (auto refresh mode)
	$effect(() => {
		tracker = fuel_percents.slice();
		void speed; // read unconditionally so speed always stays a dependency
		const currentNonSpeedSignature = buildNonSpeedSignature();

		if (!auto_calculation) {
			skipNextGraphRecalc = false;
			return; // compared against the last drawn state when auto refresh is turned back on
		}
		if (!inputsAreValid()) {
			return; // wait until the field being typed in holds a usable value
		}

		const onlySpeedChanged = currentNonSpeedSignature === lastNonSpeedSignature;
		const slider = skipNextGraphRecalc;
		skipNextGraphRecalc = false;
		// The slider already shows the new speed frame; and the 3D graph doesn't use speed.
		if (onlySpeedChanged && (slider || graph_d === '3D')) {
			return;
		}

		throttledGraphMaker();
		lastNonSpeedSignature = currentNonSpeedSignature;
	});

	function handleAutoscaleToggle(checked: boolean) {
		autoscale = checked;
		if (!checked) {
			if (Number.isFinite(latestAutoAxisMin) && Number.isFinite(latestAutoAxisMax)) {
				lowest_resp_var = Number(latestAutoAxisMin.toFixed(3));
				highest_resp_var = Number(latestAutoAxisMax.toFixed(3));
			}
		}
	}

	function handleGraphDimensionToggle(checked: boolean) {
		graph_d = checked ? '3D' : '2D';
	}

	const MANUAL_AXIS_MIN_GAP = 0.001;

	function updateManualAxisMin(rawValue: number) {
		if (!Number.isFinite(rawValue)) return;

		lowest_resp_var = Number((vs_mode ? rawValue : Math.max(0, rawValue)).toFixed(3));
		if (highest_resp_var <= lowest_resp_var) {
			highest_resp_var = Number((lowest_resp_var + MANUAL_AXIS_MIN_GAP).toFixed(3));
		}
	}

	function updateManualAxisMax(rawValue: number) {
		if (!Number.isFinite(rawValue)) return;

		highest_resp_var = Number((vs_mode ? rawValue : Math.max(0, rawValue)).toFixed(3));
		if (highest_resp_var <= lowest_resp_var) {
			highest_resp_var = Number((lowest_resp_var + MANUAL_AXIS_MIN_GAP).toFixed(3));
		}
	}

	function togglePowerMode(mode: string, checked: boolean) {
		if (checked) {
			if (!power_modes.includes(mode)) {
				power_modes = [...power_modes, mode];
			}
		} else {
			if (power_modes.length <= 1) {
				return;
			}
			power_modes = power_modes.filter((existingMode) => existingMode !== mode);
		}
	}

	$effect(() => {
		if (!vs_mode) {
			return;
		}

		if (power_modes.length === 0) {
			power_modes = ['WEP'];
		}
	});

	function launchFullScreen(element) {
		if (element.requestFullscreen) {
			element.requestFullscreen();
		} else if (element.requestFullScreen) {
			element.requestFullScreen();
		} else if (element.mozRequestFullScreen) {
			element.mozRequestFullScreen();
		} else if (element.webkitRequestFullScreen) {
			element.webkitRequestFullScreen();
		}
	}
	interface FullScreenDocument extends Document {
		mozCancelFullScreen?: () => Promise<void>;
		webkitExitFullscreen?: () => Promise<void>;
		msExitFullscreen?: () => Promise<void>;
	}

	interface UnFullScreenDocument extends Document {
		mozFullScreenElement?: () => Promise<void>;
		webkitFullscreenElement?: () => Promise<void>;
		msFullscreenElement?: () => Promise<void>;
	}

	function handleFullscreenToggle(checked: boolean) {
		if (checked) {
			launchFullScreen(document.getElementById('graphid'));
		} else {
			const doc = document as FullScreenDocument;
			if (doc.exitFullscreen) {
				doc.exitFullscreen();
			} else if (doc.mozCancelFullScreen) {
				doc.mozCancelFullScreen();
			} else if (doc.webkitExitFullscreen) {
				doc.webkitExitFullscreen();
			}
		}
	}

	// Add fullscreen change event listener
	$effect(() => {
		const changeFullscreen = () => {
			const doc = document as UnFullScreenDocument;
			isActuallyFullscreen = Boolean(
				doc.fullscreenElement ||
					doc.webkitFullscreenElement ||
					doc.mozFullScreenElement ||
					doc.msFullscreenElement
			);
			fullscreen_graph = isActuallyFullscreen; // Keep the switch state in sync
		};

		document.addEventListener('fullscreenchange', changeFullscreen);
		document.addEventListener('webkitfullscreenchange', changeFullscreen);
		document.addEventListener('mozfullscreenchange', changeFullscreen);
		document.addEventListener('MSFullscreenChange', changeFullscreen);

		return () => {
			document.removeEventListener('fullscreenchange', changeFullscreen);
			document.removeEventListener('webkitfullscreenchange', changeFullscreen);
			document.removeEventListener('mozfullscreenchange', changeFullscreen);
			document.removeEventListener('MSFullscreenChange', changeFullscreen);
		};
	});

	let plotExists = $state(false);

	$effect(() => {
		const onSliderSpeedChange = (event: Event) => {
			const customEvent = event as CustomEvent<{ speed?: number }>;
			const incomingSpeed = customEvent.detail?.speed;
			if (!Number.isFinite(incomingSpeed)) return;

			const nextSpeed = Number(incomingSpeed);
			if (nextSpeed === speed) return;

			skipNextGraphRecalc = true;
			speed = nextSpeed;
		};

		window.addEventListener('wtapc-slider-speed-change', onSliderSpeedChange as EventListener);
		return () => {
			window.removeEventListener(
				'wtapc-slider-speed-change',
				onSliderSpeedChange as EventListener
			);
		};
	});

	// The calculator is a fixed full-screen layout; other pages must stay scrollable
	// after client-side navigation, so the no-scroll rule is tied to this class.
	$effect(() => {
		document.documentElement.classList.add('calculator-page');
		return () => document.documentElement.classList.remove('calculator-page');
	});

	// Planes (or the graph library) that failed to load, reported by graphs.ts.
	// After a deploy, an open tab can ask for files that no longer exist; then offer a reload.
	let loadNotice = $state<{ text: string; reload: boolean } | null>(null);
	$effect(() => {
		let latestReport = 0;
		const onLoadStatus = async (event: Event) => {
			const report = ++latestReport;
			const detail = (event as CustomEvent<{ failedPlanes?: string[]; plotlyFailed?: boolean }>)
				.detail;
			const failedPlanes = detail?.failedPlanes ?? [];
			const plotlyFailed = detail?.plotlyFailed ?? false;
			if (failedPlanes.length === 0 && !plotlyFailed) {
				loadNotice = null;
				return;
			}
			let newVersionDeployed = false;
			try {
				newVersionDeployed = await updated.check();
			} catch {
				// offline: treat as a connection problem
			}
			if (report !== latestReport) return;
			const what = plotlyFailed ? 'the graph' : failedPlanes.join(', ');
			loadNotice = newVersionDeployed
				? {
						text: `wtapc.org was updated since this page was opened, so ${what} could not be loaded. Reload to get the new version.`,
						reload: true
					}
				: {
						text: `Could not load ${what}. Check your connection; it is retried on the next graph update.`,
						reload: false
					};
		};
		window.addEventListener('wtapc-load-status', onLoadStatus);
		return () => window.removeEventListener('wtapc-load-status', onLoadStatus);
	});

	$effect(() => {
		const onAxisRangeChange = (event: Event) => {
			const customEvent = event as CustomEvent<{ min?: number; max?: number }>;
			const incomingMin = customEvent.detail?.min;
			const incomingMax = customEvent.detail?.max;
			if (!Number.isFinite(incomingMin) || !Number.isFinite(incomingMax)) return;

			latestAutoAxisMin = Number(incomingMin);
			latestAutoAxisMax = Number(incomingMax);
		};

		window.addEventListener('wtapc-power-axis-range', onAxisRangeChange as EventListener);
		return () => {
			window.removeEventListener('wtapc-power-axis-range', onAxisRangeChange as EventListener);
		};
	});

	// Add effect to watch for plot container
	$effect(() => {
		const observer = new MutationObserver((mutations) => {
			for (const mutation of mutations) {
				if (mutation.type === 'childList') {
					plotExists = !!document.querySelector('#graphid .plot-container.plotly');
				}
			}
		});

		const graphElement = document.getElementById('graphid');
		if (graphElement) {
			observer.observe(graphElement, { childList: true, subtree: true });
			// Initial check
			plotExists = !!document.querySelector('#graphid .plot-container.plotly');
		}

		return () => observer.disconnect();
	});
</script>

<div class="ui" class:fullscreen={fullscreen_graph}>
	<div class="button-panel">
		<a id="home_button" href="/">
			<img src="/images/WTAPC_logo_384.webp" alt="WTAPC logo" />
		</a>

		<!-- <select class ='dimen_button' bind:value={graph_d}>
			{#each graph_ds as graph_d}
				<option id ='toggle_option' value={graph_d}>
					{graph_d}
				</option>
			{/each}
		</select> -->

		<grid-item id="axis_layout">
			<label>
				&nbsp&nbsp&nbsp X ⮂ Y axis &nbsp

				<Checkbox.Root bind:checked={axis_layout} class="b-checkbox-root">
					{#snippet children({ checked })}
						<div class="b-checkbox-indicator">
							{#if checked}
								✓
							{/if}
						</div>
					{/snippet}
				</Checkbox.Root>
			</label>
		</grid-item>
		<grid-item id="auto_calc">
			<Switch.Root class="b-switch-root" bind:checked={auto_calculation}>
				<MaterialSymbolsLightSync id="auto_calcsvg" />
				<MaterialSymbolsLightSyncDisabled id="manual_calcsvg" />
				<Switch.Thumb />
			</Switch.Root>
			<AlpaPopover>
				<MaterialSymbolsLightSync /> - automatic graph generation 25 times/s.<br /> Laggy with
				complex graphs on weak CPUs. <br /> <br />
				<MaterialSymbolsLightSyncDisabled /> - You need to press the button to generate the graph.
			</AlpaPopover>
		</grid-item>
		<!-- <grid-item id="table-graph">
			<Switch.Root class="b-switch-root"
			bind:checked = {isGraphVisible}
			>
				<IconoirGraphDown id='auto_calcsvg' /> <MaterialSymbolsLightMovieInfoOutlineSharp id='manual_calcsvg'/>
				<Switch.Input />
			</Switch.Root>
		</grid-item> -->

		<button
			id="post-form-button"
			disabled={auto_calculation}
			onclick={() =>
				makeGraphFromForm(
					performance_type,
					graph_d,
					power_unit,
					thrust_unit,
					weight_unit,
					power_modes,
					speed_type,
					speed,
					speed_unit,
					max_alt,
					alt_unit,
					air_temp,
					air_temp_unit,
					autoscale,
					lowest_resp_var,
					highest_resp_var,
					axis_layout,
					chosenplanes,
					chosenplanes_ingame,
					fuel_percents,
					include_boosters,
					plane_versions,
					vs_mode,
					colour_set,
					bg_col
				)}
		>
			<img
				src="/images/plot_icon.webp"
				alt="Icon of an example power plot"
				class:rotated={axis_layout}
			/>
			{#if auto_calculation}
				<span id="calculate_text">Graph<br />refresh mode</span>
			{:else}
				<span id="calculate_text">Click&nbspto<br />Graph</span>
			{/if}
		</button>

		<grid-item id="axis_scale">
			<label>
				Auto{axis_layout ? '↔' : '↕'}&nbsp
				<Checkbox.Root
					bind:checked={autoscale}
					onCheckedChange={handleAutoscaleToggle}
					class="b-checkbox-root"
				>
					{#snippet children({ checked })}
						<div class="b-checkbox-indicator">
							{#if checked}
								✓
							{/if}
						</div>
					{/snippet}
				</Checkbox.Root>
			</label>
			&nbsp
			{#if !autoscale}

					<input
						class="input-field"
						title="Fixed minimum value of the power (or power/weight) axis"
						type="number"
						min={vs_mode ? undefined : 0}
						max="30000"
						step="any"
						style="width:5ch"
						bind:value={lowest_resp_var}
						oninput={(e) => {
							const target = e.target as HTMLInputElement | null;
							if (target) {
								updateManualAxisMin(target.valueAsNumber);
							}
						}}
					/>
					&nbsp
					<input
						class="input-field"
						title="Fixed maximum value of the power (or power/weight) axis"
						type="number"
						min="0"
						max="30000"
						step="any"
						style="width:5ch"
						bind:value={highest_resp_var}
						oninput={(e) => {
							const target = e.target as HTMLInputElement | null;
							if (target) {
								updateManualAxisMax(target.valueAsNumber);
							}
						}}
					/>
			{/if}
		</grid-item>
	</div>

	<form id="engine_power_form" style="display: {isGraphVisible ? 'grid' : 'none'}">
		<grid-item id="perf-type">
			<label>
				Graph&nbspType:&nbsp
				<div id="graph_type_controls">
					<AlpaSelect
						bind:value={performance_type}
						options={performances}
						id="performance-select"
						aria-label="performance metric to graph"
					/>
					<Switch.Root
						class="b-switch-root"
						id="graph_dimension_switch"
						checked={graph_d === '3D'}
						onCheckedChange={handleGraphDimensionToggle}
						aria-label="toggle between 2D and 3D graph dimensions"
					>
						<span id="graph_2dsvg">2D</span>
						<span id="graph_3dsvg">3D</span>
						<Switch.Thumb />
					</Switch.Root>
				</div>
			</label>

			<AlpaPopover>
				<b>Power</b> - engine power of a single engine of the plane.<br />Useful for finding best
				engines. And for comparing with historical info.
				<br /><br />
				<b>Power/Weight </b> - engine power of all engines of the plane divided by that planes
				weight.<br /> Useful for fiding altitude with best relative performance advantage over an enemy
				plane.
			</AlpaPopover>
		</grid-item>
		<grid-item id="power_unit">
			{#if performance_type === 'power' || performance_type === 'power/weight'}
				<label>
					Power Unit:&nbsp
					<AlpaSelect
						bind:value={power_unit}
						options={power_units}
						id="power-select"
						aria-label="power unit"
					/>
				</label>

				<AlpaPopover>
					1 kW = 1 kJ/s = 1.34102 hp &emsp;&emsp;&emsp;&emsp;&emsp;&emsp;&emsp; 1 kcal/s = 4.18399 kW
					= 5.61459 hp <br /> <br />
					1 <b>hp</b> (horsepower 🐎⚡️) is power that a draft horse can produce for a prolonged time.
					A very good unit.<br />
					1 <b>kW</b> (kilowatt) is power needed to lift 100kg up 1 meter every second against Earths
					gravity<br />
					(assuming 10N gravity).<br />
					1 <b>kcal/s</b> (kilocalorie/s) is an amount of power that can heat 1l of water up by 1°C
					every second.<br />
				</AlpaPopover>
			{:else}
				<label>
					Thrust Unit:&nbsp
					<AlpaSelect
						bind:value={thrust_unit}
						options={thrust_units}
						id="thrust-select"
						aria-label="thrust unit"
					/>
				</label>

				<AlpaPopover>
					1 kgf = 9.80665 N = 2.20462 lbf = 0.0131506 🐎⬅️
					<br /> <br />
					1 <b>kgf</b> (kilogram-force) is force of gravity on 1 kg at Earth standard gravity.<br />
					1 <b>N</b> (newton) is SI force unit.<br />
					1 <b>lbf</b> (pound-force) is force of gravity on 1 pound at Earth standard gravity.<br />
					1 🐎⬅️(horsethrust) is defined as the force equivalent of 1 horsepower at 1 m/s, so
					1 🐎⬅️= 745.7 N.
				</AlpaPopover>
			{/if}
		</grid-item>
		{#if performance_type === 'power/weight' || performance_type === 'thrust/weight'}
			<grid-item id="weight_unit">
				<label
					>Weight unit:&nbsp
					<AlpaSelect
						bind:value={weight_unit}
						options={weight_units}
						id="weight-select"
						aria-label="weight unit"
					/>
				</label>
				<AlpaPopover>
					1 kg = 2.20462 lb = 35.274 oz = 0.00125 🐎⚖️<br /> <br />

					1 <b>kg</b> is weight of 1l of distilled water at 4°C.<br />
					1 <b>lb</b> (pound) is just 0.45359237 kg. A trash unit.<br />
					1 <b>oz</b> (ounce) is simply 0.028349523125 kg. Another useless unit.<br />
					1 🐎⚖️ (horsemass) is a weight of 1 draft horse (800kg). A very good unit.
				</AlpaPopover>
			</grid-item>
		{/if}
		<grid-item id="power_modes"
			>Throttle: &nbsp
			{#each power_modes_list as power_mode}
				<label title={power_mode[1]}>
					<Checkbox.Root
						checked={power_modes.includes(power_mode[0])}
						disabled={power_modes.length === 1 && power_modes.includes(power_mode[0])}
						onCheckedChange={(checked) => togglePowerMode(power_mode[0], checked)}
						class="b-checkbox-root"
					>
						{#snippet children({ checked })}
							<div class="b-checkbox-indicator">
								{#if checked}
									✓
								{/if}
							</div>
						{/snippet}
					</Checkbox.Root>
					&nbsp{power_mode[0]} &nbsp
				</label>
			{/each}

			<AlpaPopover>
				<b>WEP</b> (War Emergency Power) is the maximum throttle (110% in WT).<br />
				<b>Military</b> power is 100% throttle in WT.
			</AlpaPopover>
		</grid-item>

		<grid-item id="speed">
			<label
				>Speed: &nbsp
				<input
					class="input-field"
					title="Speed inceases critical altitudes via air ram effect"
					type="number"
					step="10"
					min="0"
					max={getSpeedLimitMax(speed_unit)}
					style="width:7ch"
					bind:value={speed}
					onchange={(e) => {
						const target = e.target as HTMLInputElement | null;
						if (target) {
							speed =
								target.value === ''
									? defaultSpeedIn(speed_unit)
									: validateSpeed(Number(target.value), speed_unit);
						}
					}}
				/>
			</label>
			&nbsp

			<AlpaSelect
				value={speed_unit}
				onValueChange={(value) => {
					changeSpeedUnit(value ?? speed_unit);
				}}
				options={speed_units}
				id="speed-select"
				aria-label="speed unit"
			/>
			&nbsp
			<AlpaSelect
				bind:value={speed_type}
				onValueChange={(value) => {
					speed_type = value ?? speed_type;
				}}
				options={speed_types}
				id="speed_type-select"
				aria-label="speed type"
			/>

			<AlpaPopover>
				1 km/h = 0.277778 m/s = 0.539957 Kt = 0.621371 mph = 0.025 🐎💨<br /><br />
				1 <b>km/h</b> (kilometer per hour) is speed of moving 1 kilometer in 1 hour.<br />
				1 <b>m/s</b> (meter per second) is speed of moving 1 meter in 1 second.<br />
				1 <b>kt</b> (knot) is speed of moving 1 nautical mile in 1 hour (1.852 km/h).<br />
				1 <b>mph</b> (mile per hour) is speed of moving 1 mile in 1 hour. A trash unit.<br />
				1 🐎💨 (horspeed) is a speed of a galloping horse (40km/h). A very good unit.
			</AlpaPopover>
		</grid-item>

		<grid-item id="max_alt">
			<label
				>Max Altitude: &nbsp
				<input
					class="input-field"
					type="number"
					style="width:6ch"
					title="Above sea level"
					bind:value={max_alt}
					onchange={(e) => {
						const target = e.target as HTMLInputElement | null;
						if (target) {
							max_alt =
								target.value === ''
									? validateAltitude(Number((10000 / altitudeUnitToMeters[alt_unit]).toFixed(1)), alt_unit)
									: validateAltitude(Number(target.value), alt_unit);
						}
					}}
				/>
			</label>
			&nbsp
			<AlpaSelect
				value={alt_unit}
				onValueChange={(value) => {
					changeAltitudeUnit(value ?? alt_unit);
				}}
				options={alt_units}
				id="alt-select"
				aria-label="altitude unit"
			/>
			<AlpaPopover>
				1 m = 3.28084 ft = 0.000621371 mile = 1.09361 yard = 0.55555 🐎⬆️<br /><br />
				1 <b>m</b> (meter) is the SI length unit.<br />
				1 <b>ft</b> (foot) is exactly 0.3048 m. A weird unit.<br />
				1 <b>mile</b> is exactly 1609.344 m. Abritrary and bad.<br />
				1 <b>yard</b> is exactly 0.9144 m (3 ft). Bad and arbitrary.<br />
				1 🐎⬆️ (horseheight) is a height of a draft horse (1.8m). A very good unit.
			</AlpaPopover>
		</grid-item>

		<grid-item id="air_temperature">
			<label
				>Air temperature: &nbsp
				<input
					class="input-field"
					type="number"
					style="width:4ch"
					title="At sea level"
					bind:value={air_temp}
					onchange={(e) => {
						const target = e.target as HTMLInputElement | null;
						if (target) {
							if (target.value === '') {
								const unit = air_temp_unit;
								air_temp_unit = '°C';
								air_temp = 15;
								changeTemperatureUnit(unit);
							} else {
								air_temp = validateTemperature(Number(target.value), air_temp_unit);
							}
						}
					}}
				/>
			</label>
			&nbsp
			<AlpaSelect
				value={air_temp_unit}
				onValueChange={(value) => {
					changeTemperatureUnit(value ?? air_temp_unit);
				}}
				options={air_temp_units}
				id="air_temp-select"
				aria-label="air temperature unit"
			/>
			<AlpaPopover>
				°C = (°F - 32) / 1.8 = °K - 273.15 = 🐎🌡️ × 38<br /><br />

				<b>°C</b> (Celsius) puts water freezing at 0 and boiling at 100 (at sea level).<br />
				<b>°F</b> (Fahrenheit) puts water freezing at 32 and boiling at 212. A trash unit.<br />
				<b>°K</b> (Kelvin) is Celsius shifted by +273.15 and starts at absolute zero.<br />
				🐎🌡️ (horseheat) is an average body temperature of a horse (38°C). A very good unit.
			</AlpaPopover>
		</grid-item>
	</form>

	<Plane_autocomplete
		bind:performance_type
		bind:vs_mode
		bind:chosenplanes
		bind:chosenplanes_ingame
		bind:fuel_percents
		bind:include_boosters
		bind:plane_versions
		{colour_set}
	/>
</div>

{#if loadNotice}
	<div class="load-notice" role="status">
		<span>{loadNotice.text}</span>
		{#if loadNotice.reload}
			<button type="button" onclick={() => location.reload()}>Reload</button>
		{/if}
		<button type="button" aria-label="Dismiss" onclick={() => (loadNotice = null)}>×</button>
	</div>
{/if}

<!-- Plotly swallows mousedown, so close the plane search dropdown ourselves. -->
<div
	onpointerdowncapture={() => {
		const active = document.activeElement;
		if (active instanceof HTMLElement && active.closest('#plane_autocomplete')) active.blur();
	}}
	class="graph"
	id="graphid"
	class:fullscreen={fullscreen_graph}
	style="display: {isGraphVisible ? 'block' : 'none'}"
>
	{#if plotExists}
		<div id="fullscreen_toggle">
			<Switch.Root
				class="b-switch-root"
				id="fullscreen_switch"
				bind:checked={fullscreen_graph}
				onCheckedChange={handleFullscreenToggle}
			>
				{#if isActuallyFullscreen}
					<RiFullscreenExitLine id="fullscreen-exitsvg" />
				{:else}
					<RiFullscreenLine id="fullscreen-entersvg" />
				{/if}
				<Switch.Thumb />
			</Switch.Root>
		</div>
	{/if}
</div>

<style>
	.ui {
		display: grid;
		grid-template-rows: auto;
		grid-auto-rows: min-content;
		grid-template-columns: 1fr;
		align-content: start;
		justify-content: start;
		align-items: start;
		padding-top: 0.5rem;
		padding-left: 0.5rem;
		padding-right: 0.8rem;
		padding-bottom: 1rem;
		font-size: 1rem;
		width: 26rem;
		height: 100vh;
		overflow-y: auto;
		overflow-x: hidden;
		position: relative;
	}

	:global(.b-select-dropdown) {
		z-index: 3000;
	}
	.graph {
		position: fixed;
		top: 0;
		left: 26rem;
		right: 0;
		padding-left: 0;
		height: 100vh;
		float: right;
		width: calc(100vw - 26rem);
		overflow: hidden;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	:global(html.calculator-page),
	:global(html.calculator-page body) {
		overflow: hidden;
	}

	#fullscreen_toggle {
		position: absolute;
		width: auto;
		top: 0.2rem;
		left: 0.2rem;
		z-index: 1000;
	}
	:global(#fullscreen_switch) {
		background-color: transparent;
	}

	:global(#fullscreen-exitsvg),
	:global(#fullscreen-entersvg) {
		width: 2rem;
		height: 2rem;
	}

	:global(#graphid .modebar-btn[data-title='Reset axes']) {
		display: flex;
		align-items: flex-end;
		justify-content: center;
	}

	:global(#graphid .modebar-btn[data-title='Reset axes'] .icon), :global(#graphid .modebar-btn[data-title='Reset camera to default'] .icon){
		transform: scale(1.9);
		transform-origin: 50% 100%;
	}

	.button-panel {
		display: grid;
		grid-template-rows: 1fr 1fr 1fr;
		grid-template-columns: repeat(8, 1fr);
		font-style: Inter;
		padding-bottom: 0.2rem;
		grid-gap: 0.2rem;
	}

	#home_button {
		grid-column: span 2;
		grid-row: span 3;
		aspect-ratio: 1;
		position: relative;
		display: flex;
	}
	#post-form-button {
		grid-column: 7 / 9;
		grid-row: span 3;
		aspect-ratio: 1;
		height: fit-content;
		background-color: var(--bg-col);
	}

	#post-form-button img {
		transition: 0.2s ease;
	}

	#post-form-button img.rotated {
		transform: rotate(90deg) scaleX(-0.99) scaleY(0.99);
	}

	#post-form-button:disabled {
		pointer-events: none;
	}

	#calculate_text {
		position: absolute;
		bottom: 5%;
		left: 50%;
		transform: translateX(-50%);
		color: rgb(205, 215, 225);
		text-decoration: none;
		font-weight: 400;
		font-size: 90%;
	}

	/* .dimen_button, */
	/* #toggle-graph-button, */
	#post-form-button {
		width: 100%;
		display: flex;
		font-size: inherit;
		position: relative;
		text-align: center;
		border: 0;
	}
	/* .dimen_button, */
	/* #toggle-graph-button {
		background-color: rgb(30, 38, 46);
		color: rgb(205, 215, 225);
	} */
	/* .dimen_button {
		grid-column: 2 / 4;
		grid-row: 1;
	} */
	/* #toggle-graph-button {
		grid-column: 6;
		grid-row: 1;
		font-size: 1.1rem;
	} */

	#engine_power_form {
		display: grid;
		grid-template-rows: repeat(5, min-content);
		grid-template-columns: repeat(4, 1fr);
		text-align: center;
		grid-gap: 0.2rem;
	}

	#perf-type {
		grid-row: 1;
		grid-column: 1 / span 4;
		height: 2.6rem;
		background-color: rgb(30, 38, 46);
	}
	:global(#performance-select) {
		width: 12rem;
	}
	#graph_type_controls {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		flex-wrap: nowrap;
		height: 100%;
	}

	#perf-type label {
		display: flex;
		align-items: center;
		gap: 0.35rem;
		white-space: nowrap;
	}

	:global(#graph_dimension_switch) {
		display: inline-flex;
		align-items: center;
		justify-content: space-between;
		width: 3.2rem;
		min-width: 3rem;
		max-width: 4.2rem;
		padding: 0 0rem;
		flex: 0 0 auto;
		height: 100%;
		align-self: stretch;
		font-size: inherit;
	}

	#graph_2dsvg,
	#graph_3dsvg {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		min-width: 1.6rem;
		height: 100%;
		font-size: inherit;
		line-height: normal;
	}

	:global(#graph_dimension_switch[data-state='unchecked'] > #graph_2dsvg) {
		background-color: rgba(0, 111, 161, 1);
	}

	:global(#graph_dimension_switch[data-state='checked'] > #graph_3dsvg) {
		background-color: rgba(0, 111, 161, 1);
	}

	:global(#power-select) {
		width: 4.2rem;
	}
	:global(#thrust-select) {
		width: 4.5rem;
	}

	:global(#weight-select) {
		width: 4.5rem;
	}
	:global(#speed-select) {
		width: 4.5rem;
	}
	:global(#speed_type-select) {
		width: 3.5rem;
	}
	:global(#alt-select) {
		width: 4.5rem;
	}
	:global(#air_temp-select) {
		width: 4.5rem;
	}
	#power_unit,
	#weight_unit,
	#power_modes,
	#speed,
	#air_temperature,
	#max_alt {
		height: 2rem;
		background-color: rgb(30, 38, 46);
	}

	#power_unit {
		grid-row: 2;
		grid-column: 1 / span 2;
	}
	#weight_unit {
		grid-row: 2;
		grid-column: 3 / span 2;
	}
	#power_modes {
		grid-row: 3;
		grid-column: 1 / span 4;
		padding-left: 0.5rem;
	}
	#speed {
		grid-column: 1 / span 4;
		grid-row: 4;
	}
	#max_alt {
		grid-column: 1 / span 4;
		grid-row: 5;
	}
	#air_temperature {
		grid-column: 1 / span 4;
		grid-row: 6;
	}
	#axis_layout {
		background-color: rgb(30, 38, 46);
		grid-column: 3 / span 3;
		grid-row: 1;
	}
	#auto_calc {
		background-color: rgb(30, 38, 46);
		grid-column: 5 / span 2;
		grid-row: 2;
	}
	#axis_scale {
		background-color: rgb(30, 38, 46);
		grid-column: 3 / span 4;
		grid-row: 3;
		padding-left: 0;
		display: flex;
		align-items: center;
		gap: 0rem;
	}

	@media (max-width: 900px) {
		#fullscreen_toggle {
			top: max(0.35rem, env(safe-area-inset-top));
			left: max(0.35rem, env(safe-area-inset-left));
			right: auto;
		}

		:global(#graphid .modebar) {
			top: max(0.35rem, env(safe-area-inset-top)) !important;
			left: calc(max(0.35rem, env(safe-area-inset-left)) + 2.5rem) !important;
			right: auto !important;
			direction: rtl;
		}

		:global(#graphid .modebar-group) {
			direction: rtl;
		}

		.ui {
			position: fixed;
			top: 50dvh;
			left: 0;
			right: 0;
			width: 100vw;
			height: 50dvh;
			padding: 0.4rem;
			padding-bottom: max(0.6rem, env(safe-area-inset-bottom));
			z-index: 2;
			overflow-y: auto;
			overflow-x: hidden;
			overscroll-behavior: contain;
			-webkit-overflow-scrolling: touch;
			--mobile-control-gap: 0.2rem;
			--mobile-panel-padding-x: 0.8rem;
			--mobile-square-size: calc(
				(100vw - var(--mobile-panel-padding-x) - (3 * var(--mobile-control-gap))) / 4
			);
			--mobile-row-height: calc(var(--mobile-square-size) / 3);
		}

		.graph {
			position: fixed;
			top: 0;
			left: 0;
			right: 0;
			width: 100vw;
			height: 50dvh;
			z-index: 1;
		}

		.button-panel {
			grid-template-columns: repeat(4, 1fr);
			grid-template-rows: repeat(3, var(--mobile-row-height));
			grid-gap: var(--mobile-control-gap);
		}

		#home_button {
			grid-column: 1 / span 1;
			grid-row: 1 / span 3;
			width: 100%;
			height: 100%;
			aspect-ratio: 1 / 1;
		}

		#axis_layout {
			grid-column: 2 / span 2;
			grid-row: 1;
		}

		#auto_calc {
			grid-column: 2 / span 1;
			grid-row: 2;
			width: fit-content;
			min-width: 0;
			height: 100%;
			overflow: hidden;
			display: flex;
			align-items: center;
		}

		#auto_calc :global(.b-switch-root) {
			height: 100%;
			display: inline-flex;
			align-items: center;
			padding-top: 0;
			padding-bottom: 0;
		}

		#auto_calc :global(#auto_calcsvg),
		#auto_calc :global(#manual_calcsvg) {
			width: calc(var(--mobile-row-height) - 0.3rem);
			height: calc(var(--mobile-row-height) - 0.3rem);
		}

		#axis_scale {
			grid-column: 2 / span 2;
			grid-row: 3;
			justify-self: start;
		}

		#post-form-button {
			grid-column: 4;
			grid-row: 1 / span 3;
			width: 100%;
			height: 100%;
			aspect-ratio: 1 / 1;
		}

		#engine_power_form {
			display: flex !important;
			flex-direction: column;
			gap: 0.2rem;
		}

		#perf-type,
		#power_unit,
		#weight_unit,
		#power_modes,
		#speed,
		#max_alt,
		#air_temperature {
			grid-column: auto;
			grid-row: auto;
			height: auto;
			min-height: var(--mobile-row-height);
		}

		#power_modes {
			padding-left: 0.3rem;
			flex-wrap: wrap;
			row-gap: 0.15rem;
		}

		:global(#performance-select) {
			width: 100%;
		}

		:global(#fullscreen_switch) {
			opacity: 0.85;
		}
	}

	@media (max-width: 900px) and (orientation: landscape) {
		:global(:root) {
			--landscape-ui-width: min(26rem, 50vw);
		}

		:global(html.calculator-page),
		:global(html.calculator-page body) {
			overflow: hidden;
		}

		.ui {
			position: fixed;
			top: 0;
			left: 0;
			right: auto;
			width: var(--landscape-ui-width);
			height: 100dvh;
			box-sizing: border-box;
			padding: 0.4rem 0.8rem 0.8rem;
			--mobile-control-gap: 0.2rem;
			--mobile-panel-padding-x: 1.6rem;
			--mobile-square-size: calc(
				(var(--landscape-ui-width) - var(--mobile-panel-padding-x) - (3 * var(--mobile-control-gap))) /
					4
			);
			--mobile-row-height: calc(var(--mobile-square-size) / 3);
			z-index: 2;
			overflow-y: auto;
			overflow-x: hidden;
		}

		.graph {
			position: fixed;
			top: 0;
			left: var(--landscape-ui-width);
			right: 0;
			width: calc(100vw - var(--landscape-ui-width));
			height: 100dvh;
			z-index: 1;
		}
	}
	/*For hiding arrows on integer fields*/
	input::-webkit-outer-spin-button,
	input::-webkit-inner-spin-button {
		display: none; /* <- Crashes Chrome on hover??? */
		-webkit-appearance: none;
		margin: 0; /* <-- Apparently some margin are still there even though it's hidden */
	}

	input[type='number'] {
		appearance: textfield;
		-moz-appearance: textfield; /* Firefox */
	}
	.load-notice {
		position: fixed;
		right: 1rem;
		bottom: 1rem;
		z-index: 1000;
		display: flex;
		align-items: center;
		gap: 0.6rem;
		max-width: min(32rem, calc(100vw - 2rem));
		padding: 0.6rem 0.8rem;
		background-color: rgb(47, 62, 73);
		border-left: 0.25rem solid rgb(200, 70, 50);
		font-size: 0.95rem;
		box-shadow: 0 0.3rem 1rem rgba(0, 0, 0, 0.5);
	}
	.load-notice button {
		width: auto;
		flex-shrink: 0;
		padding: 0.25rem 0.6rem;
		background-color: rgb(0, 111, 161);
	}
	.load-notice button[aria-label='Dismiss'] {
		background-color: transparent;
	}
</style>
