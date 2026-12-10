"""Verify the frozen EXE, model imports, and local UI from a different CWD."""
import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("exe",type=Path)
    parser.add_argument("--models",choices=["ml","all"],required=True)
    parser.add_argument("--bundled-archive",action="store_true")
    args = parser.parse_args()
    exe = args.exe.resolve()
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        report = temp/"smoke-report.json"
        # Reproduce the Windows cp1252 startup failure even on UTF-8 runners.
        env={**os.environ,"PYTHONIOENCODING":"cp1252:strict","PYTHONUTF8":"0"}
        completed=subprocess.run([str(exe),"--research","--demo","--holdout","50","--validation","50",
                                  "--models",args.models,"--strict-models","--report",str(report)],
                                 cwd=temp,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                 check=False,timeout=600)
        sys.stdout.buffer.write(completed.stdout)
        sys.stdout.buffer.flush()
        completed.check_returncode()
        assert "Bayes (cała historia)" in completed.stdout.decode("utf-8",errors="replace")
        result=json.loads(report.read_text(encoding="utf-8"))["backtest"]
        assert result["all_requested_models_ok"], result["errors"]
        assert len(result["models"]) == (10 if args.models=="all" else 9)
        assert result["data_audit"]["source"]["kind"]=="demo"
        assert result["environment"]["frozen"]
        assert (exe.parent/"data").is_dir()
        assert not (temp/"data").exists()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        command=[str(exe),"--no-browser","--port",str(port)]
        if not args.bundled_archive:
            command.append("--demo")
        proc=subprocess.Popen(command,cwd=temp,env=env)
        try:
            base=f"http://127.0.0.1:{port}"
            for _ in range(120):
                if proc.poll() is not None: raise RuntimeError("Frozen application exited")
                try:
                    with urllib.request.urlopen(base+"/api/state",timeout=2) as r:
                        state=json.load(r)
                    break
                except OSError:
                    time.sleep(.5)
            else: raise RuntimeError("Frozen HTTP server did not start")
            if args.bundled_archive:
                manifest=json.loads((exe.parent/"data"/"source.json").read_text(encoding="utf-8"))
                assert state["source"]["kind"]=="archive"
                assert state["source"]["snapshot"]
                assert state["meta"]["count"]>=1000
                assert state["meta"]["first"]=="1957-01-27"
                assert state["meta"]["missing_ids"]==0
                assert state["meta"]["sha256"]==manifest["sha256"]
                assert state["has_stats"]
            else:
                assert state["source"]["kind"]=="demo"
            for path,marker in [("/","Lotto AI Analyzer"),("/ui.js","runBenchmark"),("/style.css","--")]:
                with urllib.request.urlopen(base+path,timeout=10) as r:
                    assert r.status==200
                    assert marker in r.read().decode("utf-8")
            # A local unauthenticated POST must be rejected.
            try:
                urllib.request.urlopen(urllib.request.Request(base+"/api/demo",data=b"",method="POST"))
            except urllib.error.HTTPError as e:
                assert e.code==403
            else: raise AssertionError("POST without local token accepted")

            # Run the new feature through the actual frozen HTTP server, on DEMO
            # only. Do not publish a real-data report or mutate the bundled archive.
            def get(path):
                with urllib.request.urlopen(base+path,timeout=10) as r:
                    return json.load(r)
            def post(path,payload):
                req=urllib.request.Request(base+path,data=json.dumps(payload).encode(),
                                            headers={"X-Local-Token":state["token"]},method="POST")
                with urllib.request.urlopen(req,timeout=10) as r:
                    assert r.status==202
            def wait_job():
                until=time.monotonic()+180
                while time.monotonic()<until:
                    now=get("/api/state")
                    if not now["busy"]:
                        assert now["error"] is None,now["error"]
                        return now
                    time.sleep(.25)
                raise RuntimeError("Analysis job timed out")
            post("/api/demo",{})
            assert wait_job()["source"]["kind"]=="demo"
            settings={"holdout":50,"validation":50,"seed":41,"models":[]}
            post("/api/backtest",settings)
            assert wait_job()["has_result"]
            single=get("/api/result")
            post("/api/multi-seed",{**settings,"count":5})
            done=wait_job()
            assert done["has_benchmark"] and done["has_result"]
            benchmark=get("/api/benchmark")
            assert benchmark["seeds"]==[41,42,43,44,45]
            assert benchmark["all_requested_models_ok"]
            assert len(benchmark["models"])==7
            assert benchmark["data_audit"]["source"]["kind"]=="demo"
            assert get("/api/result")==single
            assert get("/api/export/benchmark.json")["benchmark"]==benchmark
            assert not (exe.parent/"data"/"last-benchmark.json").exists()
            # System catalog and a full model run through the frozen program.
            catalog=get("/api/system/info")
            assert [s["size"] for s in catalog["systems"]]==list(range(7,13))
            assert [s["combinations"] for s in catalog["systems"]]==[7,28,84,210,462,924]
            models=["Random Forest","XGBoost"]+(["LSTM"] if args.models=="all" else [])
            post("/api/system/backtest",{**settings,"size":8,"models":models})
            assert wait_job()["has_system"]
            system=get("/api/system/result")
            assert system["all_requested_models_ok"],system["errors"]
            assert system["system"]["size"]==8 and system["system"]["cost_pln"]==140
            assert len(system["models"])==7+len(models)
            for model in system["models"]:
                assert len(set(model["experimental_set"]))==8
                assert sum(model["test"]["hits_hist"])==50
                assert sum(model["test"]["combinations_by_hits"])==50*28
            assert system["data_audit"]["source"]["kind"]=="demo"
            assert get("/api/export/system.json")["system_analysis"]==system
            assert get("/api/result")==single
            assert get("/api/benchmark")==benchmark
            assert not (exe.parent/"data"/"last-system-report.json").exists()
        finally:
            proc.terminate()
            proc.wait(timeout=20)
    print("Portable smoke test passed",flush=True)


if __name__=="__main__":
    main()
