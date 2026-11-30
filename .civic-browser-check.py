import os,sys,threading,tempfile,subprocess,time,json,urllib.request,shutil
from pathlib import Path
import websocket
sys.path.insert(0,str(Path.cwd()))
os.environ["HF_HUB_OFFLINE"]="1"
from backend import database as db,main
import uvicorn
from backend.models import Grievance
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    db.DATABASE_PATH=Path(tmp)/"ui.db"
    db.create_table()
    db.save_complaint("Synthetic regression fixture",Grievance(main_issue="Synthetic water leak",department="Water Supply",urgency=4,urgency_number_indicates="High",urgency_reason="Leak",recommended_action="Inspect"))
    server=uvicorn.Server(uvicorn.Config(main.app,host="127.0.0.1",port=8000,log_level="error"))
    th=threading.Thread(target=server.run,daemon=True); th.start()
    for _ in range(60):
        if server.started: break
        time.sleep(.1)
    assert server.started,"Port 8000 unavailable"
    from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
    import functools
    web=ThreadingHTTPServer(("127.0.0.1",5173),functools.partial(SimpleHTTPRequestHandler,directory="frontend/dist"))
    threading.Thread(target=web.serve_forever,daemon=True).start()
    browser=subprocess.Popen([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe","--headless=new","--disable-gpu","--disable-background-networking","--no-first-run","--remote-debugging-port=0","--user-data-dir="+tmp,"http://127.0.0.1:5173"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        portfile=Path(tmp)/"DevToolsActivePort"
        for _ in range(100):
            if portfile.exists(): break
            time.sleep(.2)
        port=portfile.read_text().splitlines()[0]
        pages=json.load(urllib.request.urlopen("http://127.0.0.1:"+port+"/json"))
        ws=websocket.create_connection(next(p["webSocketDebuggerUrl"] for p in pages if "5173" in p["url"]),suppress_origin=True,timeout=6)
        seq=0
        def js(code):
            global seq
            seq+=1
            ws.send(json.dumps(dict(id=seq,method="Runtime.evaluate",params=dict(expression=code,returnByValue=True))))
            while True:
                msg=json.loads(ws.recv())
                if msg.get("id")==seq: return msg["result"]["result"].get("value")
        def wait(text):
            for _ in range(100):
                if js("document.body.innerText.includes("+json.dumps(text)+")"): return
                time.sleep(.1)
            raise RuntimeError("Missing text "+text)
        def click(text):
            assert js("Array.from(document.querySelectorAll('button')).find(b=>b.innerText.trim().endsWith("+json.dumps(text)+"))?.click() === undefined")
        wait("Report a"); click("Complaints"); wait("Synthetic water leak"); click("View details"); wait("Synthetic regression fixture"); click("Departments"); wait("Water Supply"); click("Settings"); wait("Appearance"); click("Submit complaint"); wait("Complaint details")
        print("PASS browser home, dashboard loaded via API, details, departments, settings, submission form",flush=True)
    finally:
        browser.terminate(); browser.wait(); web.shutdown();server.should_exit=True
