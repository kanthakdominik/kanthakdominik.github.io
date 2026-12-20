// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// User site (kanthakdominik.github.io) is served from the domain root, so no `base`.
export default defineConfig({
	site: 'https://kanthakdominik.github.io',
	// The Courses section was folded into Camunda 7; keep the old URLs working.
	redirects: {
		// Courses are their own module since 2026-12-09 (/courses/); the old course URLs inside
		// the Camunda section point there.
		'/knowledge/camunda/camunda-7/course/': '/courses/camunda-7/',
		'/knowledge/camunda/camunda-8/course/': '/courses/camunda-8/',
		'/pl/knowledge/camunda/camunda-7/course/': '/pl/courses/camunda-7/',
		'/pl/knowledge/camunda/camunda-8/course/': '/pl/courses/camunda-8/',
		// Placeholders replaced by the Camunda section skeleton (2026-12-04).
		'/knowledge/bpmn/dmn-feel/': '/knowledge/camunda/dmn/',
		'/pl/knowledge/bpmn/dmn-feel/': '/pl/knowledge/camunda/dmn/',
		'/knowledge/camunda/advanced/': '/knowledge/camunda/camunda-8/',
		'/pl/knowledge/camunda/advanced/': '/pl/knowledge/camunda/camunda-8/',
		'/knowledge/camunda/camunda-8/zeebe/': '/knowledge/camunda/camunda-8/architecture/',
		'/pl/knowledge/camunda/camunda-8/zeebe/': '/pl/knowledge/camunda/camunda-8/architecture/',
		'/knowledge/camunda/camunda-8/tasklist/': '/knowledge/camunda/camunda-8/human-tasks/',
		'/pl/knowledge/camunda/camunda-8/tasklist/': '/pl/knowledge/camunda/camunda-8/human-tasks/',
		'/knowledge/camunda/camunda-8/connectors/': '/knowledge/camunda/camunda-8/integrations/',
		'/pl/knowledge/camunda/camunda-8/connectors/': '/pl/knowledge/camunda/camunda-8/integrations/',
		'/knowledge/camunda/camunda-8/job-workers/': '/knowledge/camunda/camunda-8/development/',
		'/pl/knowledge/camunda/camunda-8/job-workers/': '/pl/knowledge/camunda/camunda-8/development/',
		// Blog put on hold and removed (2026-12-17).
		'/blog/': '/',
		'/pl/blog/': '/pl/',
	},
	integrations: [
		starlight({
			title: 'Dominik Kanthak',
			logo: { src: './src/assets/logo-dk.svg', alt: 'DK' },
			description:
				'Process automation with BPMN, DMN and Camunda: notes, patterns, engine comparisons and interactive tools.',
			defaultLocale: 'root',
			locales: {
				root: { label: 'English', lang: 'en' },
				pl: { label: 'Polski', lang: 'pl' },
			},
			social: [
				{ icon: 'github', label: 'GitHub', href: 'https://github.com/kanthakdominik' },
			],
			editLink: {
				baseUrl: 'https://github.com/kanthakdominik/kanthakdominik.github.io/edit/main/',
			},
			lastUpdated: true,
			routeMiddleware: './src/routeData.ts',
			customCss: ['./src/styles/theme.css'],
			components: {
				PageTitle: './src/components/overrides/PageTitle.astro',
				Hero: './src/components/overrides/Hero.astro',
				Sidebar: './src/components/overrides/Sidebar.astro',
			},
			sidebar: [
				{
					label: 'BPMN',
					translations: { pl: 'BPMN' },
					items: [
						'knowledge/bpmn',
						{
							label: 'Introduction',
							translations: { pl: 'Wprowadzenie' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/introduction' } }],
						},
						{
							label: 'Fundamentals',
							translations: { pl: 'Podstawy' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/fundamentals' } }],
						},
						{
							label: 'Events',
							translations: { pl: 'Zdarzenia' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/events' } }],
						},
						{
							label: 'Activities',
							translations: { pl: 'Czynności' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/activities' } }],
						},
						{
							label: 'Gateways',
							translations: { pl: 'Bramki' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/gateways' } }],
						},
						{
							label: 'Participants and collaboration',
							translations: { pl: 'Uczestnicy i współpraca' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/collaboration' } }],
						},
						{
							label: 'Data and artifacts',
							translations: { pl: 'Dane i artefakty' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/data' } }],
						},
						{
							label: 'Execution semantics',
							translations: { pl: 'Semantyka wykonania' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/execution' } }],
						},
						{
							label: 'Choreographies and conversations',
							translations: { pl: 'Choreografie i konwersacje' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/choreography' } }],
						},
						{
							label: 'Patterns',
							translations: { pl: 'Wzorce' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/patterns' } }],
						},
						{
							label: 'Good practices',
							translations: { pl: 'Dobre praktyki' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/good-practices' } }],
						},
						{
							label: 'Bad practices and anti-patterns',
							translations: { pl: 'Złe praktyki i antywzorce' },
							items: [{ autogenerate: { directory: 'knowledge/bpmn/anti-patterns' } }],
						},
						'knowledge/bpmn/glossary',
					],
				},
				{
					label: 'Camunda',
					translations: { pl: 'Camunda' },
					items: [
						'knowledge/camunda',
						'knowledge/camunda/versions',
						'knowledge/camunda/comparison',
						'knowledge/camunda/decision-guide',
						{
							label: 'Company and products',
							translations: { pl: 'Firma i produkty' },
							items: [{ autogenerate: { directory: 'knowledge/camunda/platform' } }],
						},
						{
							label: 'Adopting Camunda',
							translations: { pl: 'Wdrażanie w organizacji' },
							items: [{ autogenerate: { directory: 'knowledge/camunda/adoption' } }],
						},
						{
							label: 'Camunda 7',
							translations: { pl: 'Camunda 7' },
							items: [
								'knowledge/camunda/camunda-7',
								{
									label: 'Architecture',
									translations: { pl: 'Architektura' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-7/architecture' } }],
								},
								{
									label: 'Modelling for Camunda 7',
									translations: { pl: 'Modelowanie pod Camundę 7' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-7/modelling' } }],
								},
								{
									label: 'Java development',
									translations: { pl: 'Programowanie w Javie' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-7/java' } }],
								},
								{
									label: 'Transactions and async',
									translations: { pl: 'Transakcje i asynchroniczność' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-7/transactions' } }],
								},
								{
									label: 'Human tasks',
									translations: { pl: 'Zadania ludzkie' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-7/human-tasks' } }],
								},
								{
									label: 'DMN in Camunda 7',
									translations: { pl: 'DMN w Camundzie 7' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-7/dmn' } }],
								},
								{
									label: 'Testing',
									translations: { pl: 'Testowanie' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-7/testing' } }],
								},
								{
									label: 'Operations',
									translations: { pl: 'Utrzymanie' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-7/operations' } }],
								},
								{
									label: 'After end of life',
									translations: { pl: 'Po końcu wsparcia' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-7/after-eol' } }],
								},
							],
						},
						{
							label: 'Camunda 8',
							translations: { pl: 'Camunda 8' },
							items: [
								'knowledge/camunda/camunda-8',
								{
									label: 'Architecture',
									translations: { pl: 'Architektura' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/architecture' } }],
								},
								{
									label: 'Hub and modelling tools',
									translations: { pl: 'Hub i narzędzia modelowania' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/hub-and-modeler' } }],
								},
								{
									label: 'Modelling for Zeebe',
									translations: { pl: 'Modelowanie pod Zeebe' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/modelling' } }],
								},
								{
									label: 'Development',
									translations: { pl: 'Programowanie' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/development' } }],
								},
								{
									label: 'Errors and reliability',
									translations: { pl: 'Błędy i niezawodność' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/reliability' } }],
								},
								{
									label: 'Human tasks',
									translations: { pl: 'Zadania ludzkie' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/human-tasks' } }],
								},
								{
									label: 'Integrations',
									translations: { pl: 'Integracje' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/integrations' } }],
								},
								{
									label: 'Agentic orchestration',
									translations: { pl: 'Agentic orchestration' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/ai-agents' } }],
								},
								{
									label: 'Operate',
									translations: { pl: 'Operate' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/operate' } }],
								},
								{
									label: 'Optimize',
									translations: { pl: 'Optimize' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/optimize' } }],
								},
								{
									label: 'Testing',
									translations: { pl: 'Testowanie' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/testing' } }],
								},
								{
									label: 'Deployment and operations',
									translations: { pl: 'Wdrożenie i utrzymanie' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/deployment' } }],
								},
								{
									label: 'Security and multi-tenancy',
									translations: { pl: 'Bezpieczeństwo i multi-tenancy' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/security' } }],
								},
								{
									label: 'Good practices',
									translations: { pl: 'Dobre praktyki' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/good-practices' } }],
								},
								{
									label: 'What\'s new',
									translations: { pl: 'Co nowego' },
									items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8/whats-new' } }],
								},
							],
						},
						{
							label: 'Migrating 7 → 8',
							translations: { pl: 'Migracja 7 → 8' },
							items: [{ autogenerate: { directory: 'knowledge/camunda/migration' } }],
						},
						{
							label: 'DMN',
							translations: { pl: 'DMN' },
							items: [{ autogenerate: { directory: 'knowledge/camunda/dmn' } }],
						},
						{
							label: 'FEEL',
							translations: { pl: 'FEEL' },
							items: [{ autogenerate: { directory: 'knowledge/camunda/feel' } }],
						},
						'knowledge/camunda/interview-questions',
						'knowledge/camunda/cheat-sheets',
						'knowledge/camunda/glossary',
					],
				},
				{
					label: 'Other engines',
					translations: { pl: 'Inne silniki' },
					items: [{ autogenerate: { directory: 'knowledge/engines' } }],
				},
				{
					label: 'AI in processes',
					translations: { pl: 'AI w procesach' },
					items: [{ autogenerate: { directory: 'knowledge/ai-in-processes' } }],
				},
				{
					label: 'AI at work',
					translations: { pl: 'AI w pracy z procesami' },
					items: [{ autogenerate: { directory: 'knowledge/ai-at-work' } }],
				},
				{
					label: 'Courses',
					translations: { pl: 'Kursy' },
					items: [
						'courses',
						{ label: 'Camunda 8 course', translations: { pl: 'Kurs Camunda 8' }, link: '/courses/camunda-8/' },
						{ label: 'Camunda 7 course', translations: { pl: 'Kurs Camunda 7' }, link: '/courses/camunda-7/' },
						{ label: 'Camunda 7 → Operaton / CIB seven', translations: { pl: 'Camunda 7 → Operaton / CIB seven' }, link: '/courses/camunda-7-forks/' },
						{ label: 'Flowable course', translations: { pl: 'Kurs Flowable' }, link: '/courses/flowable/' },
						{ label: 'Temporal course', translations: { pl: 'Kurs Temporal' }, link: '/courses/temporal/' },
						{ label: 'jBPM course', translations: { pl: 'Kurs jBPM' }, link: '/courses/jbpm/' },
					],
				},
				{
					label: 'Playground',
					translations: { pl: 'Playground' },
					items: [{ autogenerate: { directory: 'playground' } }],
				},
			],
		}),
	],
});
