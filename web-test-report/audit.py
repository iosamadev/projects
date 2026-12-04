import asyncio,json,os,sys
from playwright.async_api import async_playwright
R=sys.argv[1] if len(sys.argv)>1 else 'repos'
async def run():
  out={}
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--allow-file-access-from-files'])
    for r in sorted(os.listdir(R)):
      f=f'{R}/{r}/index.html'
      if not os.path.exists(f): continue
      res={'console':[],'missing':[]}
      for w,h,tag in [(1440,900,'d'),(390,844,'m')]:
        pg=await b.new_page(viewport={'width':w,'height':h})
        if tag=='d':
          pg.on('console',lambda m:res['console'].append(m.text[:120]) if m.type=='error' else None)
          pg.on('pageerror',lambda e:res['console'].append('JS: '+str(e)[:120]))
          pg.on('requestfailed',lambda q:res['missing'].append(q.url.replace('file://'+R+'/'+r+'/','')[:90]) if q.url.startswith('file:') else None)
        await pg.goto('file://'+f,wait_until='load'); await pg.wait_for_timeout(500)
        if tag=='m':
          res['overflow390']=await pg.evaluate("document.documentElement.scrollWidth-innerWidth")
          await pg.screenshot(path=f'./a-{r}-m.png')
        else:
          res.update(await pg.evaluate("""()=>({lang:document.documentElement.lang,title:document.title,desc:!!document.querySelector('meta[name=description]'),viewport:!!document.querySelector('meta[name=viewport]'),
           imgs:document.images.length,noAlt:[...document.images].filter(i=>!i.hasAttribute('alt')||!i.alt.trim()).length,
           deadLinks:[...document.links].filter(a=>{const h=a.getAttribute('href');return !h||h==='#'}).length,links:document.links.length,
           h1:document.querySelectorAll('h1').length,lazy:[...document.images].filter(i=>i.loading==='lazy').length})"""))
          await pg.screenshot(path=f'./a-{r}-d.png')
        await pg.close()
      big=[];tot=0
      for dp,_,fs in os.walk(f'{R}/{r}'):
        if '.git' in dp: continue
        for x in fs:
          s=os.path.getsize(os.path.join(dp,x));tot+=s
          if s>300_000 and x.lower().endswith(('.png','.jpg','.jpeg','.gif','.webp','.mp4')): big.append(f'{x} {s//1024}KB')
      res['totalKB']=tot//1024;res['bigFiles']=big;res['missing']=sorted(set(res['missing']))
      out[r]=res
    await b.close()
  json.dump(out,open('audit.json','w'),ensure_ascii=False,indent=1);print(json.dumps(out,ensure_ascii=False))
asyncio.run(run())
