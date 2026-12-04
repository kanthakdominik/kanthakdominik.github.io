// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// User site (kanthakdominik.github.io) is served from the domain root, so no `base`.
export default defineConfig({
	site: 'https://kanthakdominik.github.io',
	// The Courses section was folded into Camunda 7; keep the old URLs working.
	redirects: {
		'/courses/': '/knowledge/camunda/camunda-7/',
		'/courses/camunda-7/': '/knowledge/camunda/camunda-7/course/',
		'/pl/courses/': '/pl/knowledge/camunda/camunda-7/',
		'/pl/courses/camunda-7/': '/knowledge/camunda/camunda-7/course/',
		// Starlight prefixes sidebar links with /pl/ on Polish pages, but the course is one
		// shared file, so send the Polish path to it.
		'/pl/knowledge/camunda/camunda-7/course/': '/knowledge/camunda/camunda-7/course/',
	},
	integrations: [
		starlight({
			title: 'BPMN & Camunda',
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
			customCss: ['./src/styles/theme.css'],
			components: {
				PageTitle: './src/components/overrides/PageTitle.astro',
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
						'knowledge/bpmn/dmn-feel',
					],
				},
				{
					label: 'Camunda',
					translations: { pl: 'Camunda' },
					items: [
						'knowledge/camunda',
						{
							label: 'Camunda 7',
							translations: { pl: 'Camunda 7' },
							items: [
								'knowledge/camunda/camunda-7',
								{
									label: 'Course (in Polish)',
									translations: { pl: 'Kurs' },
									link: '/knowledge/camunda/camunda-7/course/',
								},
							],
						},
						{
							label: 'Camunda 8',
							translations: { pl: 'Camunda 8' },
							items: [{ autogenerate: { directory: 'knowledge/camunda/camunda-8' } }],
						},
						'knowledge/camunda/migration',
						'knowledge/camunda/advanced',
					],
				},
				{
					label: 'Other engines',
					translations: { pl: 'Inne silniki' },
					items: [{ autogenerate: { directory: 'knowledge/engines' } }],
				},
				{
					label: 'Playground',
					translations: { pl: 'Playground' },
					items: [{ autogenerate: { directory: 'playground' } }],
				},
				{
					label: 'Blog',
					translations: { pl: 'Blog' },
					items: [{ autogenerate: { directory: 'blog' } }],
				},
			],
		}),
	],
});
