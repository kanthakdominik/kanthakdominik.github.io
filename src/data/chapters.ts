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
	[
		{ dir: 'knowledge/camunda/camunda-8/architecture', title: { en: "Architecture", pl: 'Architektura' } },
		{ dir: 'knowledge/camunda/camunda-8/hub-and-modeler', title: { en: "Hub and modelling tools", pl: 'Hub i narzędzia modelowania' } },
		{ dir: 'knowledge/camunda/camunda-8/modelling', title: { en: "Modelling for Zeebe", pl: 'Modelowanie pod Zeebe' } },
		{ dir: 'knowledge/camunda/camunda-8/development', title: { en: "Development", pl: 'Programowanie' } },
		{ dir: 'knowledge/camunda/camunda-8/reliability', title: { en: "Errors and reliability", pl: 'Błędy i niezawodność' } },
		{ dir: 'knowledge/camunda/camunda-8/human-tasks', title: { en: "Human tasks", pl: 'Zadania ludzkie' } },
		{ dir: 'knowledge/camunda/camunda-8/integrations', title: { en: "Integrations", pl: 'Integracje' } },
		{ dir: 'knowledge/camunda/camunda-8/ai-agents', title: { en: "Agentic orchestration", pl: 'Agentic orchestration' } },
		{ dir: 'knowledge/camunda/camunda-8/operate', title: { en: "Operate", pl: 'Operate' } },
		{ dir: 'knowledge/camunda/camunda-8/optimize', title: { en: "Optimize", pl: 'Optimize' } },
		{ dir: 'knowledge/camunda/camunda-8/testing', title: { en: "Testing", pl: 'Testowanie' } },
		{ dir: 'knowledge/camunda/camunda-8/deployment', title: { en: "Deployment and operations", pl: 'Wdrożenie i utrzymanie' } },
		{ dir: 'knowledge/camunda/camunda-8/security', title: { en: "Security and multi-tenancy", pl: 'Bezpieczeństwo i multi-tenancy' } },
		{ dir: 'knowledge/camunda/camunda-8/good-practices', title: { en: "Good practices", pl: 'Dobre praktyki' } },
		{ dir: 'knowledge/camunda/camunda-8/whats-new', title: { en: "What's new", pl: 'Co nowego' } },
	],
	[
		{ dir: 'knowledge/camunda/camunda-7/architecture', title: { en: "Architecture", pl: 'Architektura' } },
		{ dir: 'knowledge/camunda/camunda-7/modelling', title: { en: "Modelling for Camunda 7", pl: 'Modelowanie pod Camundę 7' } },
		{ dir: 'knowledge/camunda/camunda-7/java', title: { en: "Java development", pl: 'Programowanie w Javie' } },
		{ dir: 'knowledge/camunda/camunda-7/transactions', title: { en: "Transactions and async", pl: 'Transakcje i asynchroniczność' } },
		{ dir: 'knowledge/camunda/camunda-7/human-tasks', title: { en: "Human tasks", pl: 'Zadania ludzkie' } },
		{ dir: 'knowledge/camunda/camunda-7/dmn', title: { en: "DMN in Camunda 7", pl: 'DMN w Camundzie 7' } },
		{ dir: 'knowledge/camunda/camunda-7/testing', title: { en: "Testing", pl: 'Testowanie' } },
		{ dir: 'knowledge/camunda/camunda-7/operations', title: { en: "Operations", pl: 'Utrzymanie' } },
		{ dir: 'knowledge/camunda/camunda-7/after-eol', title: { en: "After end of life", pl: 'Po końcu wsparcia' } },
	],
];
