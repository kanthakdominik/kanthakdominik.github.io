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
    'eventBasedGateway': (50, 50), 'complexGateway': (50, 50), 'subProcess': (350, 200), 'transaction': (350, 200), 'adHocSubProcess': (350, 200), 'callActivity': (100, 80),
    'startEvent': (36, 36), 'endEvent': (36, 36), 'boundaryEvent': (36, 36),
    'intermediateCatchEvent': (36, 36), 'intermediateThrowEvent': (36, 36),
    'dataObjectReference': (36, 50), 'dataStoreReference': (50, 50), 'dataInput': (36, 50), 'dataOutput': (36, 50),
}
EVENTS = {'startEvent', 'endEvent', 'boundaryEvent', 'intermediateCatchEvent', 'intermediateThrowEvent'}
GATEWAYS = {'exclusiveGateway', 'parallelGateway', 'inclusiveGateway', 'eventBasedGateway', 'complexGateway'}
DATA = {'dataObjectReference', 'dataStoreReference', 'dataInput', 'dataOutput'}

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
                ref = f' processRef="{self._pid(p)}"' if p.get('process') else ''
                s += f'    <bpmn:participant id="{p["id"]}" name="{a(p["name"][L])}"{ref} />\n'
            for m in self.msgflows:
                nm = f' name="{a(m["name"][L])}"' if m.get('name') else ''
                s += f'    <bpmn:messageFlow id="{m["id"]}"{nm} sourceRef="{m["src"]}" targetRef="{m["tgt"]}" />\n'
            s += '  </bpmn:collaboration>\n'
        procs = [p for p in self.pools if p.get('process')]
        multi = len(procs) > 1
        for k, proc in enumerate(procs if multi else [None]):
            self._pool = proc['id'] if multi else None
            first = k == 0
            s += f'  <bpmn:process id="{self._pid(proc) if multi else pid}" isExecutable="false">\n'
            ios = [n for n in self.nodes if n['type'] in ('dataInput', 'dataOutput')
                   and (not multi or n.get('pool') == self._pool)]
            if ios:
                s += '    <bpmn:ioSpecification>\n'
                for n in ios:
                    coll = ' isCollection="true"' if n.get('collection') else ''
                    s += f'      <bpmn:{n["type"]} id="{n["id"]}" name="{a(n["name"][L])}"{coll} />\n'
                ins = ''.join(f'<bpmn:dataInputRefs>{n["id"]}</bpmn:dataInputRefs>' for n in ios if n['type'] == 'dataInput')
                outs = ''.join(f'<bpmn:dataOutputRefs>{n["id"]}</bpmn:dataOutputRefs>' for n in ios if n['type'] == 'dataOutput')
                s += f'      <bpmn:inputSet id="InputSet_{d}">{ins}</bpmn:inputSet>\n      <bpmn:outputSet id="OutputSet_{d}">{outs}</bpmn:outputSet>\n'
                s += '    </bpmn:ioSpecification>\n'
            lanes = [ln for ln in self.lanes if not multi or ln.get('pool') == self._pool]
            if lanes:
                lsid = f'LaneSet_{d}_{self._pool}' if multi else f'LaneSet_{d}'
                s += f'    <bpmn:laneSet id="{lsid}">\n'
                for ln in lanes:
                    s += f'      <bpmn:lane id="{ln["id"]}" name="{a(ln["name"][L])}">\n'
                    for n in self.nodes:
                        if n.get('lane') == ln['id']:
                            s += f'        <bpmn:flowNodeRef>{n["id"]}</bpmn:flowNodeRef>\n'
                    s += '      </bpmn:lane>\n'
                s += '    </bpmn:laneSet>\n'
            s += self._elements(None, '    ')
            for t in (self.annotations if first else []):
                s += f'    <bpmn:textAnnotation id="{t["id"]}">\n      <bpmn:text>{escape(t["text"][L])}</bpmn:text>\n    </bpmn:textAnnotation>\n'
            for x in (self.assocs if first else []):
                if x.get('kind', 'plain') == 'plain':
                    s += f'    <bpmn:association id="{x["id"]}" sourceRef="{x["src"]}" targetRef="{x["tgt"]}" />\n'
                elif x['kind'] == 'comp':
                    s += f'    <bpmn:association id="{x["id"]}" associationDirection="One" sourceRef="{x["src"]}" targetRef="{x["tgt"]}" />\n'
            for g in (self.groups if first else []):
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
            if t in ('subProcess', 'transaction', 'adHocSubProcess'):
                extra = ' isExpanded="false"' if n.get('collapsed') else ' isExpanded="true"'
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

    def _pid(self, p):
        procs = [q for q in self.pools if q.get('process')]
        return f'Process_{self.did}' if len(procs) <= 1 else f'Process_{p["id"]}'

    def _elements(self, parent, ind):
        """Flow elements and sequence flows of one container (process, sub-process or transaction)."""
        L = self._L
        out = ''
        kids = [n for n in self.nodes if n.get('parent') == parent
                and (parent is not None or getattr(self, '_pool', None) is None or n.get('pool') == self._pool)]
        ids = {n['id'] for n in kids}
        for n in kids:
            t = n['type']
            if t == 'dataObjectReference':
                coll = ' isCollection="true"' if n.get('collection') else ''
                out += f'{ind}<bpmn:dataObject id="{n["id"]}_obj"{coll} />\n'
                if n.get('state'):
                    out += f'{ind}<bpmn:dataObjectReference id="{n["id"]}" name="{a(n["name"][L])}" dataObjectRef="{n["id"]}_obj">\n{ind}  <bpmn:dataState id="{n["id"]}_state" name="{a(n["state"][L])}" />\n{ind}</bpmn:dataObjectReference>\n'
                else:
                    out += f'{ind}<bpmn:dataObjectReference id="{n["id"]}" name="{a(n["name"][L])}" dataObjectRef="{n["id"]}_obj" />\n'
                continue
            if t in ('dataInput', 'dataOutput'):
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
            if t == 'callActivity' and n.get('called'):
                attrs += f' calledElement="{n["called"]}"'
            if n.get('compensation'):
                attrs += ' isForCompensation="true"'
            if n.get('default'):
                attrs += f' default="{n["default"]}"'
            if n.get('instantiate'):
                attrs += ' instantiate="true"'
            if n.get('gwtype'):
                attrs += f' eventGatewayType="{n["gwtype"]}"'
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
            lp = n.get('loop')
            if lp == 'standard':
                body += f'{i2}<bpmn:standardLoopCharacteristics />\n'
            elif lp in ('parallel', 'sequential'):
                seq = ' isSequential="true"' if lp == 'sequential' else ''
                body += f'{i2}<bpmn:multiInstanceLoopCharacteristics{seq} />\n'
            if t in ('subProcess', 'transaction', 'adHocSubProcess'):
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


# ---- helpers for hand-laid diagrams with automatic orthogonal routing


def route(nodes, flows):
    """Fill in simple orthogonal waypoints for flows given without wp."""
    by = {n['id']: n for n in nodes}

    def box(n):
        w, h = n.get('w') or SIZE[n['type']][0], n.get('h') or SIZE[n['type']][1]
        return n['x'], n['y'], w, h

    for f in flows:
        if 'wp' in f:
            continue
        s, t = by[f['src']], by[f['tgt']]
        sx, sy, sw, sh = box(s)
        tx, ty, tw, th = box(t)
        scx, scy, tcx, tcy = sx + sw / 2, sy + sh / 2, tx + tw / 2, ty + th / 2
        if abs(scy - tcy) < 1:
            wp = [(sx + sw, scy), (tx, tcy)]
        elif s['type'] == 'boundaryEvent' or s['type'] in GATEWAYS:
            yy = sy + sh if tcy > scy else sy
            wp = [(scx, yy), (scx, tcy), (tx, tcy)]
        elif t['type'] in GATEWAYS:
            yy = ty if scy < tcy else ty + th
            wp = [(sx + sw, scy), (tcx, scy), (tcx, yy)]
        else:
            mx = (sx + sw + tx) / 2
            wp = [(sx + sw, scy), (mx, scy), (mx, tcy), (tx, tcy)]
        f['wp'] = [(int(x), int(y)) for x, y in wp]


def D(did, nodes, flows, **kw):
    for n in nodes:
        if 'def_' in n:
            n['def'] = n.pop('def_')
    route(nodes, flows)
    return Diagram(did, nodes, flows, **kw)


def fl(*pairs):
    return [dict(id=f'F{i + 1}', src=a, tgt=b) for i, (a, b) in enumerate(pairs)]
