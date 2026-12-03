"""Task 07 orchestration: isolated network and sequential local workloads."""
import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPS = ROOT / 'data/analysis/task07_chain'
SMOKE = ROOT / 'data/generation/smoke_v1'
STEP = ROOT / 'scripts/discovery/run_task07_step.py'
MODELS = [('llama3.1:8b', 4.9), ('gemma2:9b', 5.4), ('mistral-nemo:12b', 7.1), ('aya-expanse:8b', 5.1), ('gemma3:12b', 8.1), ('phi4:14b', 9.1)]


def stamp():
    return datetime.now(timezone(timedelta(hours=1))).isoformat()


def notice(step, status, detail=''):
    with (ROOT / 'AVISOS_CLAUDE.md').open('a', encoding='utf-8') as f:
        f.write(f'{stamp()} | TAREA 07 {step} | {status} | {detail}\n')


def user_key():
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as reg:
        return winreg.QueryValueEx(reg, 'GEMINI_API_KEY')[0]


def probe():
    result = {'ok': False}
    try:
        key = user_key()
        result.update(present=bool(key), length=len(key))
        sys.path.insert(0, str(ROOT / 'generacion/scripts'))
        from generate_documents import _post
        _post('https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent',
              {'contents':[{'parts':[{'text':'Responde OK.'}]}], 'generationConfig':{'maxOutputTokens':64,'temperature':0}},
              {'x-goog-api-key':key}, timeout=60)
        result['ok'] = True
    except urllib.error.HTTPError as exc:
        result['http_status'] = exc.code
    except Exception as exc:
        result['error_type'] = type(exc).__name__
    OPS.mkdir(parents=True, exist_ok=True)
    (OPS / 'gemini_probe.json').write_text(json.dumps(result), encoding='utf-8')
    notice('G0', 'terminado' if result['ok'] else 'fallido', f'Prueba mínima Gemini: {result}')
    print(json.dumps(result))


def tag(model):
    return model.replace(':','_').replace('/','_')


def execute(name, args, expected=None, kind=None, output=None):
    start = time.monotonic()
    result = {'step':name,'status':'fallido'}
    try:
        with (OPS / f'{name}.stdout.log').open('w',encoding='utf-8') as out, (OPS / f'{name}.stderr.log').open('w',encoding='utf-8') as err:
            rc = subprocess.run([sys.executable,str(STEP),*map(str,args)], cwd=ROOT,stdout=out,stderr=err).returncode
        result.update(returncode=rc,status='terminado' if rc==0 else 'fallido')
        if rc==0 and kind:
            if kind=='facts':
                count=len(list(Path(output).glob('cc_onco*.json')))
            else:
                rows=[json.loads(l) for l in Path(output).read_text(encoding='utf-8').splitlines() if l.strip()]
                if kind=='generation': count=sum(r.get('status')=='ok' for r in rows)
                elif kind=='judge': count=sum('coverage' in r and 'claims' in r and not r.get('judge_error') for r in rows)
                else: count=len(rows)
            result['ok']=count
            if expected is not None and count != expected: result['status']='fallido'
    except Exception as exc:
        result['error_type']=type(exc).__name__
    finally:
        result['seconds']=round(time.monotonic()-start,2)
        with (OPS/'steps.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(result)+'\n')
        notice(name,result['status'],f'{result}; logs locales data/analysis/task07_chain/.')
    return result


def generation(model, cases, destination, prefix):
    common=['generacion/scripts/generate_documents.py','--facts-dir','data/facts/dev_v1_reference','--cases',','.join(cases),'--models',model,'--cantemist-zip','data/discovery/spanish_cantemist/cantemist.zip','--exclude-ids','generacion/EXCLUIR_POOL_RAG_v1.txt','--out',str(destination),'--pause','6']
    execute(prefix+'_T1',common+['--strategies','zero,few,rag','--doc-types','T1'])
    execute(prefix+'_T2T3',common+['--strategies','zero','--doc-types','T2,T3'],len(cases)*5,'generation',destination)


def evaluate(name, source, output, judge=None, expected=None):
    args=['generacion/scripts/evaluate_documents.py','--generations',str(source),'--facts-dir','data/facts/dev_v1_reference','--cantemist-zip','data/discovery/spanish_cantemist/cantemist.zip','--out',str(output)]
    return execute(name,args+(['--judge',judge] if judge else ['--no-judge']),expected,'judge' if judge else 'evaluation',output)


def calibrate(model, source):
    dest=SMOKE/f'calibracion_{tag(model)}.json'
    execute('calibrate_'+tag(model),['generacion/calibracion/calibrar_juez.py','--judge-jsonl',source,'--human-coverage','generacion/calibracion/ETIQUETAS_HUMANAS_COBERTURA_T1_smoke_v1.csv','--human-errors','generacion/calibracion/INVENCIONES_HUMANAS_T1_smoke_v1.json','--out',dest])
    try:
        obj=json.loads(dest.read_text(encoding='utf-8'))
        score=obj['coverage']['kappa']; recall=obj['human_error_recall']['recall'] or 0
        notice('calibracion '+model,'resultado',f"kappa={score}; acuerdo={obj['coverage']['acuerdo']}; recall_errores={recall}; pares={obj['coverage']['n']}; faltantes={obj.get('coverage_missing_pairs')}")
        if obj.get('coverage_missing_pairs') or obj['coverage']['n'] != 195: return None
        return score,recall,model
    except Exception:
        return None


def gemini(config):
    if not json.loads((OPS/'gemini_probe.json').read_text())['ok']:
        notice('G1-G3','bloqueado','G0 falló; no se lanzan llamadas adicionales.')
        return
    os.environ['GEMINI_API_KEY']=user_key()
    out=ROOT/'data/facts/dev_v1/extractor_v1_gemini25flash'
    execute('G1_extract',['generacion/scripts/extract_facts.py','--cases',','.join(config['dev']),'--model','gemini:gemini-2.5-flash','--cantemist-zip','data/discovery/spanish_cantemist/cantemist.zip','--out-dir',out,'--notice-file','AVISOS_CLAUDE.md'],10,'facts',out)
    comparison=ROOT/'data/facts/dev_v1/comparacion_gemini25flash.csv'
    execute('G1_compare',['generacion/scripts/compare_fact_sheets.py','--ref','data/facts/dev_v1_reference','--cand',out,'--cantemist-zip','data/discovery/spanish_cantemist/cantemist.zip','--csv',comparison])
    try:
        rows=list(csv.DictReader(comparison.open(encoding='utf-8-sig'),delimiter=';'))
        total=sum(int(r['hechos_ref']) for r in rows); critical=sum(int(r['criticos_ref']) for r in rows)
        notice('G1 recall','resultado',f"global_aprox={sum(float(r['recall'])*int(r['hechos_ref']) for r in rows)/total:.3f}; critico_aprox={sum(float(r['recall_criticos'])*int(r['criticos_ref']) for r in rows)/critical:.3f}; basado en recalls redondeados por caso.")
    except Exception: notice('G1 recall','fallido','Consultar CSV local.')
    generated=SMOKE/'gen_gemini25flash.jsonl'
    generation('gemini:gemini-2.5-flash',config['contrast'],generated,'G2_generate')
    evaluate('G2_auto',generated,SMOKE/'eval_auto_gemini25flash.jsonl',expected=len(config['contrast'])*5)
    judge=SMOKE/'eval_juez_gemini25flash_T1.jsonl'
    evaluate('G3_judge',SMOKE/'gen_qwen.jsonl',judge,'gemini:gemini-2.5-flash',6)
    calibrate('gemini25flash',judge)


def local(config):
    # Network downloads are independent; all model inference stays sequential here.
    state='fallido'
    try:
        hardware={'models_dir':config['model_dir'], 'disk_free_bytes':shutil.disk_usage(config['model_dir']).free, 'vram_gib':config['vram_gib']}
        try:
            hardware['nvidia_smi']=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total,memory.used','--format=csv'],capture_output=True,text=True).stdout
        except FileNotFoundError:
            hardware['nvidia_smi']='No instalado; GPU AMD integrada, memoria dedicada declarada 512 MiB.'
        (OPS/'hardware.txt').write_text(json.dumps(hardware,indent=2),encoding='utf-8'); state='terminado'
    finally:
        notice('hardware',state,'data/analysis/task07_chain/hardware.txt; sin VRAM >=12 GiB confirmada.')
    installed=[]
    for model,gb in MODELS:
        state='omitido'; start=time.monotonic()
        try:
            if model in ('gemma3:12b','phi4:14b') and config['vram_gib']<12: continue
            if '/' in model: continue
            if shutil.disk_usage(config['model_dir']).free-gb*10**9 < 15*10**9: continue
            with (OPS/f'pull_{tag(model)}.log').open('w',encoding='utf-8') as out:
                rc=subprocess.run(['ollama','pull',model],stdout=out,stderr=subprocess.STDOUT).returncode
            state='terminado' if rc==0 else 'fallido'
            if rc==0: installed.append(model)
        except Exception as exc:
            state='fallido'
        finally:
            notice('pull '+model,state,f'{round(time.monotonic()-start,2)} s; umbral 15 GB libres aplicado.')
    listing=subprocess.run(['ollama','list'],capture_output=True,text=True)
    (OPS/'ollama_list.txt').write_text(listing.stdout,encoding='utf-8')
    # Do not compete with any remaining task-06 inference.
    subprocess.run(['powershell.exe','-NoProfile','-Command',"$p=Get-Process -Id 1696 -ErrorAction SilentlyContinue; if($p){$p | Wait-Process}"],capture_output=True)
    scores=[]
    for model in installed[:3]:
        output=SMOKE/f'eval_juez_{tag(model)}_T1.jsonl'
        evaluate('judge_'+tag(model),SMOKE/'gen_qwen.jsonl',output,'ollama:'+model,6)
        score=calibrate(model,output)
        if score: scores.append(score)
    for model in ['qwen2.5:7b',*installed]:
        generated=SMOKE/f'gen_{tag(model)}.jsonl'
        if model=='qwen2.5:7b' and not generated.exists():
            with generated.open('w',encoding='utf-8') as stream:
                for existing in ('gen_qwen.jsonl','gen_qwen_T2T3.jsonl'):
                    for line in (SMOKE/existing).read_text(encoding='utf-8').splitlines():
                        if line.strip():
                            row=json.loads(line)
                            if row.get('doc_type')=='T1' or row.get('strategy')=='zero':
                                stream.write(line+'\n')
        generation('ollama:'+model,config['contrast'],generated,'generate_'+tag(model))
        evaluate('auto_'+tag(model),generated,SMOKE/f'eval_auto_{tag(model)}.jsonl')
    # Gemini runs concurrently; wait only before cross-evaluating its output.
    pidfile=OPS/'gemini.pid'
    if pidfile.exists():
        pid=int(pidfile.read_text(encoding='utf-8-sig').strip())
        subprocess.run(['powershell.exe','-NoProfile','-Command',f'$p=Get-Process -Id {pid} -ErrorAction SilentlyContinue; if($p){{$p | Wait-Process}}'],capture_output=True)
    sys.path.insert(0,str(ROOT/'generacion/scripts'))
    from evaluate_documents import family
    for model in ['qwen2.5:7b',*installed,'gemini25flash']:
        source=SMOKE/f'gen_{tag(model)}.jsonl'
        if not source.exists(): continue
        spec='gemini:gemini-2.5-flash' if model=='gemini25flash' else 'ollama:'+model
        eligible=[s for s in scores if family('ollama:'+s[2])!=family(spec)]
        if not eligible:
            notice('cruzado '+model,'omitido','Sin juez calibrado completo de otra familia.')
            continue
        best=max(eligible)[2]
        evaluate('cross_'+tag(model),source,SMOKE/f'eval_cross_{tag(best)}_{tag(model)}.jsonl','ollama:'+best)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--mode',choices=['probe','local','gemini'],required=True)
    a=ap.parse_args(); OPS.mkdir(parents=True,exist_ok=True)
    if a.mode=='probe': probe(); return
    start=time.monotonic(); state='fallido'
    try:
        config=json.loads((OPS/'config.json').read_text(encoding='utf-8'))
        (gemini if a.mode=='gemini' else local)(config); state='terminado'
    except Exception as exc:
        notice(a.mode,'fallido',f'Error de cadena: {type(exc).__name__}; consultar logs locales.')
    finally:
        notice(a.mode+' cadena',state,f'Finalizada en {round(time.monotonic()-start,2)} s. Revisar avisos por paso y data/analysis/task07_chain/.')
        (OPS/f'{a.mode}.done').write_text(stamp(),encoding='utf-8')


if __name__=='__main__': main()
