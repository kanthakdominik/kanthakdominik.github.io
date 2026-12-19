"""Helpers shared by the module files of the fork migration course (PL and EN)."""
import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


def frame(kind, tag, title, body):
    """kind: 'c7' (fork-specific frame: Operaton / CIB seven), 'tip', 'warn', 'prod'."""
    return (f'<aside class="call {kind}"><div class="call-h"><span class="tag">{tag}</span>'
            f'<b>{title}</b></div>{body}</aside>')


def load(here, name):
    import os, runpy
    return runpy.run_path(os.path.join(here, name))
