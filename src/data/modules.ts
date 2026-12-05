// Site modules that use the reading layout: no right-hand "On this page" panel, a reading-progress
// line under the header, a gradient sidebar and a tinted page background. Every module uses the
// same mechanism; the colour pair (see `html[data-module=...]` in src/styles/theme.css) is what
// tells the modules apart. Add a module here when its pages have been switched over.
export const readingModules: { id: string; prefix: string }[] = [
	{ id: 'bpmn', prefix: 'knowledge/bpmn' },
];

/** Returns the module of a page id (`knowledge/bpmn/events`, `pl/knowledge/bpmn/events`). */
export function moduleOf(pageId: string) {
	const path = pageId.replace(/^pl(\/|$)/, '');
	return readingModules.find((m) => path === m.prefix || path.startsWith(m.prefix + '/'));
}
