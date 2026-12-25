import history as h
import tempfile, shutil
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
    root=h.Path(tmp)
    shutil.copy(h.ROOT/'trade.html',root)
    day=h.dt.datetime(2025,12,1)
    raw=b''
    rows=''
    for i in range(1200):
        if 900<=i<920: continue
        p=150000+(i%67)*2
        raw+=h.struct.pack('>5If',i*60,p,p,p,p,1)
        t=day+h.MIN*i-h.dt.timedelta(hours=5)
        rows+=f'{t:%Y%m%d %H%M%S};'+f'{p/1000};'*4+'0\n'
    (root/'2025-12-01.bi5').write_bytes(h.lzma.compress(raw,format=h.lzma.FORMAT_ALONE))
    with h.zipfile.ZipFile(root/'data.zip','w') as z:z.writestr('DAT_ASCII_USDJPY_M1_2025.csv',rows)
    for src,path in [('dukascopy',root),('histdata',root/'data.zip')]:
        h.export(h.collect(src,'USDJPY',day,day+h.dt.timedelta(days=1),[path]),src,'USDJPY',day,day+h.dt.timedelta(days=1),root)
    a,b=root.glob('*-ohlc.csv')
    assert a.read_bytes()==b.read_bytes()
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for page in root.glob('*-2025-12.html'):
        tab=browser.new_page()
        tab.set_content(page.read_text())
        assert tab.evaluate("""data.length===1180&&data[0][0]==='2025-12-01 09:01'&&!continuous(data,900)&&continuous(data,921)&&$('method').selectedIndex===2&&$('compare').rows.length===3""")
        assert tab.evaluate("""()=>{let a=data.map(r=>r.slice());a[cut][1]+=5;return learn(a)[cut]===predictions(data)[cut]}""")
    print('PASS')
