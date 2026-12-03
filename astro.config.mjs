// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// User site (kanthakdominik.github.io) is served from the domain root, so no `base`.
export default defineConfig({
	site: 'https://kanthakdominik.github.io',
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
						'knowledge/bpmn/glossary',
						'knowledge/bpmn/dmn-feel',
					],
				},
				{
					label: 'Camunda',
					translations: { pl: 'Camunda' },
					items: [
						'knowledge/camunda',
						'knowledge/camunda/camunda-7',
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
					label: 'Courses',
					translations: { pl: 'Kursy' },
					items: [
						'courses',
						{
							label: 'Camunda 7 (PL)',
							translations: { pl: 'Camunda 7' },
							link: '/courses/camunda-7/',
						},
					],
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
