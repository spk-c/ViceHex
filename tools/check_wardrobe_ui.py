"""Headless browser test for local wardrobe preview, export and invalidation."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading

ROOT=Path(__file__).resolve().parents[1]
MOCK=r"""<script>
let requests=[], downloaded='';
const originalFetch=window.fetch;
window.fetch=async (url, opts)=>{
 const path=String(url);
 if(path==='/api/offline/status')return new Response(JSON.stringify({offlineOnly:true}));
 if(path.startsWith('/api/offline/presets/')){
   requests.push({path,headers:opts.headers,body:opts.body});
   const report={character:'lucia',format:'JSAV',targetSha256:'a'.repeat(64),donorSha256:'b'.repeat(64),options:[{id:'max',name:'Max supported values',edits:[{label:'Health',from:100,to:250}],skipped:[]}]};
   return new Response(JSON.stringify(path.endsWith('/import')?{report:{...report,verified:true},output:'SlNBVg=='}:{report}));
 }
 if(path.startsWith('/api/offline/wardrobe/')){
   requests.push({path,headers:opts.headers,body:opts.body});
   const report={character:'lucia',format:'JSAV',targetSha256:'a'.repeat(64),donorSha256:'b'.repeat(64),options:[{id:'12345678',name:'Demo shirt'}]};
   return new Response(JSON.stringify(path.endsWith('/import')?{report:{...report,verified:true},output:'SlNBVg=='}:{report}));
 }
 return originalFetch(url,opts);
};
HTMLAnchorElement.prototype.click=function(){downloaded=this.download;};
window.addEventListener('DOMContentLoaded',()=>{
 const $=id=>document.getElementById(id);
 const failures=[];
 const check=(v,m)=>{if(!v)failures.push(m);};
 function file(id,name){
   const dt=new DataTransfer();dt.items.add(new File(['JSAV demo'],name));
   $(id).files=dt.files;$(id).dispatchEvent(new Event('change',{bubbles:true}));
 }
 setTimeout(()=>{
   check(!$('wardrobe-import').hidden,'offline import visible');
   check($('wardrobe-list').disabled,'no source disabled');
   file('file','target.jsav');file('wardrobe-donor','donor.jsav');
   check(!$('wardrobe-list').disabled,'list enabled');
   $('wardrobe-list').click();
 },150);
 setTimeout(()=>{
   check($('wardrobe-item').options.length===2,'garment preview');
   $('wardrobe-item').value='12345678';$('wardrobe-item').dispatchEvent(new Event('change'));
   check(!$('wardrobe-export').disabled,'export enabled');
   $('wardrobe-export').click();
 },500);
 setTimeout(()=>{
   check(downloaded==='ViceHex-wardrobe.jsav','new output downloaded');
   check(requests.length===2,'two requests');
   check(requests[1]?.headers['X-ViceHex-Target-Sha']==='a'.repeat(64),'target preview bound');
   check(requests[1]?.headers['X-ViceHex-Donor-Sha']==='b'.repeat(64),'donor preview bound');
   $('wardrobe-character').value='jason';$('wardrobe-character').dispatchEvent(new Event('change'));
   check($('wardrobe-export').disabled,'character invalidates preview');
   check($('wardrobe-item').options.length===1,'old selection cleared');
   check(document.documentElement.scrollWidth<=document.documentElement.clientWidth+1,'no page overflow');
   check(!$('save-presets').hidden,'presets visible');
   $('preset-mode').value='max';$('preset-mode').dispatchEvent(new Event('change'));
   check(!$('preset-preview').disabled,'max preview enabled');
   $('preset-preview').click();
 },1100);
 setTimeout(()=>{
   check($('preset-selection').value==='max','preset selected');
   check($('preset-details').textContent.includes('Health'),'preview rendered');
   check(!$('preset-export').disabled,'preset export enabled');
   $('preset-export').click();
 },1450);
 setTimeout(()=>{
   check(downloaded==='ViceHex-max-preset.jsav','max output downloaded');
   check(requests[3]?.headers['X-ViceHex-Mode']==='max','mode submitted');
   $('preset-save').click();
   check(downloaded==='ViceHex-profile.json','profile downloaded');
   const checkbox=document.querySelector('[data-max-key="health"]');checkbox.checked=false;checkbox.dispatchEvent(new Event('change'));
   check($('preset-export').disabled,'policy invalidates preview');
   check(document.documentElement.scrollWidth<=document.documentElement.clientWidth+1,'preset no overflow');
   document.documentElement.dataset.wardrobeResult=failures.length?'FAIL: '+failures.join('; '):'PASS';
 },1850);
});
</script>"""

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    if len(sys.argv)!=2:raise SystemExit(__doc__)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'ui'
        shutil.copytree(ROOT/'ui',path,ignore=shutil.ignore_patterns('*.bak.*'))
        page=path/'offline.html'
        page.write_text(page.read_text(encoding='utf-8').replace('</head>',MOCK+'</head>'),encoding='utf-8')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(path)))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for width,height in ((1440,1000),(1024,768),(390,844),(360,800)):
                r=subprocess.run([sys.argv[1],'--headless=new','--no-sandbox','--disable-gpu',
                     f'--window-size={width},{height}','--virtual-time-budget=3000','--dump-dom',
                     f'http://127.0.0.1:{server.server_port}/offline.html'],capture_output=True,check=True,timeout=30)
                found=re.search(r'data-wardrobe-result="([^"]+)"',r.stdout.decode('utf-8',errors='replace'))
                result=found.group(1) if found else 'No result'
                print(f'{width}x{height}: {result}',flush=True)
                if result!='PASS':raise SystemExit(1)
        finally:
            server.shutdown();server.server_close();thread.join(3)

if __name__=='__main__':main()
