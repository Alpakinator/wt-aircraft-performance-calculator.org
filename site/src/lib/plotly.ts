// Plotly is large, so it is loaded only when a graph is actually drawn, and
// only with the modules the calculator uses: core (scatter, sliders, layout
// components) up front, and the WebGL surface trace only for the 3D view.
type PlotlyLib = any;

let corePromise: Promise<PlotlyLib> | null = null;
let surfacePromise: Promise<PlotlyLib> | null = null;

export function loadPlotly(): Promise<PlotlyLib> {
	corePromise ??= import('plotly.js/lib/core').then((m) => m.default ?? m);
	return corePromise;
}

export function loadPlotly3D(): Promise<PlotlyLib> {
	surfacePromise ??= Promise.all([loadPlotly(), import('plotly.js/lib/surface')]).then(
		([Plotly, surface]) => {
			Plotly.register(surface.default ?? surface);
			return Plotly;
		}
	);
	return surfacePromise;
}

/** Purge a graph div if Plotly has been loaded; a no-op otherwise. */
export async function purgePlot(id: string): Promise<void> {
	if (!corePromise) return;
	(await corePromise).purge(id);
}
