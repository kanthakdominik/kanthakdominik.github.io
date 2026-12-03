"""Tiny helper for writing BPMN 2.0 files with DI (layout) for the knowledge-base pages.

Each diagram is described once with bilingual labels (N(en, pl)) and written twice:
<name>.bpmn (English labels) and <name>-pl.bpmn (Polish labels).
Coordinates are given by hand; check the result with render.js before committing.
"""
from xml.sax.saxutils import escape


def N(en, pl):
    return {'en': en, 'pl': pl}


SIZE = {
    'task': (100, 80), 'userTask': (100, 80), 'serviceTask': (100, 80), 'sendTask': (100, 80),
    'receiveTask': (100, 80), 'manualTask': (100, 80), 'scriptTask': (100, 80), 'businessRuleTask': (100, 80),
    'exclusiveGateway': (50, 50), 'parallelGateway': (50, 50), 'inclusiveGateway': (50, 50),
    'eventBasedGateway': (50, 50), 'subProcess': (350, 200), 'transaction': (350, 200), 'callActivity': (100, 80),
    'startEvent': (36, 36), 'endEvent': (36, 36), 'boundaryEvent': (36, 36),
    'intermediateCatchEvent': (36, 36), 'intermediateThrowEvent': (36, 36),
    'dataObjectReference': (36, 50), 'dataStoreReference': (50, 50),
}
EVENTS = {'startEvent', 'endEvent', 'boundaryEvent', 'intermediateCatchEvent', 'intermediateThrowEvent'}
GATEWAYS = {'exclusiveGateway', 'parallelGateway', 'inclusiveGateway', 'eventBasedGateway'}
DATA = {'dataObjectReference', 'dataStoreReference'}

HEAD = '''<?xml version="1.0" encoding="UTF-8"?>
<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL"
                  xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI"
                  xmlns:dc="http://www.omg.org/spec/DD/20100524/DC"
                  xmlns:di="http://www.omg.org/spec/DD/20100524/DI"
                  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                  id="Definitions_{id}"
                  targetNamespace="https://kanthakdominik.github.io/diagrams">
'''


def a(text):
    return escape(text, {'"': '&quot;'})


class Diagram:
    """nodes: dict(id, type, name=N(), x, y, [def], [attached], [interrupting], [lane], [default], [w,h], [lbl=(x,y,w)])
    flows: dict(id, src, tgt, wp=[...], [name], [lbl=(x,y,w)], [cond=True])
    msgflows: like flows; assocs: dict(id, src, tgt, wp, kind='data-in'|'data-out'|'plain')
    lanes: dict(id, name, bounds); pools: dict(id, name, bounds, [process=True])
    annotations: dict(id, text=N(), x, y, w, h); groups: dict(id, name=N(), x, y, w, h)
    """

    def __init__(self, did, nodes, flows, msgflows=(), assocs=(), lanes=(), pools=(), annotations=(), groups=()):
        self.did, self.nodes, self.flows = did, nodes, flows
        self.msgflows, self.assocs, self.lanes = list(msgflows), list(assocs), list(lanes)
        self.pools, self.annotations, self.groups = list(pools), list(annotations), list(groups)

    def xml(self, L):
        self._L = L
        d = self.did
        pid = f'Process_{d}'
        s = HEAD.format(id=d)
        for g in self.groups:
            s += f'  <bpmn:category id="Category_{g["id"]}">\n    <bpmn:categoryValue id="CV_{g["id"]}" value="{a(g["name"][L])}" />\n  </bpmn:category>\n'
        if self.pools:
            s += f'  <bpmn:collaboration id="Collab_{d}">\n'
            for p in self.pools:
                ref = f' processRef="{pid}"' if p.get('process') else ''
                s += f'    <bpmn:participant id="{p["id"]}" name="{a(p["name"][L])}"{ref} />\n'
            for m in self.msgflows:
                nm = f' name="{a(m["name"][L])}"' if m.get('name') else ''
                s += f'    <bpmn:messageFlow id="{m["id"]}"{nm} sourceRef="{m["src"]}" targetRef="{m["tgt"]}" />\n'
            s += '  </bpmn:collaboration>\n'
        s += f'  <bpmn:process id="{pid}" isExecutable="false">\n'
        if self.lanes:
            s += f'    <bpmn:laneSet id="LaneSet_{d}">\n'
            for ln in self.lanes:
                s += f'      <bpmn:lane id="{ln["id"]}" name="{a(ln["name"][L])}">\n'
                for n in self.nodes:
                    if n.get('lane') == ln['id']:
                        s += f'        <bpmn:flowNodeRef>{n["id"]}</bpmn:flowNodeRef>\n'
                s += '      </bpmn:lane>\n'
            s += '    </bpmn:laneSet>\n'
        s += self._elements(None, '    ')
        for t in self.annotations:
            s += f'    <bpmn:textAnnotation id="{t["id"]}">\n      <bpmn:text>{escape(t["text"][L])}</bpmn:text>\n    </bpmn:textAnnotation>\n'
        for x in self.assocs:
            if x.get('kind', 'plain') == 'plain':
                s += f'    <bpmn:association id="{x["id"]}" sourceRef="{x["src"]}" targetRef="{x["tgt"]}" />\n'
            elif x['kind'] == 'comp':
                s += f'    <bpmn:association id="{x["id"]}" associationDirection="One" sourceRef="{x["src"]}" targetRef="{x["tgt"]}" />\n'
        for g in self.groups:
            s += f'    <bpmn:group id="{g["id"]}" categoryValueRef="CV_{g["id"]}" />\n'
        s += '  </bpmn:process>\n'
        # ---- DI
        plane = f'Collab_{d}' if self.pools else pid
        s += f'  <bpmndi:BPMNDiagram id="Diagram_{d}">\n    <bpmndi:BPMNPlane id="Plane_{d}" bpmnElement="{plane}">\n'
        for p in self.pools + self.lanes:
            x, y, w, h = p['bounds']
            s += f'      <bpmndi:BPMNShape id="{p["id"]}_di" bpmnElement="{p["id"]}" isHorizontal="true">\n        <dc:Bounds x="{x}" y="{y}" width="{w}" height="{h}" />\n      </bpmndi:BPMNShape>\n'
        for g in self.groups:
            s += f'      <bpmndi:BPMNShape id="{g["id"]}_di" bpmnElement="{g["id"]}">\n        <dc:Bounds x="{g["x"]}" y="{g["y"]}" width="{g["w"]}" height="{g["h"]}" />\n'
            lx, ly, lw = g.get('lbl', (g['x'] + 10, g['y'] + 6, g['w'] - 20))
            s += f'        <bpmndi:BPMNLabel><dc:Bounds x="{lx}" y="{ly}" width="{lw}" height="14" /></bpmndi:BPMNLabel>\n      </bpmndi:BPMNShape>\n'
        for n in self.nodes:
            t = n['type']
            w, h = n.get('w'), n.get('h')
            if not w:
                w, h = SIZE[t]
            x, y = n['x'], n['y']
            extra = ' isMarkerVisible="true"' if t == 'exclusiveGateway' else ''
            if t in ('subProcess', 'transaction'):
                extra = ' isExpanded="true"'
            s += f'      <bpmndi:BPMNShape id="{n["id"]}_di" bpmnElement="{n["id"]}"{extra}>\n        <dc:Bounds x="{x}" y="{y}" width="{w}" height="{h}" />\n'
            if (t in EVENTS or t in GATEWAYS or t in DATA) and n.get('name'):
                if n.get('lbl'):
                    lx, ly, lw = n['lbl']
                else:
                    lw = 100
                    if t in GATEWAYS and not n.get('below'):
                        lx, ly = x + w / 2 - lw / 2, y - 24
                    elif t == 'boundaryEvent':
                        lx, ly = x - lw - 2, y + 24
                    else:
                        lx, ly = x + w / 2 - lw / 2, y + h + 6
                s += f'        <bpmndi:BPMNLabel><dc:Bounds x="{lx:.0f}" y="{ly:.0f}" width="{lw}" height="27" /></bpmndi:BPMNLabel>\n'
            s += '      </bpmndi:BPMNShape>\n'
        for t in self.annotations:
            s += f'      <bpmndi:BPMNShape id="{t["id"]}_di" bpmnElement="{t["id"]}">\n        <dc:Bounds x="{t["x"]}" y="{t["y"]}" width="{t["w"]}" height="{t["h"]}" />\n      </bpmndi:BPMNShape>\n'
        for f in self.flows + self.msgflows + self.assocs:
            s += f'      <bpmndi:BPMNEdge id="{f["id"]}_di" bpmnElement="{f["id"]}">\n'
            for px, py in f['wp']:
                s += f'        <di:waypoint x="{px}" y="{py}" />\n'
            if f.get('name') and f.get('lbl'):
                lx, ly, lw = f['lbl']
                s += f'        <bpmndi:BPMNLabel><dc:Bounds x="{lx}" y="{ly}" width="{lw}" height="14" /></bpmndi:BPMNLabel>\n'
            s += '      </bpmndi:BPMNEdge>\n'
        s += '    </bpmndi:BPMNPlane>\n  </bpmndi:BPMNDiagram>\n</bpmn:definitions>\n'
        return s

    def _elements(self, parent, ind):
        """Flow elements and sequence flows of one container (process, sub-process or transaction)."""
        L = self._L
        out = ''
        kids = [n for n in self.nodes if n.get('parent') == parent]
        ids = {n['id'] for n in kids}
        for n in kids:
            t = n['type']
            if t == 'dataObjectReference':
                out += f'{ind}<bpmn:dataObject id="{n["id"]}_obj" />\n'
                out += f'{ind}<bpmn:dataObjectReference id="{n["id"]}" name="{a(n["name"][L])}" dataObjectRef="{n["id"]}_obj" />\n'
                continue
            if t == 'dataStoreReference':
                out += f'{ind}<bpmn:dataStoreReference id="{n["id"]}" name="{a(n["name"][L])}" />\n'
                continue
            attrs = f'id="{n["id"]}"'
            if n.get('name'):
                attrs += f' name="{a(n["name"][L])}"'
            if t == 'boundaryEvent':
                attrs += f' attachedToRef="{n["attached"]}"'
                if n.get('interrupting') is False:
                    attrs += ' cancelActivity="false"'
            if t == 'startEvent' and n.get('interrupting') is False:
                attrs += ' isInterrupting="false"'
            if n.get('triggered'):
                attrs += ' triggeredByEvent="true"'
            if n.get('compensation'):
                attrs += ' isForCompensation="true"'
            if n.get('default'):
                attrs += f' default="{n["default"]}"'
            i2 = ind + '  '
            body = ''.join(f'{i2}<bpmn:incoming>{f["id"]}</bpmn:incoming>\n' for f in self.flows if f['tgt'] == n['id'])
            body += ''.join(f'{i2}<bpmn:outgoing>{f["id"]}</bpmn:outgoing>\n' for f in self.flows if f['src'] == n['id'])
            ins = [x for x in self.assocs if x.get('kind') == 'data-in' and x['tgt'] == n['id']]
            outs = [x for x in self.assocs if x.get('kind') == 'data-out' and x['src'] == n['id']]
            if ins:
                body += f'{i2}<bpmn:property id="{n["id"]}_prop" name="__targetRef_placeholder" />\n'
            for x in ins:
                body += f'{i2}<bpmn:dataInputAssociation id="{x["id"]}">\n{i2}  <bpmn:sourceRef>{x["src"]}</bpmn:sourceRef>\n{i2}  <bpmn:targetRef>{n["id"]}_prop</bpmn:targetRef>\n{i2}</bpmn:dataInputAssociation>\n'
            for x in outs:
                body += f'{i2}<bpmn:dataOutputAssociation id="{x["id"]}">\n{i2}  <bpmn:targetRef>{x["tgt"]}</bpmn:targetRef>\n{i2}</bpmn:dataOutputAssociation>\n'
            ev = n.get('def')
            if ev:
                extra = f' name="{a(n["defname"])}"' if n.get('defname') else ''
                defs = ev if isinstance(ev, (list, tuple)) else [ev]
                for k, e in enumerate(defs):
                    body += f'{i2}<bpmn:{e}EventDefinition id="{n["id"]}_def{k or ""}"{extra} />\n'
            if t in ('subProcess', 'transaction'):
                body += self._elements(n['id'], i2)
            out += f'{ind}<bpmn:{t} {attrs}>\n{body}{ind}</bpmn:{t}>\n'
        for f in self.flows:
            if f['src'] not in ids:
                continue
            nm = f' name="{a(f["name"][L])}"' if f.get('name') else ''
            if f.get('cond'):
                out += f'{ind}<bpmn:sequenceFlow id="{f["id"]}"{nm} sourceRef="{f["src"]}" targetRef="{f["tgt"]}">\n{ind}  <bpmn:conditionExpression xsi:type="bpmn:tFormalExpression" />\n{ind}</bpmn:sequenceFlow>\n'
            else:
                out += f'{ind}<bpmn:sequenceFlow id="{f["id"]}"{nm} sourceRef="{f["src"]}" targetRef="{f["tgt"]}" />\n'
        return out

    def write(self, outdir, name):
        for L, sfx in (('en', ''), ('pl', '-pl')):
            with open(f'{outdir}/{name}{sfx}.bpmn', 'w', encoding='utf-8') as fh:
                fh.write(self.xml(L))
