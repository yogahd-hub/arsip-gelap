# python render.py <frame awal> <frame akhir> <port>
import sys,os,base64,time,threading,http.server
from playwright.sync_api import sync_playwright
# mode selang-seling: python render.py <mulai> <akhir> <port> <langkah>
a,b,port=map(int,sys.argv[1:4]);st=int(sys.argv[4]) if len(sys.argv)>4 else 1;FN=os.environ.get('FN','draw');X=os.environ.get('QX','');W=os.environ.get('RW','1080')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
sv=http.server.ThreadingHTTPServer(('127.0.0.1',port),Q);threading.Thread(target=sv.serve_forever,daemon=True).start()
os.makedirs('fr',exist_ok=True);errs=[]
with sync_playwright() as p:
    br=p.chromium.launch(channel=os.environ.get('CH') or None,args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=br.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:print(m.text[:300]) if m.type=='error' else None)
    pg.goto(f'http://127.0.0.1:{port}/z.html?fx=1&w={W}{X}');pg.wait_for_function('window.ready===1',timeout=120000)
    t0=time.time()
    for i in range(a,b,st):
        d=base64.b64decode(pg.evaluate('t=>'+FN+'(t)',i/24).split(',')[1]);open(f'fr/{i:05d}.jpg','wb').write(d)
    print(len(range(a,b,st)),'frame',round(time.time()-t0,1),'detik',errs)
sys.exit(1 if errs else 0)
