import { sveltekit } from '@sveltejs/kit/vite';
import Icons from 'unplugin-icons/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [
		sveltekit(),
		Icons({
			compiler: 'svelte'
		})
	],
	// Big JSON indexes parse faster as JSON.parse('...') than as object literals.
	json: { stringify: true },
	optimizeDeps: {
		// plotly.js source expects Node's `global` (the production build handles this itself).
		include: ['plotly.js/lib/core', 'plotly.js/lib/surface'],
		esbuildOptions: { define: { global: 'globalThis' } }
	},
	server: {
		// ../data (the monorepo's generated data) is imported via the $data alias.
		fs: { allow: ['..'] }
	},
	build: {
		// Plotly is loaded on demand and is large by nature; don't warn about it.
		chunkSizeWarningLimit: 1500
	}
});
