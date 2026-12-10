/**
 * Reads a BPMN file (raw XML through DOMParser) and lists what a developer or reviewer needs to
 * know about it: job types and other implementations, user tasks, messages, errors, escalations
 * and signals, timers, called processes and decisions, and a map of process variables showing
 * which elements write and which read each one. Works for Camunda 8 (zeebe:) and Camunda 7
 * (camunda:) files; plain BPMN gives the parts that the standard itself defines.
 */

const BPMN = 'http://www.omg.org/spec/BPMN/20100524/MODEL';
const ZEEBE = 'http://camunda.org/schema/zeebe/1.0';
const C7 = 'http://camunda.org/schema/1.0/bpmn';

export interface Job { impl: string; kind: 'jobType' | 'class' | 'delegateExpression' | 'expression' | 'topic' | 'connector'; ids: string[]; retries?: string }
export interface UserTask { id: string; assignee?: string; candidates?: string; form?: string; due?: string; kind: 'camunda' | 'job' | 'c7' | 'plain' }
export interface Message { name: string; key?: string; catchers: string[]; throwers: string[] }
export interface Signalish { kind: 'error' | 'escalation' | 'signal'; name: string; code?: string; throwers: string[]; catchers: string[] }
export interface Timer { id: string; kind: 'timeDate' | 'timeDuration' | 'timeCycle' | 'none'; value: string }
export interface Call { id: string; kind: 'process' | 'decision'; target: string; detail?: string }
export interface Variable { name: string; writes: string[]; reads: string[]; local: boolean }

export interface Inventory {
	names: Record<string, string>;
	jobs: Job[];
	userTasks: UserTask[];
	messages: Message[];
	signals: Signalish[];
	timers: Timer[];
	calls: Call[];
	variables: Variable[];
}

const FEEL_WORDS = new Set(
	'true false null and or not if then else for in return some every satisfies between instance of function context list date time duration'.split(' '),
);
const JUEL_WORDS = new Set('true false null empty not and or eq ne lt gt le ge div mod instanceof execution task'.split(' '));

/** Root names of the variables an expression reads. FEEL expressions start with "=", JUEL ones use ${...}. */
export function readsOf(expr: string | null | undefined): string[] {
	if (!expr) return [];
	const text = expr.trim();
	let parts: string[] = [];
	let words = FEEL_WORDS;
	if (/[$#]\{/.test(text)) {
		parts = Array.from(text.matchAll(/[$#]\{([^}]*)\}/g), (m) => m[1]);
		words = JUEL_WORDS;
	} else if (text.startsWith('=')) {
		parts = [text.slice(1)];
	} else return [];
	const out = new Set<string>();
	for (const p of parts) {
		// Drop string literals, then take identifiers that are not after a dot and not function calls.
		const clean = p.replace(/"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'/g, ' ');
		for (const m of clean.matchAll(/(^|[^.\w])([A-Za-z_][\w]*)(\s*\()?/g)) {
			if (m[3] || words.has(m[2]) || /^\d/.test(m[2])) continue;
			out.add(m[2]);
		}
	}
	return [...out];
}

export function buildInventory(xml: string): Inventory {
	const doc = new DOMParser().parseFromString(xml, 'application/xml');
	if (doc.querySelector('parsererror')) throw new Error('XML');
	const all = Array.from(doc.getElementsByTagName('*'));
	const bpmn = (local: string) => all.filter((e) => e.namespaceURI === BPMN && e.localName === local);
	const kids = (el: Element, ns: string, local: string) => Array.from(el.getElementsByTagNameNS(ns, local));
	const c7 = (el: Element, name: string) => el.getAttributeNS(C7, name) ?? undefined;

	const names: Record<string, string> = {};
	for (const e of all) {
		const id = e.getAttribute('id');
		if (id && e.namespaceURI === BPMN) names[id] = e.getAttribute('name')?.trim() || id;
	}
	/** Nearest flow element with an id: the thing on the canvas. */
	const owner = (el: Element): string => {
		let e: Element | null = el;
		while (e) {
			if (e.namespaceURI === BPMN && e.getAttribute('id') && !/EventDefinition$|^(extensionElements|conditionExpression|multiInstanceLoopCharacteristics)$/.test(e.localName)) return e.getAttribute('id')!;
			e = e.parentElement;
		}
		return '';
	};

	// Jobs and other implementations.
	const jobs = new Map<string, Job>();
	const addJob = (key: string, kind: Job['kind'], id: string, retries?: string) => {
		const k = `${kind}|${key}`;
		const j = jobs.get(k) ?? { impl: key, kind, ids: [], retries };
		if (!j.ids.includes(id)) j.ids.push(id);
		jobs.set(k, j);
	};
	for (const td of kids(doc.documentElement, ZEEBE, 'taskDefinition')) {
		const id = owner(td);
		addJob(td.getAttribute('type') ?? '?', 'jobType', id, td.getAttribute('retries') ?? undefined);
	}
	for (const e of all.filter((e) => e.namespaceURI === BPMN)) {
		const id = e.getAttribute('id');
		if (!id) continue;
		for (const kind of ['class', 'delegateExpression', 'expression'] as const) {
			const v = c7(e, kind);
			if (v && e.localName !== 'sequenceFlow') addJob(v, kind, id);
		}
		if (c7(e, 'type') === 'external' && c7(e, 'topic')) addJob(c7(e, 'topic')!, 'topic', id);
	}
	for (const con of kids(doc.documentElement, C7, 'connectorId')) addJob(con.textContent?.trim() ?? '?', 'connector', owner(con));

	// User tasks.
	const userTasks: UserTask[] = bpmn('userTask').map((u) => {
		const id = u.getAttribute('id')!;
		const z = kids(u, ZEEBE, 'assignmentDefinition')[0];
		const form = kids(u, ZEEBE, 'formDefinition')[0];
		const sched = kids(u, ZEEBE, 'taskSchedule')[0];
		const isCamunda = kids(u, ZEEBE, 'userTask').length > 0;
		if (z || form || sched || isCamunda) {
			const cands = [z?.getAttribute('candidateGroups') && `groups: ${z.getAttribute('candidateGroups')}`, z?.getAttribute('candidateUsers') && `users: ${z.getAttribute('candidateUsers')}`].filter(Boolean).join('; ');
			return {
				id, kind: isCamunda ? 'camunda' : 'job',
				assignee: z?.getAttribute('assignee') ?? undefined,
				candidates: cands || undefined,
				form: form?.getAttribute('formId') ?? form?.getAttribute('externalReference') ?? form?.getAttribute('formKey') ?? undefined,
				due: sched?.getAttribute('dueDate') ?? undefined,
			};
		}
		const cands = [c7(u, 'candidateGroups') && `groups: ${c7(u, 'candidateGroups')}`, c7(u, 'candidateUsers') && `users: ${c7(u, 'candidateUsers')}`].filter(Boolean).join('; ');
		const anyC7 = Array.from(u.attributes).some((a) => a.namespaceURI === C7);
		return { id, kind: anyC7 ? 'c7' : 'plain', assignee: c7(u, 'assignee'), candidates: cands || undefined, form: c7(u, 'formKey') ?? c7(u, 'formRef'), due: c7(u, 'dueDate') };
	});

	// Messages.
	const isThrow = (host: Element) => /^(endEvent|intermediateThrowEvent|sendTask)$/.test(host.localName);
	const messages: Message[] = bpmn('message').map((m) => {
		const mid = m.getAttribute('id');
		const key = kids(m, ZEEBE, 'subscription')[0]?.getAttribute('correlationKey') ?? undefined;
		const users = all.filter((e) => e.namespaceURI === BPMN && e.getAttribute('messageRef') === mid);
		const catchers: string[] = [], throwers: string[] = [];
		for (const u of users) {
			const host = u.localName === 'messageEventDefinition' ? u.parentElement! : u;
			const id = owner(host);
			if (u.localName === 'messageFlow') continue;
			(isThrow(host) ? throwers : catchers).push(id);
		}
		return { name: m.getAttribute('name') || mid || '?', key, catchers, throwers };
	});

	// Errors, escalations, signals.
	const signals: Signalish[] = [];
	for (const [kind, ref, codeAttr] of [['error', 'errorRef', 'errorCode'], ['escalation', 'escalationRef', 'escalationCode'], ['signal', 'signalRef', '']] as const) {
		for (const d of bpmn(kind)) {
			const did = d.getAttribute('id');
			const throwers: string[] = [], catchers: string[] = [];
			for (const def of bpmn(`${kind}EventDefinition`).filter((x) => x.getAttribute(ref) === did)) {
				const host = def.parentElement!;
				(isThrow(host) ? throwers : catchers).push(owner(host));
			}
			signals.push({ kind, name: d.getAttribute('name') || did || '?', code: codeAttr ? d.getAttribute(codeAttr) ?? undefined : undefined, throwers, catchers });
		}
		// Catch-all definitions without a reference ("any error").
		const any = bpmn(`${kind}EventDefinition`).filter((x) => !x.getAttribute(ref));
		if (any.length) signals.push({ kind, name: '*', throwers: [], catchers: any.map((x) => owner(x.parentElement!)) });
	}

	// Timers.
	const timers: Timer[] = bpmn('timerEventDefinition').map((t) => {
		const v = Array.from(t.children).find((c) => /^time(Date|Duration|Cycle)$/.test(c.localName));
		return { id: owner(t.parentElement!), kind: (v?.localName as Timer['kind']) ?? 'none', value: v?.textContent?.trim() ?? '' };
	});

	// Called processes and decisions.
	const calls: Call[] = [];
	for (const ca of bpmn('callActivity')) {
		const id = ca.getAttribute('id')!;
		const z = kids(ca, ZEEBE, 'calledElement')[0];
		if (z) calls.push({ id, kind: 'process', target: z.getAttribute('processId') ?? '?', detail: z.getAttribute('bindingType') ?? undefined });
		else calls.push({ id, kind: 'process', target: ca.getAttribute('calledElement') ?? '?', detail: c7(ca, 'calledElementBinding') });
	}
	for (const br of bpmn('businessRuleTask')) {
		const id = br.getAttribute('id')!;
		const z = kids(br, ZEEBE, 'calledDecision')[0];
		if (z) calls.push({ id, kind: 'decision', target: z.getAttribute('decisionId') ?? '?', detail: z.getAttribute('resultVariable') ? `→ ${z.getAttribute('resultVariable')}` : undefined });
		else if (c7(br, 'decisionRef')) calls.push({ id, kind: 'decision', target: c7(br, 'decisionRef')!, detail: c7(br, 'resultVariable') ? `→ ${c7(br, 'resultVariable')}` : undefined });
	}

	// Variables: who writes, who reads.
	const vars = new Map<string, Variable>();
	const v = (name: string) => {
		const x = vars.get(name) ?? { name, writes: [], reads: [], local: false };
		vars.set(name, x);
		return x;
	};
	const write = (name: string | null | undefined, id: string, local = false) => {
		if (!name || !id) return;
		const root = name.split('.')[0].trim();
		if (!root) return;
		const x = v(root);
		if (!x.writes.includes(id)) x.writes.push(id);
		if (local && !x.reads.length) x.local = true;
	};
	const read = (expr: string | null | undefined, id: string) => {
		if (!id) return;
		for (const n of readsOf(expr)) {
			const x = v(n);
			if (!x.reads.includes(id)) x.reads.push(id);
		}
	};
	const localTargets = new Set<string>();
	for (const e of all) {
		const id = () => owner(e);
		if (e.namespaceURI === ZEEBE) {
			switch (e.localName) {
				case 'input':
					read(e.getAttribute('source'), id());
					localTargets.add(`${id()}|${e.getAttribute('target')}`);
					break;
				case 'output':
					read(e.getAttribute('source'), id());
					write(e.getAttribute('target'), id());
					break;
				case 'calledDecision':
				case 'script':
					write(e.getAttribute('resultVariable'), id());
					read(e.getAttribute('expression'), id());
					break;
				case 'loopCharacteristics':
					read(e.getAttribute('inputCollection'), id());
					read(e.getAttribute('outputElement'), id());
					write(e.getAttribute('outputCollection'), id());
					break;
				case 'subscription':
					// The key belongs to the message; it is read by every element that waits for it.
					for (const m of messages.filter((m) => m.key === e.getAttribute('correlationKey'))) for (const c of m.catchers) read(m.key, c);
					break;
				case 'assignmentDefinition':
				case 'taskSchedule':
				case 'taskDefinition':
				case 'priorityDefinition':
				case 'jobPriorityDefinition':
				case 'calledElement':
				case 'formDefinition':
					for (const a of Array.from(e.attributes)) read(a.value, id());
					break;
			}
		} else if (e.namespaceURI === C7) {
			switch (e.localName) {
				case 'inputParameter':
					read(e.textContent, id());
					break;
				case 'outputParameter':
					read(e.textContent, id());
					write(e.getAttribute('name'), id());
					break;
				case 'in':
					read(e.getAttribute('sourceExpression') ?? (e.getAttribute('source') ? `\${${e.getAttribute('source')}}` : null), id());
					break;
				case 'out':
					write(e.getAttribute('target'), id());
					break;
			}
		} else if (e.namespaceURI === BPMN) {
			if (/^(conditionExpression|completionCondition|loopCardinality|timeDate|timeDuration|timeCycle)$/.test(e.localName)) read(e.textContent, owner(e.parentElement!));
			for (const a of Array.from(e.attributes)) {
				if (a.namespaceURI !== C7) continue;
				if (a.localName === 'resultVariable' || a.localName === 'initiator') write(a.value, owner(e));
				else if (a.localName === 'collection') read(a.value.startsWith('$') ? a.value : `\${${a.value}}`, owner(e));
				else if (a.localName === 'elementVariable') localTargets.add(`${owner(e)}|${a.value}`);
				else if (/^(assignee|candidateUsers|candidateGroups|dueDate|followUpDate|priority|taskPriority|jobPriority|calledElement|decisionRef)$/.test(a.localName)) read(a.value, owner(e));
			}
		}
	}
	// A variable that only exists as an input mapping or element variable is local to its element.
	for (const key of localTargets) {
		const [id, name] = key.split('|');
		const root = name?.split('.')[0];
		if (!root) continue;
		const x = v(root);
		if (!x.writes.includes(id)) x.writes.push(id);
		if (x.writes.every((w) => localTargets.has(`${w}|${root}`))) x.local = true;
	}
	for (const x of vars.values()) if (x.reads.some((r) => !x.writes.includes(r))) x.local = false;
	const variables = [...vars.values()].sort((a, b) => a.name.localeCompare(b.name));

	return { names, jobs: [...jobs.values()], userTasks, messages, signals, timers, calls, variables };
}
