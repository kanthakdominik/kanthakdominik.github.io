// Site modules (more specific prefixes first). All of them use the reading layout: no
// right-hand "On this page" panel, a reading-progress line under the header, a gradient sidebar and a tinted page background. Every module uses the
// same mechanism and the same colours (src/styles/theme.css). A new section of the site gets an
// entry here.
export const readingModules: { id: string; prefix: string }[] = [
	{ id: 'bpmn', prefix: 'knowledge/bpmn' },
	{ id: 'camunda', prefix: 'knowledge/camunda' },
	{ id: 'engines', prefix: 'knowledge/engines' },
	{ id: 'ai-in-processes', prefix: 'knowledge/ai-in-processes' },
	{ id: 'ai-at-work', prefix: 'knowledge/ai-at-work' },
	{ id: 'knowledge', prefix: 'knowledge' },
	{ id: 'courses', prefix: 'courses' },
	{ id: 'playground', prefix: 'playground' },
	{ id: 'blog', prefix: 'blog' },
];

/** Returns the module of a page id (`knowledge/bpmn/events`, `pl/knowledge/bpmn/events`). */
export function moduleOf(pageId: string) {
	const path = pageId.replace(/^pl(\/|$)/, '');
	return readingModules.find((m) => path === m.prefix || path.startsWith(m.prefix + '/'));
}
