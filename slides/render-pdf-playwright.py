"""Converte um deck HTML (1280x720) em PDF com o Chromium do Playwright, sem Docker.

Alternativa ao build-pdf.sh (Gotenberg) para máquinas sem Docker. Também avisa os slides
cujo conteúdo passa de 680 px de altura (invadindo o rodapé).

Uso:
  python -m venv .venv && .venv/bin/pip install playwright && .venv/bin/python -m playwright install chromium
  .venv/bin/python slides/render-pdf-playwright.py slides/final-etapa3.html slides/final-etapa3.pdf

Se o Chromium reclamar de libasound.so.2 e não houver root: `apt-get download libasound2t64`,
`dpkg -x libasound2t64*.deb /tmp/libs` e rodar com
LD_LIBRARY_PATH=/tmp/libs/usr/lib/x86_64-linux-gnu.
"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

src = pathlib.Path(sys.argv[1]).resolve()
out = sys.argv[2] if len(sys.argv) > 2 else str(src.with_suffix(".pdf"))

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1320, "height": 760})
    page.goto(src.as_uri())
    page.wait_for_load_state("networkidle")
    overflow = page.evaluate("""() => [...document.querySelectorAll('.slide')].map((s, i) => {
        const top = s.getBoundingClientRect().top; let bottom = 0;
        s.querySelectorAll('*').forEach(e => {
            if (e.closest('.footer')) return;
            const r = e.getBoundingClientRect();
            if (r.height > 0) bottom = Math.max(bottom, r.bottom - top);
        });
        return [i + 1, Math.round(bottom)];
    }).filter(x => x[1] > 680)""")
    if overflow:
        print("aviso: conteúdo abaixo de 680 px nos slides", overflow, file=sys.stderr)
    page.emulate_media(media="print")
    page.pdf(path=out, prefer_css_page_size=True, print_background=True)
    browser.close()
print("PDF gerado:", out)
