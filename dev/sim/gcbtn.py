# 12/7（ios-kobo#68）：台えらびの ランキング・実績の ボタンと レビューの お願いを ためす
#  ボタン：APP_GAMECENTER===true の ときだけ・あとから 'app-gamecenter' でも 出る・台えらびの タブだけ・押すと APP_RANKING／APP_ACHIEVEMENTS
#  6つの 大きさで 見出し・ボタン・コインが 重ならない・はみ出さない（コインが 大きい 数でも）
#  レビュー：2台目より あとの クリアの 画面で 1.8秒 たってから APP_REVIEW を 1回（1台目の クリアでは 呼ばない）
# 使い方: python3 mk.py && python3 gcbtn.py [game.html] [撮る フォルダ]
import asyncio, os, sys
from playwright.async_api import async_playwright
HERE=os.path.dirname(os.path.abspath(__file__))
URL='file://'+os.path.abspath(sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'game.html'))
OUT=sys.argv[2] if len(sys.argv)>2 else None
SIZES=[(375,667),(393,852),(430,932),(768,1024),(820,1180),(1032,1376)]
INIT="""window.APP_LANGS=['ja'];window.APP_PLATFORM='ios';window.APP_ZOOM=1;window.APP_HAPTIC=()=>{};
window.__calls=[];window.APP_ACHIEVE=()=>{};window.APP_SCORE=()=>{};window.APP_RANKING=()=>__calls.push('rank');window.APP_ACHIEVEMENTS=()=>__calls.push('ach');window.APP_REVIEW=()=>__calls.push('review');
Object.defineProperty(navigator,'webdriver',{get:()=>false});"""
MEASURE="""()=>{const r=e=>e&&!e.hidden&&e.offsetParent!==null?e.getBoundingClientRect():null;
 const a=[r(document.querySelector('.sign b')),r(document.getElementById('gcBtns')),r(document.getElementById('wallet'))].filter(Boolean);
 let over=0,out=0;for(let i=0;i<a.length;i++){const x=a[i];if(x.left<-0.5||x.right>innerWidth+0.5||x.top<-0.5)out++;for(let j=i+1;j<a.length;j++){const y=a[j];if(x.left<y.right-0.5&&y.left<x.right-0.5&&x.top<y.bottom-0.5&&y.top<x.bottom-0.5)over++}}
 const sb=document.querySelector('.sign b');const cut=sb&&sb.scrollWidth>sb.clientWidth+1?1:0;
 return {n:a.length,over,out,cut,sw:document.documentElement.scrollWidth>innerWidth+1?1:0}}"""
async def main():
    bad=[]
    def ok(c,m):
        print(('OK  ' if c else 'NG  ')+m,flush=True)
        if not c: bad.append(m)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
        for w,h in SIZES:
            ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,has_touch=True)
            await ctx.add_init_script(INIT)
            pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.goto(URL); await pg.wait_for_timeout(1200)
            await pg.click('#startBtn'); await pg.wait_for_timeout(1500)
            await pg.evaluate("()=>{const T=window.__T;T.G.balls=99999999;T.showTab('board')}"); await pg.wait_for_timeout(600)
            has=await pg.evaluate("()=>!!document.getElementById('gcBtns')")
            m0=await pg.evaluate(MEASURE)
            if OUT: await pg.screenshot(path=os.path.join(OUT,f'{w}-off.png'))
            await pg.evaluate("()=>{window.APP_GAMECENTER=true;window.dispatchEvent(new Event('app-gamecenter'))}"); await pg.wait_for_timeout(400)
            m1=await pg.evaluate(MEASURE)
            if OUT: await pg.screenshot(path=os.path.join(OUT,f'{w}-on.png'))
            if has:
                vis=await pg.evaluate("()=>!document.getElementById('gcBtns').hidden")
                ok(m0['n']==2 and vis and m1['n']==3,f'{w}x{h}：ログイン前は 出ない・app-gamecenter の あとに 出る')
                ok(m1['over']==0 and m1['out']==0 and m1['cut']==0 and m1['sw']==0,f'{w}x{h}：重なり・はみ出し・字の 切れ なし {m1}')
                await pg.click('#gcRank'); await pg.click('#gcAchBtn')
                c=await pg.evaluate("()=>__calls.slice()")
                ok(c==['rank','ach'],f'{w}x{h}：押すと APP_RANKING・APP_ACHIEVEMENTS {c}')
                await pg.evaluate("()=>window.__T.showTab('ball')"); await pg.wait_for_timeout(300)
                ok(await pg.evaluate("()=>document.getElementById('gcBtns').hidden"),f'{w}x{h}：ほかの タブでは 出ない')
            else:
                print(f'old {w}x{h} {m0}')
            ok(not errs,f'{w}x{h}：エラー なし {errs[:1]}')
            await ctx.close()
        # レビュー
        for cleared,stage,want in (([0],1,1),([],0,0)):
            ctx=await b.new_context(viewport={'width':393,'height':852},device_scale_factor=1,has_touch=True)
            await ctx.add_init_script(INIT)
            pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.goto(URL); await pg.wait_for_timeout(1200)
            await pg.click('#startBtn'); await pg.wait_for_timeout(900)
            await pg.click('.slot.cur .cab'); await pg.wait_for_timeout(2500)
            await pg.evaluate(f"()=>{{const G=window.__T.G;G.cleared={cleared};G.stage={stage};window.__T.stageClear()}}")
            await pg.wait_for_timeout(900); early=await pg.evaluate("()=>__calls.filter(x=>x==='review').length")
            await pg.wait_for_timeout(1600); n=await pg.evaluate("()=>__calls.filter(x=>x==='review').length")
            res=await pg.evaluate("()=>!document.getElementById('result').hidden")
            ok(res and early==0 and n==want,f'クリア済み {len(cleared)+1}台：レビューは {want}回（0.9秒 {early}・2.5秒 {n}）')
            ok(not errs,'エラー なし '+str(errs[:1]))
            await ctx.close()
        await b.close()
    sys.exit(1 if bad else 0)
asyncio.run(main())
