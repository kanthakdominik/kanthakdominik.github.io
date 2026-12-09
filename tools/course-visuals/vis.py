"""Helpers that render the visual blocks used in course lessons (styles: scripts/course-chrome.py).

Module files (tools/course-c7/en/mNN.py, tools/course-c8/[en/]mNN.py) import this as
`from vis import *` and concatenate the returned HTML into lesson strings. All drawings are our
own schematic views in the site's colours, not screenshots of Camunda products.

  term(title, text, cap)            terminal window; lines: "$ cmd  # comment", "> ok line",
                                     "! warning line", anything else = dimmed output
  dock(title, head, rows, cap)      container / table window; a cell "@run text" or "@off text"
                                     renders a status dot
  win(title, body, cap, url=False)  generic application window around any HTML
  app(title, side_title, side, main, cap, url=True, on=0)   window with a list on the left
  kv(pairs)                         key / value grid
  bpmn(items, token=None, done=0)   a horizontal BPMN flow drawn as SVG (see below)
  flow(w, h, boxes, lines, cap)     free diagram: boxes (x, y, w, h, title, sub, style), lines
  seq(actors, msgs, cap)            sequence diagram: msgs = (from, to, label[, dashed])
  fig(svg_or_html, cap)             wrap a drawing in a figure
"""
import html as _h

E = _h.escape
_uid = [0]


def _id(p):
    _uid[0] += 1
    return f'{p}{_uid[0]}'


def _cap(cap):
    return f'<figcaption>{cap}</figcaption>' if cap else ''


def _head(title, url=False):
    t = f'<span class="url">{E(title)}</span>' if url else f'<b>{E(title)}</b>'
    return f'<div class="vis-h"><i></i><i></i><i></i>{t}</div>'


def term(title, text, cap=None):
    out = []
    for line in text.strip('\n').split('\n'):
        if line.startswith('$ '):
            cmd, _, com = line[2:].partition('  # ')
            s = '<span class="pr">$</span> ' + E(cmd)
            if com:
                s += '  <span class="cm"># ' + E(com) + '</span>'
            out.append(s)
        elif line.startswith('> '):
            out.append('<span class="ok">' + E(line[2:]) + '</span>')
        elif line.startswith('! '):
            out.append('<span class="wa">' + E(line[2:]) + '</span>')
        elif line.startswith('~ '):
            out.append(E(line[2:]))
        else:
            out.append('<span class="cm">' + E(line) + '</span>' if line else '')
    return (f'<figure class="vis term">{_head(title)}<pre class="t">' + '\n'.join(out) + '</pre>' + _cap(cap) + '</figure>\n')


def _cell(c):
    c = str(c)
    if c.startswith('@run '):
        return f'<span class="st">{E(c[5:])}</span>'
    if c.startswith('@off '):
        return f'<span class="st off">{E(c[5:])}</span>'
    if c.startswith('`') and c.endswith('`'):
        return f'<code>{E(c[1:-1])}</code>'
    return c


def dock(title, head, rows, cap=None):
    th = ''.join(f'<th>{E(x)}</th>' for x in head)
    tr = ''.join('<tr>' + ''.join(f'<td>{_cell(c)}</td>' for c in r) + '</tr>' for r in rows)
    return f'<figure class="vis dock">{_head(title)}<table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>{_cap(cap)}</figure>\n'


def win(title, body, cap=None, url=False):
    return f'<figure class="vis">{_head(title, url)}{body}{_cap(cap)}</figure>\n'


def kv(pairs, pad='14px'):
    inner = ''.join(f'<span>{k}</span><code>{E(str(v))}</code>' for k, v in pairs)
    return f'<div class="kv" style="padding:{pad}">{inner}</div>'


def app(title, side_title, side, main, cap=None, url=True, on=0):
    items = ''.join(f'<div class="on">{x}</div>' if i == on else f'<div>{x}</div>' for i, x in enumerate(side))
    return win(title, f'<div class="app"><div class="app-side"><b>{side_title}</b>{items}</div><div class="app-main diag">{main}</div></div>', cap, url)


def fig(body, cap=None):
    return f'<figure class="vis diag">{body}{_cap(cap)}</figure>\n'


def _marker(mid, color='var(--mute)'):
    return (f'<defs><marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto"><path d="M0 0L10 5L0 10z" style="fill:{color}"/></marker></defs>')


def _lines(text, maxc=16):
    words, rows, cur = str(text).split(), [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > maxc:
            rows.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur:
        rows.append(cur)
    return rows


def _text(x, y, text, cls='', weight='', maxc=16, size=None):
    rows = _lines(text, maxc)
    y0 = y - (len(rows) - 1) * 8
    st = f' font-weight="{weight}"' if weight else ''
    sz = f' style="font-size:{size}px"' if size else ''
    c = f' class="{cls}"' if cls else ''
    return ''.join(f'<text{c} x="{x}" y="{y0 + i * 16}" text-anchor="middle"{st}{sz}>{E(r)}</text>' for i, r in enumerate(rows))


ICONS = {
    'service': '<g fill="none" stroke="var(--accink)" stroke-width="1.4"><circle cx="8" cy="8" r="3"/><path d="M8 1v3M8 12v3M1 8h3M12 8h3M3 3l2 2M11 11l2 2M3 13l2-2M11 5l2-2"/></g>',
    'user': '<g fill="none" stroke="var(--accink)" stroke-width="1.4"><circle cx="8" cy="5" r="3"/><path d="M2 15c0-4 3-6 6-6s6 2 6 6"/></g>',
    'send': '<g stroke="var(--accink)" stroke-width="1.2"><rect x="1" y="3" width="14" height="10" style="fill:var(--accink)"/><path d="M1 3l7 5 7-5" stroke="var(--bg)" fill="none"/></g>',
    'receive': '<g fill="none" stroke="var(--accink)" stroke-width="1.2"><rect x="1" y="3" width="14" height="10"/><path d="M1 3l7 5 7-5"/></g>',
    'rule': '<g fill="none" stroke="var(--accink)" stroke-width="1.2"><rect x="1" y="2" width="14" height="12"/><path d="M1 6h14M6 6v8"/></g>',
    'script': '<g fill="none" stroke="var(--accink)" stroke-width="1.2"><path d="M4 2h9c-2 3 2 6 0 9s2 3 0 3H3c2-3-2-6 0-9s-2-3 1-3z"/><path d="M5 6h5M5 9h5"/></g>',
    'call': '',
}


POS = []  # (x, width) of each element of the last bpmn() call, for extra drawings


def bpmn(items, token=None, done=0, cap=None, w=None, h=150, incident=None, chrome=None, extra='', left=False):
    """items: list of (kind, label[, opts]); kinds: start, end, task:<icon>, gw:x|+|o|e, timer, msg,
    msgend, error, sub (collapsed subprocess), call (call activity), boundary markers are drawn with
    ('task:service', 'Label', {'boundary': 'timer'|'error'|'msg'}).
    token: index of the element that holds a token badge (number shown = 1 or opts['tokens']);
    done: elements before this index are drawn as already passed (green flows)."""
    gap = 46
    sizes = []
    for it in items:
        k = it[0]
        sizes.append(140 if k.startswith(('task', 'sub', 'call')) else 44 if k.startswith('gw') else 36)
    total = sum(sizes) + gap * (len(items) - 1) + 60
    W = w or total
    x = 30 if left else 30 + (W - total) / 2
    cy = 70
    mid = _id('bm')
    out = [f'<svg viewBox="0 0 {W} {h}" role="img">', _marker(mid, 'var(--ink)'), _marker(mid + 'g', 'var(--ok)')]
    prev_right = None
    POS.clear()
    for i, (it, sz) in enumerate(zip(items, sizes)):
        POS.append((x, sz))
        k, label = it[0], it[1]
        opts = it[2] if len(it) > 2 else {}
        if prev_right is not None:
            passed = i <= done
            col = 'var(--ok)' if passed else 'var(--ink)'
            dash = '' if passed or i <= (token or 0) + 1 or token is None else ''
            out.append(f'<path d="M{prev_right} {cy}H{x - 2}" class="ln" style="stroke:{col};stroke-width:{2.2 if passed else 1.6}{dash}" marker-end="url(#{mid}{"g" if passed else ""})"/>')
        cls = 'bx'
        if k.startswith(('task', 'sub', 'call')):
            hl = (i == token) or opts.get('hl')
            sw = 3.5 if k.startswith('call') else 2.5 if hl else 1.6
            out.append(f'<rect x="{x}" y="{cy - 35}" width="140" height="70" rx="10" class="{"bx2" if hl else "bx"}" style="stroke-width:{sw}{";stroke:var(--bad)" if incident == i else ""}"/>')
            icon = k.split(':')[1] if ':' in k else ''
            if icon in ICONS and ICONS[icon]:
                out.append(f'<g transform="translate({x + 10} {cy - 27})">{ICONS[icon]}</g>')
            if k.startswith('sub'):
                out.append(f'<rect x="{x + 63}" y="{cy + 18}" width="14" height="14" class="bx" style="stroke-width:1.2"/><path d="M{x + 70} {cy + 21}v8M{x + 66} {cy + 25}h8" class="ln" style="stroke:var(--ink)"/>')
            if opts.get('multi'):
                out.append(f'<path d="M{x + 64} {cy + 20}v12M{x + 70} {cy + 20}v12M{x + 76} {cy + 20}v12" class="ln" style="stroke:var(--ink);stroke-width:2"/>')
            out.append(_text(x + 70, cy + 5, label, weight='600', maxc=17, size=13.5))
            b = opts.get('boundary')
            if b:
                bx, by = x + 110, cy + 35
                da = ';stroke-dasharray:3 2.5' if opts.get('nonint') else ''
                out.append(f'<circle cx="{bx}" cy="{by}" r="13" class="bx" style="stroke-width:1.4{da}"/><circle cx="{bx}" cy="{by}" r="10" class="bx" style="stroke-width:1.2{da}"/>')
                out.append(_sym(b, bx, by))
            right = x + 140
        elif k.startswith('gw'):
            g = k.split(':')[1] if ':' in k else 'x'
            out.append(f'<path d="M{x + 22} {cy - 22}L{x + 44} {cy}L{x + 22} {cy + 22}L{x} {cy}z" class="bx"/>')
            if g == 'x':
                out.append(f'<path d="M{x + 15} {cy - 7}l14 14M{x + 29} {cy - 7}l-14 14" class="ln" style="stroke:var(--ink);stroke-width:2.4"/>')
            elif g == '+':
                out.append(f'<path d="M{x + 22} {cy - 10}v20M{x + 12} {cy}h20" class="ln" style="stroke:var(--ink);stroke-width:2.6"/>')
            elif g == 'o':
                out.append(f'<circle cx="{x + 22}" cy="{cy}" r="9" class="bx" style="stroke-width:2.4"/>')
            elif g == 'e':
                out.append(f'<circle cx="{x + 22}" cy="{cy}" r="11" class="bx" style="stroke-width:1.2"/><circle cx="{x + 22}" cy="{cy}" r="8.5" class="bx" style="stroke-width:1.2"/><path d="M{x + 22} {cy - 5}l5 3.5-2 6h-6l-2-6z" class="bx" style="stroke-width:1.2"/>')
            if label:
                out.append(_text(x + 22, cy - 32, label, cls='mu', maxc=18))
            right = x + 44
        else:
            r = 18
            c = x + 18
            thick = 3.5 if k.endswith('end') else 1.6
            out.append(f'<circle cx="{c}" cy="{cy}" r="{r}" class="bx" style="stroke-width:{thick}{";stroke:var(--ok)" if i < done else ""}"/>')
            base = k[:-3] if k.endswith('end') and k != 'end' else k
            if base in ('timer', 'msg', 'error', 'signal', 'escal', 'link', 'comp'):
                if not k.endswith('end') and opts.get('catch', True):
                    out.append(f'<circle cx="{c}" cy="{cy}" r="14.5" class="bx" style="stroke-width:1.2"/>')
                out.append(_sym(base, c, cy, filled=k.endswith('end')))
            if label:
                out.append(_text(c, cy + 42, label, cls='mu', maxc=16))
            right = x + 36
        if token is not None and i == token:
            n = opts.get('tokens', 1)
            tx = x + sz / 2
            out.append(f'<rect x="{tx - 16}" y="{cy - 50}" width="32" height="22" rx="11" class="tok"/><text x="{tx}" y="{cy - 34.5}" text-anchor="middle" style="fill:#fff;font-size:12.5px" font-weight="700">{n}</text>')
        if incident == i:
            tx = x + sz / 2
            out.append(f'<rect x="{tx - 16}" y="{cy - 50}" width="32" height="22" rx="11" style="fill:var(--bad)"/><text x="{tx}" y="{cy - 34.5}" text-anchor="middle" style="fill:#fff;font-size:12.5px" font-weight="700">!</text>')
        prev_right = right
        x += sz + gap
    out.append(extra(POS, cy) if callable(extra) else extra)
    out.append('</svg>')
    svg = ''.join(out)
    if chrome:
        return svg
    return fig(svg, cap)


def sym(kind, cx, cy, filled=False):
    return _sym(kind, cx, cy, filled)


def _sym(kind, cx, cy, filled=False):
    if kind == 'timer':
        return f'<circle cx="{cx}" cy="{cy}" r="8" class="bx" style="stroke-width:1.3"/><path d="M{cx} {cy - 5}V{cy}l3.5 2.5" class="ln" style="stroke:var(--ink);stroke-width:1.3"/>'
    if kind == 'msg':
        f = 'var(--ink)' if filled else 'var(--bg)'
        st = 'var(--bg)' if filled else 'var(--ink)'
        return f'<rect x="{cx - 7}" y="{cy - 5}" width="14" height="10" style="fill:{f};stroke:var(--ink);stroke-width:1.2"/><path d="M{cx - 7} {cy - 5}l7 5 7-5" style="fill:none;stroke:{st};stroke-width:1.2"/>'
    if kind == 'error':
        return f'<path d="M{cx - 6} {cy + 6}l3-11 3 6 3-7-2 12-3-6z" style="fill:var(--bg);stroke:var(--ink);stroke-width:1.3"/>'
    if kind == 'signal':
        return f'<path d="M{cx} {cy - 7}l7 12h-14z" style="fill:var(--bg);stroke:var(--ink);stroke-width:1.3"/>'
    if kind == 'comp':
        f = 'var(--ink)' if filled else 'var(--bg)'
        return f'<path d="M{cx - 7} {cy}l6-5v10zM{cx - 1} {cy}l6-5v10z" style="fill:{f};stroke:var(--ink);stroke-width:1.2"/>'
    if kind == 'error' and filled:
        return f'<path d="M{cx - 6} {cy + 6}l3-11 3 6 3-7-2 12-3-6z" style="fill:var(--ink);stroke:var(--ink);stroke-width:1.3"/>'
    if kind == 'escal':
        return f'<path d="M{cx} {cy - 7}l5 13-5-4-5 4z" style="fill:var(--bg);stroke:var(--ink);stroke-width:1.3"/>'
    return ''


def flow(w, h, boxes, lines=(), cap=None, extra=''):
    """boxes: (x, y, w, h, title, sub, style) style in '', 'acc', 'pri', 'mute';
    lines: (d, label, lx, ly, opts) opts: 'dash', 'noarrow'."""
    mid = _id('fm')
    out = [f'<svg viewBox="0 0 {w} {h}" role="img">', _marker(mid)]
    for b in boxes:
        if len(b) > 6 and b[6] == 'mute' and not b[4]:
            out.append(f'<rect class="bx" x="{b[0]}" y="{b[1]}" width="{b[2]}" height="{b[3]}" rx="8" stroke-dasharray="5 4"/>')
    boxes = [b for b in boxes if not (len(b) > 6 and b[6] == 'mute' and not b[4])]
    for d, label, lx, ly, *o in lines:
        o = o[0] if o else ''
        da = ' stroke-dasharray="5 4"' if 'dash' in o else ''
        me = '' if 'noarrow' in o else f' marker-end="url(#{mid})"'
        out.append(f'<path class="ln" d="{d}"{da}{me}/>')
        if label:
            out.append(f'<text class="mu" x="{lx}" y="{ly}" text-anchor="middle">{E(label)}</text>')
    for b in boxes:
        x, y, bw, bh, title, sub = b[:6]
        st = b[6] if len(b) > 6 else ''
        cls = {'acc': 'bx2', 'pri': 'bx3', 'mute': 'bx'}.get(st, 'bx')
        dash = ' stroke-dasharray="5 4"' if st == 'mute' else ''
        out.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{bw}" height="{bh}" rx="8"{dash}/>')
        maxc = max(8, int(bw / 8.6))
        tl = _lines(title, maxc)
        sl = _lines(sub, int(bw / 7)) if sub else []
        hgt = len(tl) * 17 + len(sl) * 15 + (4 if sl else 0)
        y0 = y + (bh - hgt) / 2 + 12
        for i, r in enumerate(tl):
            out.append(f'<text x="{x + bw / 2}" y="{y0 + i * 17}" text-anchor="middle" font-weight="600">{E(r)}</text>')
        y1 = y0 + len(tl) * 17 + 2
        for i, r in enumerate(sl):
            out.append(f'<text class="mu" x="{x + bw / 2}" y="{y1 + i * 15}" text-anchor="middle">{E(r)}</text>')
    out.append(extra)
    out.append('</svg>')
    return fig(''.join(out), cap)


def seq(actors, msgs, cap=None, colw=170, rowh=40):
    n = len(actors)
    W = colw * n
    H = 70 + rowh * len(msgs) + 20
    mid = _id('sm')
    out = [f'<svg viewBox="0 0 {W} {H}" role="img">', _marker(mid, 'var(--ink)'), _marker(mid + 'd', 'var(--mute)')]
    xs = {a: colw * i + colw / 2 for i, a in enumerate(actors)}
    for a, x in xs.items():
        style = 'bx2' if a == actors[0] else 'bx3' if 'luster' in a or 'Zeebe' in a or 'ngine' in a or 'ilnik' in a else 'bx'
        out.append(f'<rect class="{style}" x="{x - colw / 2 + 10}" y="10" width="{colw - 20}" height="36" rx="8"/>')
        out.append(_text(x, 33, a, weight='600', maxc=int(colw / 8.5)))
        out.append(f'<path d="M{x} 46V{H - 10}" class="ln" stroke-dasharray="3 4" style="stroke-width:1"/>')
    for i, m in enumerate(msgs):
        a, b, label = m[0], m[1], m[2]
        dashed = len(m) > 3 and m[3]
        y = 76 + i * rowh
        x1, x2 = xs[a], xs[b]
        if a == b:
            out.append(f'<path d="M{x1} {y - 6}h28v14h-26" class="ln" style="stroke:var(--ink)" marker-end="url(#{mid})"/>')
            out.append(f'<text class="mu" x="{x1 + 34}" y="{y + 4}">{E(label)}</text>')
            continue
        d = 1 if x2 > x1 else -1
        out.append(f'<path d="M{x1 + d * 4} {y}H{x2 - d * 6}" class="ln" style="stroke:{"var(--mute)" if dashed else "var(--ink)"}"{" stroke-dasharray=\"5 4\"" if dashed else ""} marker-end="url(#{mid}{"d" if dashed else ""})"/>')
        out.append(f'<text x="{(x1 + x2) / 2}" y="{y - 7}" text-anchor="middle" style="font-size:12.5px">{E(label)}</text>')
    out.append('</svg>')
    return fig(''.join(out), cap)
