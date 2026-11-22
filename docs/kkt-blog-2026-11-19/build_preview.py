"""Build offline reading copies of the post and its two technical appendices."""
import base64
from html import escape
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
PAGES = {"POST.md": "preview.html", "PROOF.md": "preview-proof.html",
         "DYADIC_VOLUME.md": "preview-chords.html"}
MOBILE = {"crossover.svg": "crossover-mobile.svg"}


def svg_url(path):
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def figure(match):
    alt, source = match.groups()
    path = HERE / source
    mobile = ''
    if path.name in MOBILE:
        url = svg_url(path.with_name(MOBILE[path.name]))
        mobile = f'<source media="(max-width:600px)" srcset="{url}">'
    return (f'<figure><picture>{mobile}<img alt="{escape(alt, quote=True)}" '
            f'src="{svg_url(path)}"></picture><figcaption>{escape(alt)}</figcaption></figure>')


def render_page(filename, output, style):
    markdown = (HERE / filename).read_text()
    title = markdown.splitlines()[0].removeprefix('# ')
    for link in re.findall(r'\]\(([^)]+)\)', markdown):
        if not link.startswith(('https://', '#')):
            assert (HERE / link.split('#')[0]).exists(), link
    source = re.sub(r'!\[([^\]]+)\]\(([^)]+)\)', figure, markdown)
    for sibling, preview in PAGES.items():
        source = source.replace(f']({sibling})', f']({preview})')
    fragment = subprocess.run(
        ["pandoc", "-f", "markdown+tex_math_dollars", "-t", "html5", "--mathml",
         "--no-highlight"],
        input=source, text=True, check=True, capture_output=True
    ).stdout
    assert fragment.count('<math ') == markdown.count('$$') // 2
    assert fragment.count('<picture>') == markdown.count('![')
    back = '' if filename == 'POST.md' else '<nav><a href="preview.html">← Back to the article</a></nav>'
    html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><style>{style}</style></head>
<body>{back}<main>{fragment}</main></body></html>'''
    (HERE / output).write_text(html)


if __name__ == '__main__':
    stylesheet = (HERE / 'reader.css').read_text()
    for name, destination in PAGES.items():
        render_page(name, destination, stylesheet)
