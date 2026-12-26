"""Run with LibreOffice's bundled Python on an isolated Windows test desktop."""

import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

import uno


def prop(name, value):
    p = uno.createUnoStruct('com.sun.star.beans.PropertyValue')
    p.Name, p.Value = name, value
    return p


def url(path):
    return uno.systemPathToFileUrl(str(path.resolve()))


def run(program, folder):
    pipe = 'sora' + uuid.uuid4().hex
    profile = Path(os.environ['TEMP']) / pipe
    proc = subprocess.Popen([
        str(program / 'soffice.exe'), '-env:UserInstallation=' + url(profile),
        '--nologo', '--norestore', '--nofirststartwizard', '--nodefault',
        '--accept=pipe,name=' + pipe + ';urp;StarOffice.ServiceManager',
    ])
    ctx = uno.getComponentContext()
    resolver = ctx.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', ctx)
    deadline = time.monotonic() + 100
    while True:
        try:
            remote = resolver.resolve('uno:pipe,name=' + pipe + ';urp;StarOffice.ComponentContext')
            break
        except Exception:
            if time.monotonic() >= deadline or proc.poll() is not None:
                raise
            time.sleep(1)
    desktop = remote.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', remote)
    doc = None
    try:
        for ext in ['fodt', 'odt']:
            src = folder / ('Sora.' + ext)
            print('Opening', src, flush=True)
            doc = desktop.loadComponentFromURL(url(src), '_blank', 0, (prop('Hidden', False),))
            if doc is None or not doc.supportsService('com.sun.star.text.TextDocument'):
                raise RuntimeError('Writer failed to open ' + str(src))
            doc.CurrentController.Frame.ContainerWindow.setVisible(True)
            cursor = doc.CurrentController.ViewCursor
            cursor.jumpToLastPage()
            pages = cursor.getPage()
            cursor.jumpToFirstPage()
            print(ext, 'page count', pages, flush=True)
            rows = []
            content = doc.Text.createEnumeration()
            while content.hasMoreElements():
                p = content.nextElement()
                if not p.supportsService('com.sun.star.text.Paragraph'):
                    continue
                row = {'text': p.String}
                for prop_name in ['CharFontName', 'CharHeight', 'CharWeight', 'CharPosture']:
                    for suffix in ['', 'Complex', 'Asian']:
                        attr = prop_name + suffix
                        val = getattr(p, attr)
                        row[attr] = str(val.value) if prop_name == 'CharPosture' and val else val
                rows.append(row)
            (folder / (ext + '.json')).write_text(
                json.dumps(dict(pages=pages, rows=rows), indent=2, ensure_ascii=False), encoding='utf-8')
            if ext == 'fodt':
                doc.storeAsURL(url(folder / 'Sora.odt'), (prop('FilterName', 'writer8'), prop('Overwrite', True)))
            else:
                # Force layout with a visible native document before print export.
                cursor.jumpToPage(5)
                time.sleep(1.5)
                doc.storeToURL(url(folder / 'Sora.pdf'), (prop('FilterName', 'writer_pdf_Export'), prop('Overwrite', True)))
            doc.close(True)
            doc = None
    finally:
        if doc:
            doc.close(True)
        desktop.terminate()
    proc.wait(timeout=60)
    print('Writer reopen and print export complete', flush=True)


if __name__ == '__main__':
    run(Path(sys.argv[1]), Path(sys.argv[2]))
