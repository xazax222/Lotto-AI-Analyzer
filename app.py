"""Local-only web application. No cloud API, no betting integration."""
from __future__ import annotations
import argparse, csv, io, json, os, secrets, sys, threading, traceback, webbrowser
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import numpy as np
import core
import research
import system_analysis

# Bundled UI is read-only; portable data lives beside the executable.
ROOT=Path(__file__).resolve().parent
HOME=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else ROOT
DATA=HOME/'data'
DATA.mkdir(exist_ok=True)
DB=DATA/'lotto.csv'; META=DATA/'source.json'
TOKEN=secrets.token_urlsafe(24)
LOCK=threading.RLock()
STATE={'busy':False,'status':'Gotowy','error':None,'rows':[],'source':None,'stats':None,'result':None,'benchmark':None,'benchmark_revision':0,'system_result':None,'system_revision':0}


def synthetic(n=7441, seed=123, biased=False):
    rng=np.random.default_rng(seed); start=date(2000,1,1)
    probs=np.ones(49); probs[:6]=3 if biased else 1; probs/=probs.sum()
    return [(i+1,(start+timedelta(days=i)).isoformat(),sorted((rng.choice(49,6,replace=False,p=probs)+1).tolist())) for i in range(n)]


def save_data(rows, source):
    for path, content in ((DB,core.canonical(rows)),(META,json.dumps({'source':source,'sha256':core.metadata(rows)['sha256']},ensure_ascii=False))):
        tmp=path.with_suffix(path.suffix+'.tmp'); tmp.write_text(content,encoding='utf-8'); os.replace(tmp,path)


def install_data(rows, source, persist=True):
    stats=core.statistics(rows)
    if persist: save_data(rows,source)
    with LOCK:
        STATE.update(rows=rows,source=source,stats=stats,result=None,benchmark=None,system_result=None)


def load_saved():
    if DB.exists():
        try:
            rows=core.parse_archive(DB.read_bytes()); source={'kind':'import','label':'Lokalne archiwum'}
            if META.exists():
                meta=json.loads(META.read_text(encoding='utf-8'))
                if meta.get('sha256')==core.metadata(rows)['sha256']: source=meta['source']
            install_data(rows,source,False)
        except Exception as e: STATE['error']=f'Nie można otworzyć zapisanej bazy: {e}'


def update_status(msg):
    with LOCK: STATE['status']=msg


def start_job(fn):
    with LOCK:
        if STATE['busy']: raise ValueError('Trwa już operacja.')
        STATE.update(busy=True,error=None,status='Rozpoczynam...')
    def run():
        try:
            fn(); update_status('Zakończono')
        except Exception as e:
            with LOCK: STATE.update(error=str(e),status='Błąd')
            traceback.print_exc()
        finally:
            with LOCK: STATE['busy']=False
    threading.Thread(target=run,daemon=True).start()


def state_view():
    with LOCK:
        return {'busy':STATE['busy'],'status':STATE['status'],'error':STATE['error'],'meta':core.metadata(STATE['rows']),'source':STATE['source'],'has_stats':STATE['stats'] is not None,'has_result':STATE['result'] is not None,'has_benchmark':STATE['benchmark'] is not None,'benchmark_revision':STATE['benchmark_revision'],'has_system':STATE['system_result'] is not None,'system_revision':STATE['system_revision']}


def download_job():
    update_status('Pobieranie archiwum MBNet...')
    try:
        rows,url=core.fetch_archive()
    except Exception as exc:
        with LOCK:
            has_local=bool(STATE['rows']) and (STATE['source'] or {}).get('kind')!='demo'
        if has_local:
            raise RuntimeError('Nie można zaktualizować archiwum. Zachowano lokalną bazę; możesz wybrać Uruchom test. '+str(exc)) from exc
        raise RuntimeError('Brak lokalnego archiwum. Pobierz plik Lotto-public-archive z GitHub Actions i zaimportuj lotto.csv. '+str(exc)) from exc
    with LOCK:
        old=STATE['rows']; src=STATE['source'] or {}
        if old and src.get('kind')=='archive' and rows[-1][0]<old[-1][0]: raise ValueError('Serwer zwrócił starszą bazę; zachowano dotychczasową.')
    update_status('Sprawdzanie i zapisywanie danych...'); install_data(rows,{'kind':'archive','label':'MBNet (nieoficjalne archiwum)','url':url})


def analysis_job(holdout,validation,seed,models):
    with LOCK:
        rows=list(STATE['rows']); source=STATE['source']; stats=STATE['stats']
        STATE['result']=None
    update_status('Obliczanie cech historycznych...')
    result=research.analyze(rows,source,holdout,validation,seed,models,update_status)
    if source and source.get('kind')!='demo':
        research.write_report(DATA/'last-report.json',result,stats)
    with LOCK: STATE['result']=result


def benchmark_job(holdout,validation,seed,count,models):
    with LOCK:
        rows=list(STATE['rows']); source=STATE['source']
    result=research.multi_seed(rows,source,holdout,validation,seed,count,models,update_status)
    if source and source.get('kind')!='demo':
        research.write_benchmark(DATA/'last-benchmark.json',result)
    with LOCK:
        STATE['benchmark']=result
        STATE['benchmark_revision']+=1


def system_job(size,holdout,validation,seed,models):
    with LOCK:
        rows=list(STATE['rows']); source=STATE['source']
    result=system_analysis.analyze(rows,source,size,holdout,validation,seed,models,update_status)
    if source and source.get('kind')!='demo':
        system_analysis.write_report(DATA/'last-system-report.json',result)
    with LOCK:
        STATE['system_result']=result
        STATE['system_revision']+=1


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt,*args): pass
    def reply(self,data,content_type='application/json; charset=utf-8',status=200,filename=None):
        if isinstance(data,bytes): body=data
        else: body=json.dumps(data,ensure_ascii=False,allow_nan=False).encode('utf-8')
        self.send_response(status); self.send_header('Content-Type',content_type); self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        if filename: self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
        self.end_headers(); self.wfile.write(body)
    def authorized_host(self):
        port=self.server.server_port
        return self.headers.get('Host') in (f'127.0.0.1:{port}',f'localhost:{port}')
    def do_GET(self):
        if not self.authorized_host(): return self.reply({'error':'Nieprawidłowy host.'},status=403)
        path=urlparse(self.path).path
        if path in ('/','/style.css','/ui.js'):
            name={'/':'index.html','/style.css':'style.css','/ui.js':'ui.js'}[path]
            mime={'/':'text/html','/style.css':'text/css','/ui.js':'text/javascript'}[path]+'; charset=utf-8'
            return self.reply((ROOT/'static'/name).read_bytes(),mime)
        if path=='/api/state': return self.reply({**state_view(),'token':TOKEN})
        if path=='/api/stats':
            with LOCK: return self.reply(STATE['stats'])
        if path=='/api/result':
            with LOCK: return self.reply(STATE['result'])
        if path=='/api/system/info': return self.reply(system_analysis.catalog())
        if path=='/api/system/result':
            with LOCK: return self.reply(STATE['system_result'])
        if path=='/api/export/system.json':
            with LOCK:
                if STATE['system_result'] is None:
                    return self.reply({'error':'Brak zakończonej analizy systemowej.'},status=404)
                raw=json.dumps({'system_analysis':STATE['system_result']},ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')
            return self.reply(raw,'application/json; charset=utf-8',filename='lotto-system-report.json')
        if path=='/api/benchmark':
            with LOCK: return self.reply(STATE['benchmark'])
        if path=='/api/export/benchmark.json':
            with LOCK:
                if STATE['benchmark'] is None:
                    return self.reply({'error':'Brak zakończonego benchmarku.'},status=404)
                raw=json.dumps({'benchmark':STATE['benchmark']},ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')
            return self.reply(raw,'application/json; charset=utf-8',filename='lotto-benchmark.json')
        if path=='/api/export/lotto.csv':
            with LOCK: raw=core.canonical(STATE['rows']).encode('utf-8-sig')
            return self.reply(raw,'text/csv; charset=utf-8',filename='lotto.csv')
        if path=='/api/export/report.json':
            with LOCK:
                data={**state_view(),'statistics':STATE['stats'],'backtest':STATE['result']}
            return self.reply(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False).encode(),'application/json; charset=utf-8',filename='lotto-report.json')
        return self.reply({'error':'Nieznana ścieżka.'},status=404)
    def do_POST(self):
        if not self.authorized_host() or self.headers.get('X-Local-Token')!=TOKEN:
            return self.reply({'error':'Brak autoryzacji lokalnej.'},status=403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<=n<=8_000_000: raise ValueError('Przekroczony limit pliku (8 MB).')
            raw=self.rfile.read(n); path=urlparse(self.path).path
            if path=='/api/download': start_job(download_job)
            elif path=='/api/import':
                def imp():
                    update_status('Sprawdzanie pliku...'); rows=core.parse_archive(raw)
                    install_data(rows,{'kind':'import','label':'Import ręczny – źródło niezweryfikowane'})
                start_job(imp)
            elif path=='/api/demo':
                def demo():
                    update_status('Generowanie danych syntetycznych...'); install_data(synthetic(),{'kind':'demo','label':'DEMO – dane syntetyczne, nie wyniki Lotto'},False)
                start_job(demo)
            elif path in ('/api/backtest','/api/update-and-test','/api/multi-seed','/api/system/backtest'):
                args=json.loads(raw); holdout=int(args.get('holdout',500)); validation=int(args.get('validation',500)); seed=int(args.get('seed',41))
                if not 20<=holdout<=3000 or not 20<=validation<=3000: raise ValueError('Zakres obu bloków: 20–3000 losowań.')
                if not 0<=seed<=2**31-1: raise ValueError('Nieprawidłowe ziarno.')
                models=args.get('models',[])
                if not isinstance(models,list) or any(m not in core.ML for m in models): raise ValueError('Nieznany model.')
                if path=='/api/update-and-test':
                    def update_and_test():
                        download_job()
                        analysis_job(holdout,validation,seed,models)
                    start_job(update_and_test)
                else:
                    with LOCK:
                        if len(STATE['rows'])<300+holdout+validation: raise ValueError('Za mało danych dla wybranych bloków.')
                    if path=='/api/multi-seed':
                        count=args.get('count',5)
                        research.seed_plan(seed,count)
                        start_job(lambda:benchmark_job(holdout,validation,seed,count,models))
                    elif path=='/api/system/backtest':
                        size=system_analysis.validate_size(args.get('size'))
                        start_job(lambda:system_job(size,holdout,validation,seed,models))
                    else:
                        start_job(lambda:analysis_job(holdout,validation,seed,models))
            else: return self.reply({'error':'Nieznana ścieżka.'},status=404)
            return self.reply({'ok':True},status=202)
        except Exception as e: return self.reply({'error':str(e)},status=400)


def configure_console():
    """Keep Polish diagnostics safe in legacy Windows consoles and redirected pipes."""
    for stream in (sys.stdout,sys.stderr):
        if stream is None or not hasattr(stream,'reconfigure'):
            continue
        if stream.isatty():
            # Keep the actual console code page, escaping only unsupported glyphs.
            stream.reconfigure(errors='backslashreplace')
        else:
            # Pipes/files have no terminal code page; emit deterministic UTF-8.
            stream.reconfigure(encoding='utf-8',errors='backslashreplace')


def main():
    configure_console()
    p=argparse.ArgumentParser(description='Lotto AI Analyzer – lokalne laboratorium statystyczne')
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--no-browser',action='store_true')
    p.add_argument('--demo',action='store_true',help='Jawnie oznaczone dane syntetyczne')
    p.add_argument('--research',action='store_true',help='Wykonaj analizę i zakończ bez serwera')
    p.add_argument('--download',action='store_true',help='Pobierz pełne archiwum MBNet w trybie --research')
    p.add_argument('--archive-file',type=Path,help='Import TXT/CSV w trybie --research')
    p.add_argument('--report',type=Path,help='Ścieżka raportu JSON')
    p.add_argument('--validation',type=int,default=500)
    p.add_argument('--holdout',type=int,default=500)
    p.add_argument('--seed',type=int,default=41)
    p.add_argument('--seed-count',type=int,choices=[1,*research.SEED_COUNTS],default=1,help='Multi-Seed: 5, 10, 20 lub 50 powtórzeń')
    p.add_argument('--models',choices=['base','ml','all'],default='base',help='base: statystyka; ml: RF/XGB; all: RF/XGB/LSTM')
    p.add_argument('--strict-models',action='store_true',help='Zakończ błędem, jeśli nie wykonano wszystkich wybranych modeli')
    p.add_argument('--version',action='version',version=research.VERSION)
    args=p.parse_args()
    if args.research:
        if sum((args.download,bool(args.archive_file),args.demo))!=1:
            p.error('--research wymaga dokładnie jednego: --download, --archive-file albo --demo')
        if not (20<=args.holdout<=3000 and 20<=args.validation<=3000 and 0<=args.seed<=2**31-1):
            p.error('Nieprawidłowe parametry walidacji, testu lub ziarna')
        if args.download:
            rows,url=core.fetch_archive()
            source={'kind':'archive','label':'MBNet (nieoficjalne archiwum)','url':url}
        elif args.archive_file:
            if args.archive_file.stat().st_size>8_000_000: p.error('Plik większy niż 8 MB')
            rows=core.parse_archive(args.archive_file.read_bytes())
            source={'kind':'import','label':'Import ręczny – źródło niezweryfikowane'}
        else:
            rows=synthetic(500)
            source={'kind':'demo','label':'DEMO – dane syntetyczne'}
        models={'base':[], 'ml':core.ML[:2], 'all':core.ML}[args.models]
        if args.seed_count==1:
            result=research.analyze(rows,source,args.holdout,args.validation,args.seed,models,
                                    lambda msg:print(msg,flush=True))
            target=args.report or DATA/('demo-report.json' if args.demo else 'last-report.json')
            research.write_report(target,result,core.statistics(rows))
        else:
            result=research.multi_seed(rows,source,args.holdout,args.validation,args.seed,args.seed_count,models,
                                       lambda msg:print(msg,flush=True))
            target=args.report or DATA/('demo-benchmark.json' if args.demo else 'last-benchmark.json')
            research.write_benchmark(target,result)
        print(f'Raport: {target} | modeli: {len(result["models"])}',flush=True)
        if args.strict_models and not result['all_requested_models_ok']:
            print(json.dumps(result['errors'],ensure_ascii=False),file=sys.stderr)
            return 2
        return 0
    if args.download or args.archive_file or args.report or args.strict_models or args.seed_count!=1:
        p.error('Opcje analizy wymagają --research')
    load_saved()
    if args.demo: install_data(synthetic(),{'kind':'demo','label':'DEMO – dane syntetyczne'},False)
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler); url=f'http://127.0.0.1:{server.server_port}'
    print(f'Lotto AI Analyzer: {url}\nCtrl+C kończy pracę. Dane i obliczenia są lokalne.',flush=True)
    if not args.no_browser: threading.Timer(.3,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

if __name__=='__main__': raise SystemExit(main())
