"""Run against an already running application. No API calls that mutate portfolio."""
import os
from playwright.sync_api import sync_playwright
URL=os.getenv('CLAUSECASCADE_URL','http://127.0.0.1:8000')
VIEWS=['overview','contracts','graph','scenario','risks','investigator','evaluation','developer']
with sync_playwright() as p:
    opts={'headless':True}
    if os.getenv('CHROMIUM_PATH'):opts['executable_path']=os.environ['CHROMIUM_PATH']
    browser=p.chromium.launch(**opts)
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(URL);page.locator('#nav button').first.wait_for(state='attached')
    for width in [360,390,768,1024,1440]:
        page.set_viewport_size({'width':width,'height':900})
        for view in VIEWS:
            if width<=800:page.locator('#nav-toggle').click()
            page.locator(f'[data-view={view}]').click()
            assert page.locator('h1').count()==1,(width,view)
            overflow=page.evaluate('document.documentElement.scrollWidth - innerWidth')
            assert overflow<=1,(width,view,overflow)
            if width<=800:assert not page.locator('#sidebar').is_visible()
        if width<=800:
            page.locator('#actions-toggle').click();assert page.locator('#enterprise').is_visible();page.keyboard.press('Escape');assert not page.locator('#enterprise').is_visible()
            page.locator('#nav-toggle').click();page.keyboard.press('Escape');assert not page.locator('#sidebar').is_visible()
        print(f'PASS: {width}px, all eight views; no page overflow')
    page.locator('[data-view=graph]').click();page.locator('#fit-graph').click();assert page.locator('#canvas').evaluate("el=>el.classList.contains('is-fit')")
    assert not errors,errors
    browser.close()
