/**
 * Chapters of multi-chapter sections, used by the chapter bar above page titles
 * (src/components/overrides/PageTitle.astro). Add a section here to give its pages a chapter bar.
 * `dir` is the folder under src/content/docs (without the `pl/` prefix).
 */
export interface Chapter {
	dir: string;
	title: { en: string; pl: string };
}

export const sections: Chapter[][] = [
	[
		{ dir: 'knowledge/bpmn/introduction', title: { en: 'Introduction', pl: 'Wprowadzenie' } },
		{ dir: 'knowledge/bpmn/fundamentals', title: { en: 'Fundamentals', pl: 'Podstawy' } },
		{ dir: 'knowledge/bpmn/events', title: { en: 'Events', pl: 'Zdarzenia' } },
		{ dir: 'knowledge/bpmn/activities', title: { en: 'Activities', pl: 'Czynności' } },
		{ dir: 'knowledge/bpmn/gateways', title: { en: 'Gateways', pl: 'Bramki' } },
		{ dir: 'knowledge/bpmn/collaboration', title: { en: 'Participants and collaboration', pl: 'Uczestnicy i współpraca' } },
		{ dir: 'knowledge/bpmn/data', title: { en: 'Data and artifacts', pl: 'Dane i artefakty' } },
		{ dir: 'knowledge/bpmn/execution', title: { en: 'Execution semantics', pl: 'Semantyka wykonania' } },
		{ dir: 'knowledge/bpmn/choreography', title: { en: 'Choreographies and conversations', pl: 'Choreografie i konwersacje' } },
		{ dir: 'knowledge/bpmn/patterns', title: { en: 'Patterns', pl: 'Wzorce' } },
		{ dir: 'knowledge/bpmn/good-practices', title: { en: 'Good practices', pl: 'Dobre praktyki' } },
		{ dir: 'knowledge/bpmn/anti-patterns', title: { en: 'Bad practices and anti-patterns', pl: 'Złe praktyki i antywzorce' } },
	],
];
