import os,sys,tempfile,contextlib,io,time,threading,subprocess,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
os.environ["HF_HUB_OFFLINE"]="1"
print("Loading API",flush=True)
from backend import database as db,main
from backend.models import Grievance
from backend.rag.retriever import retrieve_documents
from fastapi.testclient import TestClient
print("Local RAG",[(x["source"],x["page"]) for x in retrieve_documents("Public water pipe leak",city="Phagwara")],flush=True)
with tempfile.TemporaryDirectory() as tmp:
    db.DATABASE_PATH=Path(tmp)/"test.db"
    with TestClient(main.app) as c:
        print("CORS",c.options("/analyze",headers={"Origin":"http://127.0.0.1:5173","Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"content-type"}).headers.get("access-control-allow-origin"),flush=True)
        g=Grievance(main_issue="Synthetic leak",department="Water",urgency=2,urgency_number_indicates="Low",urgency_reason="Test",recommended_action="Inspect")
        key=db.save_complaint("Synthetic fixture",g)
        assert c.get("/complaints").json()[0]["id"]==key
        assert c.delete(f"/complaints/{key}").is_success
        assert c.get("/complaints").json()==[]
        print("Database save/list/delete OK",flush=True)
        import backend.ai_analyze as ai
        ai.groq_client=ai.groq_client.with_options(timeout=30,max_retries=0)
        for route,kw in [("/analyze",{"json":{"complaint":"A public water pipe is leaking on Model Town Road in Phagwara."}}),("/analyze-image",{"files":{"file":("test.png",Path(os.environ["CIVIC_IMAGE"]).read_bytes(),"image/png")}})]:
            with contextlib.redirect_stdout(io.StringIO()) as log:
                res=c.post(route,**kw)
            print(route,res.status_code,flush=True)
            if res.is_success:
                assert any(x["id"]==res.json()["id"] for x in c.get("/complaints").json())
                print("Saved",res.json()["department"],flush=True)
            else:
                import re
                diag=re.sub(r'gsk_[A-Za-z0-9_-]+','[redacted]',log.getvalue())
                print(diag[-1500:],flush=True)
