"""Local MT models from mt_bench2 (Paper 2) on the 280 Paper 3 items, through the same companion server + llama-server (Vulkan GPU)
that mt_bench2 uses, so prompts and settings match its leaderboard. Logs go to idioms_mt/private/local_run, not to mt_bench2.
Line only, no context (the companion's translate_text has none). One GPU job at a time; ports 8811/8812 must be free.
Run: python -I -X utf8 translate_local.py hy-mt2-7b plamo-8b plamo-2b-b12987
"""
import importlib.util, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import psutil

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rg', 'inputs/run_gen.py')
rg = importlib.util.module_from_spec(spec); spec.loader.exec_module(rg)
rg.RUN = HERE / 'private' / 'local_run'; rg.RUN.mkdir(parents=True, exist_ok=True)
OUTF = HERE / 'private' / 'outputs_local.jsonl'
TGT = {'en': 'en', 'zh': 'zh-hans'}
items = [json.loads(l) for l in open(HERE / 'private' / 'items_full.jsonl', encoding='utf-8')]
done = set()
if OUTF.exists():
    done = {(r['item_id'], r['system']) for r in map(json.loads, open(OUTF, encoding='utf-8')) if r.get('ok')}


def main(models):
    env = rg.env_for_run()
    env['YT_STUDY_LLAMA'] = 'inputs/llama/llama-server.exe'
    if any(rg.used(p) for p in (rg.PORT, rg.LLAMA_PORT)):
        raise SystemExit('ports 8811/8812 busy: another GPU job is running')
    code = "import sys,runpy; from pathlib import Path; p=Path(sys.argv[1]); sys.path.insert(0,str(p.parent)); runpy.run_path(str(p),run_name='__main__')"
    log = open(rg.RUN / 'companion.log', 'ab')
    srv = subprocess.Popen([sys.executable, '-I', '-B', '-X', 'utf8', '-c', code, str(rg.SERVER)], cwd=str(rg.SERVER.parent), env=env,
                           stdout=log, stderr=log, creationflags=subprocess.CREATE_NO_WINDOW | 0x00004000)   # BELOW_NORMAL
    parent = psutil.Process(srv.pid)
    try:
        for _ in range(120):
            if srv.poll() is not None:
                raise SystemExit('companion exited; see private/local_run/companion.log')
            if rg.used(rg.PORT):
                break
            time.sleep(0.5)
        out = open(OUTF, 'a', encoding='utf-8')
        for m in models:
            todo = [it for it in items if (it['item_id'], m) not in done]
            if not todo:
                continue
            rg.translate(m, {'source': 'Please wait by the entrance after the doors open.', 'target_lang': 'en'})   # load + warm
            t0 = time.time()

            def one(it):
                try:
                    rep, s = rg.translate(m, {'source': it['target'], 'target_lang': TGT[it['tgt_lang']]})
                    return {'item_id': it['item_id'], 'system': m, 'ok': True, 'text': rep['translation'], 'wall_s': round(s, 2)}
                except Exception as e:
                    return {'item_id': it['item_id'], 'system': m, 'ok': False, 'err': repr(e)[:200]}
            with ThreadPoolExecutor(rg.MODEL_CONC.get(m, 4)) as ex:
                for r in ex.map(one, todo):
                    out.write(json.dumps(r, ensure_ascii=False) + '\n'); out.flush()
            print(m, len(todo), 'items', round(time.time() - t0, 1), 's', flush=True)
        out.close()
    finally:
        owned = parent.children(recursive=True) if parent.is_running() else []
        for c in reversed(owned):
            try:
                c.terminate()
            except psutil.NoSuchProcess:
                pass
        srv.terminate(); srv.wait(timeout=15)
        _, live = psutil.wait_procs(owned, timeout=10)
        for c in live:
            c.kill()
        print('ports free:', not any(rg.used(p) for p in (rg.PORT, rg.LLAMA_PORT)))


if __name__ == '__main__':
    main(sys.argv[1:])
