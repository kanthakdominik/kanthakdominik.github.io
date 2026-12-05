import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import { moduleOf } from './data/modules';

// Pages of a reading module drop the right-hand table of contents and get a `data-module`
// attribute on <html> (set before first paint), which switches on the module's styles and the
// reading-progress line (public/reading-progress.js).
export const onRequest = defineRouteMiddleware((context) => {
	const route = context.locals.starlightRoute;
	const mod = moduleOf(route.id);
	if (!mod) return;
	route.toc = undefined;
	route.head.push({
		tag: 'script',
		attrs: {},
		content: `document.documentElement.dataset.module=${JSON.stringify(mod.id)}`,
	});
	route.head.push({ tag: 'script', attrs: { src: '/reading-progress.js', defer: true }, content: '' });
});
