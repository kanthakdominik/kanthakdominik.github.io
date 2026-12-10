/**
 * Checks a BPMN file made for Camunda 7 and lists what has to change for Camunda 8.
 * Works on the raw XML (DOMParser), so it needs no Camunda moddle extensions.
 * Each finding names an element id, a rule key and a level:
 *   auto      the Diagram Converter translates it, but check the result
 *   review    a counterpart exists, but it behaves differently or needs a decision
 *   redesign  code or model has to change, there is no one-to-one counterpart
 * The texts for each rule live in the ModelChecker component (EN and PL).
 */

export type Level = 'auto' | 'review' | 'redesign';
export interface MigrationFinding {
	id: string;
	rule: string;
	level: Level;
	detail?: string;
}

const C7 = 'http://camunda.org/schema/1.0/bpmn';
const BPMN = 'http://www.omg.org/spec/BPMN/20100524/MODEL';

export function isCamunda7(xml: string) {
	return xml.includes(C7);
}

/** Rule key and level for camunda:* attributes, by local name. */
const ATTRS: Record<string, [string, Level]> = {
	asyncBefore: ['async', 'auto'],
	asyncAfter: ['async', 'auto'],
	exclusive: ['async', 'auto'],
	jobPriority: ['jobPriority', 'review'],
	taskPriority: ['jobPriority', 'review'],
	failedJobRetryTimeCycle: ['retries', 'review'],
	class: ['javaDelegate', 'redesign'],
	delegateExpression: ['javaDelegate', 'redesign'],
	expression: ['javaDelegate', 'redesign'],
	topic: ['externalTask', 'auto'],
	assignee: ['assignment', 'auto'],
	candidateUsers: ['assignment', 'auto'],
	candidateGroups: ['assignment', 'auto'],
	dueDate: ['taskSchedule', 'review'],
	followUpDate: ['taskSchedule', 'review'],
	priority: ['taskPriority', 'review'],
	formKey: ['formKey', 'review'],
	formRef: ['formRef', 'auto'],
	formRefBinding: ['latestBinding', 'review'],
	formRefVersion: ['latestBinding', 'review'],
	formHandlerClass: ['generatedForm', 'redesign'],
	calledElementBinding: ['latestBinding', 'review'],
	calledElementVersion: ['latestBinding', 'review'],
	calledElementVersionTag: ['latestBinding', 'review'],
	variableMappingClass: ['variableMappingCode', 'redesign'],
	variableMappingDelegateExpression: ['variableMappingCode', 'redesign'],
	decisionRef: ['decisionRef', 'auto'],
	decisionRefBinding: ['latestBinding', 'review'],
	decisionRefVersion: ['latestBinding', 'review'],
	decisionRefVersionTag: ['latestBinding', 'review'],
	mapDecisionResult: ['mapDecisionResult', 'review'],
	historyTimeToLive: ['historyTtl', 'auto'],
	candidateStarterGroups: ['starters', 'review'],
	candidateStarterUsers: ['starters', 'review'],
	versionTag: ['versionTag', 'auto'],
	collection: ['multiInstance', 'auto'],
	elementVariable: ['multiInstance', 'auto'],
	errorCodeVariable: ['errorVariables', 'review'],
	errorMessageVariable: ['errorVariables', 'review'],
	initiator: ['initiator', 'review'],
};

/** Rule key and level for camunda:* extension elements, by local name. */
const EXT: Record<string, [string, Level]> = {
	inputOutput: ['inputOutput', 'review'],
	in: ['callVariables', 'auto'],
	out: ['callVariables', 'auto'],
	executionListener: ['executionListener', 'redesign'],
	taskListener: ['taskListener', 'redesign'],
	formData: ['generatedForm', 'redesign'],
	properties: ['properties', 'auto'],
	connector: ['connector', 'redesign'],
	errorEventDefinition: ['errorExpression', 'review'],
	field: ['fieldInjection', 'redesign'],
	failedJobRetryTimeCycle: ['retries', 'review'],
};

export function checkMigration(xml: string): MigrationFinding[] {
	const doc = new DOMParser().parseFromString(xml, 'application/xml');
	if (doc.querySelector('parsererror')) throw new Error('XML');
	const out: MigrationFinding[] = [];
	const seen = new Set<string>();
	const add = (id: string, rule: string, level: Level, detail?: string) => {
		const key = `${id}|${rule}`;
		if (seen.has(key)) return;
		seen.add(key);
		out.push({ id, rule, level, detail });
	};
	/** The nearest BPMN ancestor with an id, which is what the diagram can highlight. */
	const owner = (el: Element): string => {
		let e: Element | null = el;
		while (e) {
			if (e.namespaceURI === BPMN && e.getAttribute('id') && e.localName !== 'extensionElements') {
				if (/EventDefinition$|^(multiInstanceLoopCharacteristics|standardLoopCharacteristics|conditionExpression|completionCondition)$/.test(e.localName)) {
					e = e.parentElement;
					continue;
				}
				return e.getAttribute('id')!;
			}
			e = e.parentElement;
		}
		return '';
	};

	for (const el of Array.from(doc.getElementsByTagName('*'))) {
		if (el.namespaceURI === BPMN) {
			for (const attr of Array.from(el.attributes)) {
				if (attr.namespaceURI !== C7) continue;
				let entry = ATTRS[attr.localName];
				if (attr.localName === 'type' && attr.value === 'external') entry = ['externalTask', 'auto'];
				if (attr.localName === 'resultVariable') {
					if (el.localName === 'scriptTask') continue;
					entry = el.localName === 'businessRuleTask' ? ['decisionRef', 'auto'] : ['javaDelegate', 'redesign'];
				}
				if (!entry) continue;
				add(owner(el), entry[0], entry[1], `camunda:${attr.localName}="${attr.value}"`);
				if (entry[0] !== 'javaDelegate' && /[$#]\{/.test(attr.value)) add(owner(el), 'juel', 'review', attr.value);
			}
			const name = el.localName;
			const id = owner(el);
			if (name === 'transaction') add(id, 'transaction', 'redesign');
			if (name === 'complexGateway') add(id, 'complexGateway', 'redesign');
			if (name === 'cancelEventDefinition') add(id, 'cancelEvent', 'redesign');
			if (name === 'standardLoopCharacteristics') add(id, 'standardLoop', 'redesign');
			if (name === 'loopCardinality') add(id, 'loopCardinality', 'review', el.textContent?.trim());
			if (name === 'scriptTask') {
				const format = (el.getAttribute('scriptFormat') || '').toLowerCase();
				if (format && format !== 'feel') add(id, 'script', 'redesign', `scriptFormat="${format}"`);
			}
			if ((name === 'conditionExpression' || name === 'completionCondition') && /[$#]\{/.test(el.textContent ?? '')) {
				add(id, 'juel', 'review', el.textContent!.trim());
			}
			if (name === 'messageEventDefinition') {
				const host = el.parentElement!;
				if (host.localName !== 'startEvent' && !host.localName.startsWith('end') && !host.localName.includes('Throw')) add(owner(host), 'correlation', 'review');
			}
			if (name === 'receiveTask') add(id, 'correlation', 'review');
		} else if (el.namespaceURI === C7) {
			const entry = EXT[el.localName];
			if (entry) add(owner(el), entry[0], entry[1], `camunda:${el.localName}`);
			if (el.localName === 'inputParameter' || el.localName === 'outputParameter') {
				if (/[$#]\{/.test(el.textContent ?? '')) add(owner(el), 'juel', 'review', el.textContent!.trim());
				if (Array.from(el.children).some((c) => c.localName === 'script')) add(owner(el), 'scriptMapping', 'redesign');
			}
		}
	}
	return out;
}
