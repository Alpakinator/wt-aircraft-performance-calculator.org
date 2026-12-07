import adapter from '@sveltejs/adapter-static';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

/** @type {import('@sveltejs/kit').Config} */
const config = {
	preprocess: vitePreprocess(),

	kit: {
		// Served from the root of the custom domain (wtapc.org), so no base path.
		adapter: adapter({ fallback: '404.html', precompress: false }),
		// Absolute asset URLs: needed for the 404.html fallback, which can be served at any depth.
		paths: { relative: false },
		alias: {
			// Generated data shared with the Python pipeline (../data in the monorepo)
			$data: '../data'
		}
	}
};

export default config;
