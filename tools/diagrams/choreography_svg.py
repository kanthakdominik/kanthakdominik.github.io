"""Static SVG figures for the Choreographies and conversations chapter.

bpmn-js does not render choreography or conversation elements, so these figures are drawn
directly as SVG in the BPMN notation. Run: python3 tools/diagrams/choreography_svg.py"""
import os
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'diagrams', 'bpmn')
SHADE = '#d9d9d9'
BAND = 22


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.parts = w, h, title, []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, lines, anchor='middle', size=12, weight='normal'):
        if isinstance(lines, str):
            lines = [lines]
        y0 = y - (len(lines) - 1) * (size + 2) / 2
        for i, line in enumerate(lines):
            self.add(f'<text x="{x}" y="{y0 + i * (size + 2) + size * 0.35:.1f}" text-anchor="{anchor}" '
                     f'font-size="{size}" font-weight="{weight}">{escape(line)}</text>')

    def flow(self, pts, label=None, lpos=None):
        d = ' '.join(f'{x},{y}' for x, y in pts)
        self.add(f'<polyline points="{d}" fill="none" stroke="#000" stroke-width="1.5" marker-end="url(#arrow)"/>')
        if label:
            self.text(*lpos, label, anchor='start')

    def start(self, cx, cy, label=None):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="18" fill="#fff" stroke="#000" stroke-width="2"/>')
        if label:
            self.text(cx, cy + 36, label)

    def end(self, cx, cy, label=None):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="18" fill="#fff" stroke="#000" stroke-width="4"/>')
        if label:
            self.text(cx, cy + 38 + (len(label) - 1) * 7 if isinstance(label, list) else cy + 38, label)

    def xor(self, cx, cy, label=None):
        self.add(f'<polygon points="{cx},{cy-25} {cx+25},{cy} {cx},{cy+25} {cx-25},{cy}" fill="#fff" stroke="#000" stroke-width="2"/>')
        self.add(f'<path d="M{cx-8},{cy-10} L{cx+8},{cy+10} M{cx+8},{cy-10} L{cx-8},{cy+10}" stroke="#000" stroke-width="3"/>')
        if label:
            self.text(cx, cy - 40, label)

    def envelope(self, x, y, shaded):
        fill = SHADE if shaded else '#fff'
        self.add(f'<rect x="{x}" y="{y}" width="30" height="20" fill="{fill}" stroke="#000" stroke-width="1.5"/>')
        self.add(f'<polyline points="{x},{y} {x+15},{y+10} {x+30},{y}" fill="none" stroke="#000" stroke-width="1.5"/>')

    def message(self, task, side, name, shaded):
        """Envelope above (side='top') or below a choreography activity, joined by a dotted line."""
        x, y, w, h = task
        cx = x + w / 2
        if side == 'top':
            ey = y - 50
            self.add(f'<line x1="{cx}" y1="{ey+20}" x2="{cx}" y2="{y}" stroke="#000" stroke-width="1.5" stroke-dasharray="2,4"/>')
            self.envelope(cx - 15, ey, shaded)
            self.text(cx, ey - 12, name)
        else:
            ey = y + h + 30
            self.add(f'<line x1="{cx}" y1="{y+h}" x2="{cx}" y2="{ey}" stroke="#000" stroke-width="1.5" stroke-dasharray="2,4"/>')
            self.envelope(cx - 15, ey, shaded)
            self.text(cx, ey + 34, name)

    def choreo(self, x, y, w, h, name, top, bottom, plus=False):
        """top / bottom: lists of (participant, initiating) bands, outermost first."""
        r = 10
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#fff" stroke="#000" stroke-width="2"/>')
        clip = f'clip{len(self.parts)}'
        self.add(f'<clipPath id="{clip}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>')
        for i, (p, init) in enumerate(top):
            by = y + i * BAND
            self.add(f'<rect x="{x}" y="{by}" width="{w}" height="{BAND}" fill="{"#fff" if init else SHADE}" '
                     f'stroke="#000" stroke-width="1.5" clip-path="url(#{clip})"/>')
            self.text(x + w / 2, by + BAND / 2, p, size=11)
        for i, (p, init) in enumerate(bottom):
            by = y + h - (i + 1) * BAND
            self.add(f'<rect x="{x}" y="{by}" width="{w}" height="{BAND}" fill="{"#fff" if init else SHADE}" '
                     f'stroke="#000" stroke-width="1.5" clip-path="url(#{clip})"/>')
            self.text(x + w / 2, by + BAND / 2, p, size=11)
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="#000" stroke-width="2"/>')
        top_h, bot_h = len(top) * BAND, len(bottom) * BAND
        mid = y + top_h + (h - top_h - bot_h) / 2
        if plus:
            self.text(x + w / 2, mid - 8, name)
            my = y + h - bot_h - 16
            self.add(f'<rect x="{x+w/2-7}" y="{my}" width="14" height="14" fill="#fff" stroke="#000" stroke-width="1.5"/>')
            self.add(f'<path d="M{x+w/2-4},{my+7} H{x+w/2+4} M{x+w/2},{my+3} V{my+11}" stroke="#000" stroke-width="1.5"/>')
        elif name:
            self.text(x + w / 2, mid, name)

    def pool(self, x, y, w, h, name):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#000" stroke-width="2"/>')
        self.text(x + w / 2, y + h / 2, name, weight='bold')

    def hexagon(self, cx, cy, label, plus=False):
        w, h = 22, 20
        pts = [(cx - w, cy), (cx - w / 2, cy - h), (cx + w / 2, cy - h), (cx + w, cy), (cx + w / 2, cy + h), (cx - w / 2, cy + h)]
        self.add('<polygon points="' + ' '.join(f'{px},{py}' for px, py in pts) + '" fill="#fff" stroke="#000" stroke-width="2"/>')
        if plus:
            self.add(f'<rect x="{cx-6}" y="{cy+4}" width="12" height="12" fill="#fff" stroke="#000" stroke-width="1.2"/>')
            self.add(f'<path d="M{cx-3},{cy+10} H{cx+3} M{cx},{cy+7} V{cy+13}" stroke="#000" stroke-width="1.2"/>')
        self.text(cx + 30, cy, label, anchor='start')

    def link(self, x1, y1, x2, y2):
        """Conversation link: a double line."""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#000" stroke-width="5"/>')
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#fff" stroke-width="2"/>')

    def write(self, name):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'font-family="Arial, Helvetica, sans-serif" role="img">\n<title>{escape(self.title)}</title>\n'
                '<defs><marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="8" markerHeight="8" orient="auto">'
                '<path d="M0,0 L10,5 L0,10 z" fill="#000"/></marker></defs>\n'
                f'<rect width="{self.w}" height="{self.h}" fill="#fff"/>\n')
        with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f:
            f.write(head + '\n'.join(self.parts) + '\n</svg>\n')


def choreography(L):
    t = lambda en, pl: pl if L == 'pl' else en
    cust, supp = t('Customer', 'Klient'), t('Supplier', 'Dostawca')
    s = Svg(820, 560, t('Choreography: quote and order', 'Choreografia: oferta i zamówienie'))
    T1, T2, T3, T4 = (110, 150, 120, 100), (400, 150, 120, 100), (580, 150, 120, 100), (400, 370, 120, 100)
    s.start(50, 200)
    s.choreo(*T1, t('Request quote', 'Poproś o ofertę').split(' ', 1), [(cust, True)], [(supp, False)])
    s.message(T1, 'top', t('Quote request', 'Zapytanie ofertowe'), False)
    s.message(T1, 'bottom', t('Quote', 'Oferta'), True)
    s.xor(315, 200, t('Quote accepted?', 'Oferta przyjęta?'))
    s.choreo(*T2, t('Place order', 'Złóż zamówienie').split(' ', 1), [(cust, True)], [(supp, False)])
    s.message(T2, 'top', t('Order', 'Zamówienie'), False)
    s.choreo(*T3, [t('Confirm', 'Potwierdź'), t('delivery date', 'termin dostawy')], [(supp, True)], [(cust, False)])
    s.message(T3, 'top', t('Order confirmation', 'Potwierdzenie zamówienia'), False)
    s.end(762, 200, t(['Order', 'confirmed'], ['Zamówienie', 'potwierdzone']))
    s.choreo(*T4, t('Decline quote', 'Odrzuć ofertę').split(' ', 1), [(supp, False)], [(cust, True)])
    s.message(T4, 'bottom', t('Rejection', 'Odmowa'), False)
    s.end(582, 420, t('Quote declined', 'Oferta odrzucona'))
    s.flow([(68, 200), (110, 200)])
    s.flow([(230, 200), (290, 200)])
    s.flow([(340, 200), (400, 200)], t('yes', 'tak'), (348, 188))
    s.flow([(520, 200), (580, 200)])
    s.flow([(700, 200), (744, 200)])
    s.flow([(315, 225), (315, 420), (400, 420)], t('no', 'nie'), (322, 250))
    s.flow([(520, 420), (564, 420)])
    s.write(f'choreography{"-pl" if L == "pl" else ""}.svg')


def sub_choreography(L):
    t = lambda en, pl: pl if L == 'pl' else en
    cust, shop, carr = t('Customer', 'Klient'), t('Shop', 'Sklep'), t('Carrier', 'Przewoźnik')
    s = Svg(1010, 360, t('Expanded sub-choreography with three participants',
                         'Rozwinięta podchoreografia z trzema uczestnikami'))
    T1 = (100, 160, 120, 100)
    s.start(45, 210)
    s.choreo(*T1, t('Place order', 'Złóż zamówienie').split(' ', 1), [(cust, True)], [(shop, False)])
    s.message(T1, 'top', t('Order', 'Zamówienie'), False)
    # expanded sub-choreography
    SX, SY, SW, SH = 280, 40, 600, 290
    s.choreo(SX, SY, SW, SH, None, [(shop, True)], [(cust, False), (carr, False)])
    s.text(SX + 12, SY + BAND + 18, t('Arrange delivery', 'Zorganizuj dostawę'), anchor='start', weight='bold')
    A, B = (380, 160, 120, 100), (600, 160, 120, 100)
    s.start(330, 210)
    s.choreo(*A, t('Book pickup', 'Zamów odbiór').split(' ', 1), [(shop, True)], [(carr, False)])
    s.message(A, 'top', t('Pickup request', 'Zlecenie odbioru'), False)
    s.choreo(*B, [t('Announce', 'Zapowiedz'), t('delivery', 'dostawę')], [(carr, True)], [(cust, False)])
    s.message(B, 'top', t('Delivery notice', 'Awizo'), False)
    s.end(820, 210)
    s.end(950, 210, t('Order dispatched', 'Zamówienie wysłane'))
    s.flow([(63, 210), (100, 210)])
    s.flow([(220, 210), (280, 210)])
    s.flow([(348, 210), (380, 210)])
    s.flow([(500, 210), (600, 210)])
    s.flow([(720, 210), (802, 210)])
    s.flow([(880, 210), (932, 210)])
    s.write(f'sub-choreography{"-pl" if L == "pl" else ""}.svg')


def conversation(L):
    t = lambda en, pl: pl if L == 'pl' else en
    s = Svg(840, 420, t('Conversation diagram of an online order', 'Diagram konwersacji zamówienia internetowego'))
    s.pool(40, 20, 760, 60, t('Customer', 'Klient'))
    s.pool(40, 340, 240, 60, t('Payment provider', 'Operator płatności'))
    s.pool(300, 340, 240, 60, t('Online shop', 'Sklep internetowy'))
    s.pool(560, 340, 240, 60, t('Carrier', 'Przewoźnik'))
    pay, order, deliv = (160, 210), (420, 210), (680, 210)
    s.link(pay[0], pay[1] - 20, 160, 80)
    s.link(pay[0], pay[1] + 20, 160, 340)
    s.link(pay[0] + 11, pay[1] + 20, 340, 340)
    s.link(order[0], order[1] - 20, 420, 80)
    s.link(order[0], order[1] + 20, 420, 340)
    s.link(deliv[0], deliv[1] - 20, 680, 80)
    s.link(deliv[0], deliv[1] + 20, 680, 340)
    s.link(deliv[0] - 11, deliv[1] + 20, 500, 340)
    s.hexagon(*pay, t('Payment', 'Płatność'))
    s.hexagon(*order, t('Order handling', 'Obsługa zamówienia'))
    s.hexagon(*deliv, t('Delivery', 'Dostawa'), plus=True)
    s.write(f'conversation{"-pl" if L == "pl" else ""}.svg')


if __name__ == '__main__':
    for lang in ('en', 'pl'):
        choreography(lang)
        sub_choreography(lang)
        conversation(lang)
