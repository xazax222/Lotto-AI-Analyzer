"""Lotto 6/49: chronological research tools, not a gambling advantage."""
from __future__ import annotations
import csv, io, re, json, math, hashlib, urllib.request, time
from pathlib import Path
from datetime import datetime
from collections import Counter
import numpy as np

P = 6/49
URL = 'https://www.mbnet.com.pl/dl.txt'
CSV_URL = 'https://www.mbnet.com.pl/bazy/lotto.csv'
BASE = ['Losowy','Bayes (cała historia)','Częstość 50','Częstość 200','Trend 50/200','Przejścia','Odstępy']
ML = ['Random Forest','XGBoost','LSTM']
PMF = np.array([math.comb(6,k)*math.comb(43,6-k)/math.comb(49,6) for k in range(7)])


def parse_date(s):
    s=s.strip()
    for fmt in ('%d.%m.%Y','%Y-%m-%d','%d/%m/%Y'):
        try: return datetime.strptime(s,fmt).date().isoformat()
        except ValueError: pass
    raise ValueError(f'Niepoprawna data: {s}')


def parse_archive(raw):
    if isinstance(raw,bytes):
        try: raw=raw.decode('utf-8-sig')
        except UnicodeDecodeError: raw=raw.decode('cp1250')
    lines=[x.strip() for x in raw.splitlines() if x.strip()]
    if not lines: raise ValueError('Plik jest pusty.')
    rows=[]
    if ';' in lines[0] or lines[0].lower().startswith(('id,','numer,','nr,')):
        delim=';' if ';' in lines[0] else ','
        reader=csv.DictReader(io.StringIO('\n'.join(lines)),delimiter=delim)
        for ix,r in enumerate(reader,2):
            r={str(k).strip().lower():v for k,v in r.items() if k is not None}
            try:
                ident=int(r.get('numer') or r.get('id') or r.get('nr'))
                date=parse_date(r.get('data') or r.get('date'))
                if 'liczby' in r or 'numbers' in r:
                    ns=[int(x) for x in re.findall(r'\d+',r.get('liczby') or r.get('numbers') or '')]
                else: ns=[int(r[f'n{i}']) for i in range(1,7)]
                rows.append((ident,date,ns))
            except Exception as e: raise ValueError(f'Błąd CSV w wierszu {ix}: {e}') from e
    else:
        for ix,line in enumerate(lines,1):
            m=re.fullmatch(r'(\d+)\.?\s+(\d{2}\.\d{2}\.\d{4})\s+([0-9,\s]+)',line)
            if not m: raise ValueError(f'Błędny format TXT, wiersz {ix}.')
            rows.append((int(m[1]),parse_date(m[2]),[int(x) for x in re.findall(r'\d+',m[3])]))
    rows.sort(key=lambda r:r[0])
    if not rows: raise ValueError('Brak losowań.')
    for i,(ident,date,ns) in enumerate(rows):
        if ident<1 or len(ns)!=6 or len(set(ns))!=6 or any(n<1 or n>49 for n in ns):
            raise ValueError(f'Losowanie {ident}: wymagane 6 różnych liczb 1–49.')
        if i and (ident<=rows[i-1][0] or date<rows[i-1][1]):
            raise ValueError(f'Powtórzony numer lub odwrócona chronologia: {ident}.')
        rows[i]=(ident,date,sorted(ns))
    return rows


def canonical(rows):
    return 'id;date;n1;n2;n3;n4;n5;n6\n'+''.join(';'.join(map(str,[i,d,*ns]))+'\n' for i,d,ns in rows)


def matrix(rows):
    a=np.zeros((len(rows),49),dtype=np.int8)
    if rows: a[np.arange(len(rows))[:,None],np.array([r[2] for r in rows])-1]=1
    return a


def fetch_archive():
    errors=[]
    for url in (URL,CSV_URL):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'LottoResearch/1.0'}),timeout=25) as r:
                raw=r.read(8_000_001)
            if len(raw)>8_000_000: raise ValueError('Plik zbyt duży.')
            rows=parse_archive(raw)
            if len(rows)<1000 or rows[0][:2]!=(1,'1957-01-27') or any(r[0]!=i+1 for i,r in enumerate(rows)):
                raise ValueError('Pobrane archiwum jest niekompletne lub nie zaczyna się 27.01.1957.')
            return rows,url
        except Exception as e: errors.append(f'{url}: {e}')
    raise RuntimeError('Pobranie nie powiodło się. Pobierz dl.txt ręcznie i zaimportuj. '+'; '.join(errors))


def metadata(rows):
    if not rows: return {'count':0}
    return {'count':len(rows),'first':rows[0][1],'last':rows[-1][1], 'last_id':rows[-1][0], 'last_numbers':rows[-1][2], 'first_id':rows[0][0], 'missing_ids':rows[-1][0]-rows[0][0]+1-len(rows), 'sha256':hashlib.sha256(canonical(rows).encode()).hexdigest()}


def statistics(rows):
    a=matrix(rows); n=len(a)
    if not n: raise ValueError('Brak danych.')
    counts=a.sum(axis=0); expected=n*P
    windows={str(w):a[-w:].sum(axis=0).tolist() for w in (10,50,100,200,500)}
    gaps=[]; avg_gaps=[]
    for j in range(49):
        pos=np.flatnonzero(a[:,j]); gaps.append(int(n-1-pos[-1]) if len(pos) else n)
        avg_gaps.append(round(float(np.diff(pos).mean()),2) if len(pos)>1 else None)
    co=a.astype(np.int64).T@a.astype(np.int64); pair_expected=n*6*5/(49*48)
    pairs=sorted([(i+1,j+1,int(co[i,j])) for i in range(49) for j in range(i+1,49)],key=lambda x:-x[2])
    pearson=float(((counts-expected)**2/expected).sum()); corrected=pearson*48/43
    # The covariance of a uniform 6-of-49 sample implies the 48/43 correction.
    try:
        from scipy.stats import chi2
        chi_p=float(chi2.sf(corrected,48))
    except ImportError: chi_p=None
    nums=np.array([r[2] for r in rows]); overlap=(a[1:]*a[:-1]).sum(axis=1)
    annual=[]
    for yr in sorted(set(r[1][:4] for r in rows)):
        ix=[i for i,r in enumerate(rows) if r[1][:4]==yr]; c=a[ix].sum(axis=0)
        annual.append({'year':yr,'draws':len(ix),'counts':c.tolist()})
    return {'numbers':[{'number':i+1,'count':int(counts[i]),'rate':float(counts[i]/n),'z':float((counts[i]-expected)/math.sqrt(n*P*(1-P))),'gap':gaps[i],'avg_gap':avg_gaps[i],**{f'w{w}':v[i] for w,v in windows.items()}} for i in range(49)],'expected':expected,'chi2':corrected,'chi_p':chi_p,'pair_expected':pair_expected,'pairs_top':pairs[:15],'pairs_bottom':pairs[-15:][::-1], 'cooccurrence':co.tolist(),'annual':annual,'mean_sum':float(nums.sum(axis=1).mean()),'mean_span':float((nums[:,-1]-nums[:,0]).mean()),'odd_hist':np.bincount((nums%2).sum(axis=1),minlength=7).tolist(),'overlap_hist':np.bincount(overlap,minlength=7).tolist(),'mean_overlap':float(overlap.mean()) if len(overlap) else None}


def features(a):
    """Row t uses only draws 0..t-1. Last row is genuinely future-facing."""
    n=len(a); cum=np.vstack([np.zeros((1,49)),np.cumsum(a,axis=0)])
    f=np.empty((n+1,49,10),dtype=np.float32)
    ages=np.zeros(49,dtype=int); trans=np.zeros((49,49)); denom=np.zeros(49)
    hazard_total=np.zeros((5,49)); hazard_hits=np.zeros((5,49))
    buckets=np.array([1,3,7,15])
    for t in range(n+1):
        if t:
            y=a[t-1]; old_bucket=np.digitize(ages,buckets)
            hazard_total[old_bucket,np.arange(49)]+=1
            hazard_hits[old_bucket,np.arange(49)]+=y
            ages=np.where(y,0,ages+1)
            if t>=2:
                prev=a[t-2]; trans+=np.outer(prev,y); denom+=prev
        prior=(cum[t]+200*P)/(t+200)
        f[t,:,0]=prior
        for k,w in enumerate((10,50,100,200,500),1):
            start=max(0,t-w); f[t,:,k]=(cum[t]-cum[start]+20*P)/(t-start+20)
        f[t,:,6]=np.minimum(ages,60)/60
        f[t,:,7]=a[t-1] if t else 0
        if t:
            prev=a[t-1].astype(bool)
            f[t,:,8]=((trans[prev]+100*P)/(denom[prev,None]+100)).mean(axis=0)
        else: f[t,:,8]=P
        b=np.digitize(ages,buckets)
        f[t,:,9]=(hazard_hits[b,np.arange(49)]+100*P)/(hazard_total[b,np.arange(49)]+100)
    return f


def fast_scores(f):
    return {'Bayes (cała historia)':f[:,0],'Częstość 50':f[:,2],'Częstość 200':f[:,4],'Trend 50/200':f[:,2]+0.5*(f[:,2]-f[:,4]),'Przejścia':f[:,8],'Odstępy':f[:,9]}


def top6(scores,rng):
    # Random tie breaks; no reliance on a small-number ordering.
    ix=np.lexsort((rng.random(49),np.asarray(scores)))[-6:]
    return np.sort(ix)


def ml_scores(name, f, a, start, end, seed, step=250):
    """Fit only on observations strictly before prediction; periodically refit."""
    scores={}
    for t in range(start,end+1,step):
        train_start=max(100,t-2500)
        if name=='LSTM':
            import torch
            from torch import nn
            torch.manual_seed(seed+t); torch.set_num_threads(1)
            seq=12
            x=np.stack([a[j-seq:j] for j in range(max(seq,train_start),t)]).astype('float32')
            y=a[max(seq,train_start):t].astype('float32')
            class Net(nn.Module):
                def __init__(self):
                    super().__init__(); self.lstm=nn.LSTM(49,32,batch_first=True); self.out=nn.Linear(32,49)
                def forward(self,x): return self.out(self.lstm(x)[0][:,-1])
            model=Net(); opt=torch.optim.Adam(model.parameters(),lr=.003); loss_fn=nn.BCEWithLogitsLoss()
            xt=torch.from_numpy(x); yt=torch.from_numpy(y)
            for _ in range(6):
                for batch in torch.randperm(len(x)).split(128):
                    opt.zero_grad(); loss=loss_fn(model(xt[batch]),yt[batch]); loss.backward(); opt.step()
            model.eval()
            with torch.no_grad():
                future=np.stack([a[j-seq:j] for j in range(t,min(end+1,t+step))]).astype('float32')
                pred=torch.sigmoid(model(torch.from_numpy(future))).numpy()
        else:
            if name=='Random Forest':
                from sklearn.ensemble import RandomForestClassifier
                model=RandomForestClassifier(n_estimators=50,max_depth=6,min_samples_leaf=100,random_state=seed+t,n_jobs=2)
            elif name=='XGBoost':
                from xgboost import XGBClassifier
                model=XGBClassifier(n_estimators=50,max_depth=3,learning_rate=.08,subsample=.8,colsample_bytree=.8,n_jobs=2,random_state=seed+t,eval_metric='logloss')
            else: raise ValueError(name)
            # Keep memory and runtime modest; all features contain full-history summaries.
            model.fit(f[train_start:t].reshape(-1,f.shape[-1]),a[train_start:t].reshape(-1))
            pred=model.predict_proba(f[t:min(end+1,t+step)].reshape(-1,f.shape[-1]))[:,1].reshape(-1,49)
        for j,s in enumerate(pred,t): scores[j]=s
    return scores


def summary(hits):
    h=np.array(hits,dtype=int); n=len(h); hist=np.bincount(h,minlength=7)
    # Exact null distribution for the sum of independent hypergeometric overlaps.
    dist=np.array([1.0])
    for _ in range(n): dist=np.convolve(dist,PMF)
    # p-value is one-sided: unusually high number of hits, not a proof of future advantage.
    pval=float(min(1.0,dist[int(h.sum()):].sum()))
    return {'draws':n,'mean':float(h.mean()),'total':int(h.sum()),'hist':hist.tolist(),'ge3':int(hist[3:].sum()),'p':pval,'expected_mean':36/49,'expected_hist':(n*PMF).tolist()}


def mc_null(n, observed, seed=41, trials=10000):
    rng=np.random.default_rng(seed); hist=np.arange(7); sums=np.zeros(trials,dtype=int)
    # Sampling multinomial is equivalent to simulating every overlap independently.
    sums=rng.multinomial(n,PMF,size=trials)@hist
    return {'trials':trials,'mean':float(sums.mean()/n),'low':float(np.quantile(sums/n,.025)),'high':float(np.quantile(sums/n,.975)),'p':float((1+(sums>=observed).sum())/(trials+1))}


def backtest(rows, holdout=500, validation=500, seed=41, models=None, progress=None):
    if holdout<20 or validation<20 or holdout+validation+300>len(rows): raise ValueError('Potrzeba co najmniej 300 wcześniejszych losowań oraz dwóch bloków testowych po min. 20.')
    if seed<0 or seed>2**31-1: raise ValueError('Ziarno 0–2147483647.')
    a=matrix(rows); n=len(a); start=n-holdout-validation; cut=n-holdout
    f=features(a); names=BASE+[m for m in ML if models and m in models]
    results=[]; errors=[]
    for mi,name in enumerate(names):
        if progress: progress(f'Model {mi+1}/{len(names)}: {name}')
        rng=np.random.default_rng(seed+mi*1000)
        model_started=time.perf_counter()
        try:
            pred=ml_scores(name,f,a,start,n,seed+mi) if name in ML else None
            picks=[]; hits=[]
            for t in range(start,n+1):
                if name=='Losowy': s=np.zeros(49)
                elif pred is not None: s=pred[t]
                else: s=fast_scores(f[t])[name]
                ix=top6(s,rng); picks.append((ix+1).tolist())
                if t<n: hits.append(int(a[t,ix].sum()))
            v=summary(hits[:validation]); test=summary(hits[validation:]); next_pick=picks[-1]
            results.append({'name':name,'validation':v,'test':test,'next':next_pick,'test_hits':hits[validation:], 'elapsed_seconds':round(time.perf_counter()-model_started,3)})
        except ImportError as e: errors.append(f'{name}: brak opcjonalnej biblioteki ({e}).')
        except Exception as e:
            if name in ML: errors.append(f'{name}: {type(e).__name__}: {e}')
            else: raise
    # Choose only by validation, never by the holdout. Random is a valid comparator, not a discovery.
    candidates=[r for r in results if r['name']!='Losowy']; winner=max(candidates,key=lambda r:r['validation']['mean'])
    vwin=winner['validation']; twin=winner['test']
    # This gate is exploratory, especially if a user repeatedly changes settings.
    # Independent preregistered replication is required before claiming a real edge.
    passed=bool(vwin['mean']>36/49 and twin['mean']>36/49 and twin['p']<.05)
    return {'models':results,'errors':errors,'selected':winner['name'],'signal':passed,'selected_next':winner['next'],'monte_carlo':mc_null(holdout,twin['total'],seed),'validation_range':[rows[start][1],rows[cut-1][1]],'test_range':[rows[cut][1],rows[-1][1]],'training_before':rows[start-1][1],'seed':seed,'random_reference':36/49,'data_sha256':metadata(rows)['sha256']}
