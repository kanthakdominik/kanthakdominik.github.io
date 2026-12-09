"""Inserts lesson visuals after top-level blocks. A top-level block ends on a line that ends with
</p>, </table>, </ol>, </ul>, </aside>, </pre> or </figure>. Polish and English lessons have the
same block structure, so one position works for both."""
import re

END = re.compile(r'(</p>|</table>|</ol>|</ul>|</aside>|</pre>|</figure>)\s*$')


def block_ends(h):
    lines = h.split('\n')
    return [i for i, l in enumerate(lines) if END.search(l)], lines


def insert_visuals(m, vis, lang):
    lessons = m['lessons']
    by = {}
    for li, after, pl, en in vis:
        html = pl if lang == 'pl' else en
        if html:
            by.setdefault(li, []).append((after, html))
    for li, items in by.items():
        title, h = lessons[li - 1]
        ends, lines = block_ends(h)
        for after, html in sorted(items, key=lambda x: -x[0]):
            if after > len(ends):
                raise SystemExit(f"module {m['n']} lesson {li}: block {after} > {len(ends)}")
            pos = 0 if after == 0 else ends[after - 1] + 1
            lines[pos:pos] = [html.rstrip('\n')]
        lessons[li - 1] = (title, '\n'.join(lines))
