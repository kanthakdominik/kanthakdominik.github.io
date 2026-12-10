/**
 * Compares two BPMN files on the raw XML (DOMParser), element by element, by id.
 * Every element with an id is flattened into "path -> value" pairs (its attributes, its text and
 * everything nested in it, engine extensions included, but not nested flow elements, which are
 * compared on their own), so a changed retry count or timer value is reported, not only a new name.
 * The layout (DI bounds and waypoints) is compared separately: an element that only moved is
 * reported as "layout".
 */

const BPMN = 'http://www.omg.org/spec/BPMN/20100524/MODEL';
const BPMNDI = 'http://www.omg.org/spec/BPMN/20100524/DI';

export type ChangeKind = 'added' | 'removed' | 'changed' | 'layout';
export interface Detail { path: string; before?: string; after?: string }
export interface Change { id: string; kind: ChangeKind; type: string; name: string; details: Detail[]; drawn: boolean }

interface Side {
	semantic: Map<string, { type: string; name: string; flat: Map<string, string> }>;
	layout: Map<string, string>;
}

function prefixed(el: Element | Attr) {
	return el.prefix ? `${el.prefix}:${el.localName}` : el.localName;
}

function read(xml: string): Side {
	const doc = new DOMParser().parseFromString(xml, 'application/xml');
	if (doc.querySelector('parsererror')) throw new Error('XML');
	const layout = new Map<string, string>();
	for (const di of Array.from(doc.getElementsByTagNameNS(BPMNDI, '*'))) {
		if (di.localName !== 'BPMNShape' && di.localName !== 'BPMNEdge') continue;
		const ref = di.getAttribute('bpmnElement');
		if (!ref) continue;
		// Own bounds and waypoints only; label positions are ignored as noise.
		const parts: string[] = [];
		for (const c of Array.from(di.children)) {
			if (c.localName === 'Bounds' || c.localName === 'waypoint') parts.push(['x', 'y', 'width', 'height'].map((a) => c.getAttribute(a) ?? '').join(','));
		}
		if (di.getAttribute('isExpanded')) parts.push(`expanded=${di.getAttribute('isExpanded')}`);
		layout.set(ref, parts.join(' '));
	}
	const drawn = new Set(layout.keys());
	const semantic: Side['semantic'] = new Map();
	const flatten = (el: Element, path: string, out: Map<string, string>) => {
		for (const a of Array.from(el.attributes)) {
			if (a.name === 'id' || a.name.startsWith('xmlns')) continue;
			out.set(`${path}@${prefixed(a)}`, a.value);
		}
		const text = Array.from(el.childNodes).filter((n) => n.nodeType === 3 || n.nodeType === 4).map((n) => n.textContent).join('').trim();
		if (text) out.set(`${path}#text`, text);
		const seen: Record<string, number> = {};
		for (const c of Array.from(el.children)) {
			if (c.namespaceURI === BPMN && (c.localName === 'incoming' || c.localName === 'outgoing')) continue;
			const cid = c.getAttribute('id');
			if (cid && drawn.has(cid)) continue;
			const name = prefixed(c);
			const key = c.getAttribute('key') ?? c.getAttribute('target') ?? c.getAttribute('name') ?? null;
			seen[name] = (seen[name] ?? 0) + 1;
			const step = key !== null ? `${name}[${key}]` : seen[name] > 1 ? `${name}[${seen[name]}]` : name;
			flatten(c, path ? `${path}/${step}` : step, out);
		}
	};
	for (const el of Array.from(doc.getElementsByTagNameNS(BPMN, '*'))) {
		const id = el.getAttribute('id');
		if (!id) continue;
		// Event definitions and similar parts are compared as part of their element.
		if (!drawn.has(id) && el.parentElement && el.parentElement.namespaceURI === BPMN && el.parentElement.localName !== 'definitions') continue;
		if (el.localName === 'definitions') continue;
		const flat = new Map<string, string>();
		flatten(el, '', flat);
		semantic.set(id, { type: el.localName, name: el.getAttribute('name') ?? '', flat });
	}
	return { semantic, layout };
}

export function diffBpmn(beforeXml: string, afterXml: string): Change[] {
	const a = read(beforeXml);
	const b = read(afterXml);
	const out: Change[] = [];
	const clean = (p: string) => p.replace(/bpmn:extensionElements\//g, '').replace(/bpmn:/g, '').replace(/^@/, '').replace(/\/@/g, ' @').replace(/#text$/, '').replace(/\/$/, '') || 'value';
	for (const [id, x] of a.semantic) {
		const y = b.semantic.get(id);
		const drawn = a.layout.has(id) || b.layout.has(id);
		if (!y) {
			out.push({ id, kind: 'removed', type: x.type, name: x.name, details: [], drawn });
			continue;
		}
		const details: Detail[] = [];
		if (x.type !== y.type) details.push({ path: 'type', before: x.type, after: y.type });
		for (const k of new Set([...x.flat.keys(), ...y.flat.keys()])) {
			const before = x.flat.get(k);
			const after = y.flat.get(k);
			if (before !== after) details.push({ path: clean(k), before, after });
		}
		if (details.length) out.push({ id, kind: 'changed', type: y.type, name: y.name || x.name, details, drawn });
		else if ((a.layout.get(id) ?? '') !== (b.layout.get(id) ?? '')) out.push({ id, kind: 'layout', type: y.type, name: y.name, details: [], drawn });
	}
	for (const [id, y] of b.semantic) {
		if (!a.semantic.has(id)) out.push({ id, kind: 'added', type: y.type, name: y.name, details: [], drawn: b.layout.has(id) });
	}
	const order: Record<ChangeKind, number> = { added: 0, removed: 1, changed: 2, layout: 3 };
	return out.sort((p, q) => order[p.kind] - order[q.kind]);
}
