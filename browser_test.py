"""Executable Chromium smoke/regression suite using an isolated preview workspace."""
import os,sys,tempfile,subprocess,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
    env=dict(os.environ);env.update(OPENAI_API_KEY='',GEMINI_API_KEY='',AI_PROVIDER='gemini')
    proc=subprocess.Popen([sys.executable,'-c',f'import uvicorn;from app import create_app;uvicorn.run(create_app(True,{d!r}),host="127.0.0.1",port=8765)'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for i in range(100):
            try:urllib.request.urlopen('http://127.0.0.1:8765/api/health',timeout=.3);break
            except Exception:time.sleep(.15)
        else:raise RuntimeError('Server failed to start')
        with sync_playwright() as p:
            opts={'headless':True};
            if os.getenv('CHROMIUM_PATH'):opts['executable_path']=os.getenv('CHROMIUM_PATH')
            b=p.chromium.launch(**opts);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];dialogs=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:(dialogs.append(d.message),d.dismiss()))
            page.goto('http://127.0.0.1:8765');page.locator('[data-view=overview]').wait_for()
            for view in ['overview','contracts','graph','scenario','risks','investigator','evaluation','developer']:
                page.locator(f'[data-view={view}]').click();assert page.locator('h1').count()==1
            page.locator('[data-view=investigator]').click();page.locator('#search').click();assert page.locator('#query-error').is_visible();assert 'string_too_short' not in page.locator('body').inner_text();page.locator('#query').fill('production delivery');page.locator('#search').click();page.get_by_text('Investigation summary').wait_for();assert page.get_by_text('Source evidence',exact=True).is_visible()
            page.locator('[data-view=scenario]').click();page.locator('#delay').fill('15');page.locator('#run').click();page.get_by_text('Simulation completed. Impact report updated.').wait_for();assert '$5,000' in page.locator('body').inner_text();page.locator('#compare').click();page.locator('#comparison table').wait_for()
            page.locator('#delay').fill('20');page.locator('#run').click();page.get_by_text('Simulation completed. Impact report updated.').last.wait_for();page.wait_for_function("document.querySelector('#delay').value === '20' && document.body.innerText.includes('$7,500')");before=page.request.get('http://127.0.0.1:8765/api/history').json();page.reload();page.locator('[data-view=scenario]').click();assert page.locator('#delay').input_value()=='20';assert '$7,500' in page.locator('body').inner_text();assert page.request.get('http://127.0.0.1:8765/api/history').json()==before
            page.locator('[data-view=contracts]').click();assert page.locator('#import-panel').count()==1;assert page.locator('#draft-review').count()==1
            page.locator('#enterprise').click();page.locator('#confirm-dialog').wait_for();page.locator('#confirm-submit').click();page.get_by_text('Enterprise portfolio loaded.').wait_for();page.locator('[data-view=evaluation]').click();page.locator('#recorded').click();page.locator('#recorded-results details').first.wait_for();assert '100.00% retrieval recall' in page.locator('#recorded-results').inner_text();page.locator('#eval').click();page.locator('#evalout details').first.wait_for();assert '9 matching fixture cases' in page.locator('#evalout').inner_text()
            page.locator('[data-view=graph]').click();page.locator('#graphfilter').fill('security');page.locator('[data-find]').first.click();page.locator('[data-view=contracts]').click();page.locator('#extract').click();page.get_by_text('Choose at least one PDF or TXT document.').wait_for();page.locator('#reset').click();page.locator('#confirm-dialog').wait_for();page.get_by_role('button',name='Cancel',exact=True).click();assert not dialogs,dialogs;assert not errors,errors
            page.locator('[data-view=overview]').click();page.screenshot(path=str(ROOT/'preview-desktop.png'),full_page=False);page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(ROOT/'preview-mobile.png'),full_page=False);b.close();print('PASS: scenario restoration and unchanged history; all 8 views, empty search, evidence, simulation, comparison, enterprise load, evaluation, graph search, upload validation, custom dialog, no page errors; desktop/mobile screenshots.')
    finally:proc.terminate();proc.wait(timeout=10)
