"""Render a safe demo of the real ViceHex UI with synthetic API responses.

Requires Pillow and a Chromium headless shell. No real PS5 or saves are accessed.
Usage: python tools/make_demo.py PATH_TO_CHROMIUM
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
MOCK = r"""<script>
const phase = Number(new URL(location.href).searchParams.get('phase') || 0);
const profile = new URL(location.href).searchParams.get('profile') || 'normal';
const file = 'sdimg_sce_sdmemory';
const state = {version:'__VICEHEX_VERSION__',console:{name:'Demo PS5',host:'192.0.2.10'},network:{ok:true},garlic:{signedIn:true,username:'Demo'},paired:true,hasSession:true,entryId:'demo',user:{name:'Demo player'},slots:[{file,revision:1,subtitle:'(Autosave) Vice City - demo',items:[{kind:'bank',inv:0,idx:1,value:12500,max:85000,maxStacks:85000},{kind:'cash',inv:0,idx:2,value:750,max:5000},{kind:'cash',inv:1,idx:3,value:1200,max:5000}]}],job:{status:'idle'},readyToUpload:false};
if(profile==='stash') {state.slots[0].items.forEach(x=>x.readOnly=true);state.slots[0].items.push({kind:'stash',inv:0,idx:4,value:1000,max:20000,experimental:true,readOnly:false});}
if(profile==='empty-bank') Object.assign(state.slots[0].items[0],{value:0,max:15000,maxStacks:15000,emptyAccount:true,experimental:true});
const demoValue=profile==='stash'?'2000':profile==='empty-bank'?'12000':'50000';
const ammoDetail={file,featured:[],weapons:[],ammo:[
 {inv:1,idx:1,type:'pistol',label:'Pistol ammo',value:10,full:100,max:100},
 {inv:0,idx:-194, type:'pistol',label:'Pistol ammo',value:0,full:100,max:100,missing:true}
],vehicles:{records:[{row:0,id:'12345678',crc:'abcdef12',crcValid:true,model:'ganado',modelHash:'cb84df29',bytes:610,plate:'DEMO 123',editable:true,layout:'extended',partCount:10,blocks:[{tag:1,bytes:44},{tag:8,bytes:28}],states:[{hash:'8f403980',name:'headlight_l',value:2.7489},{hash:'e7acea50',name:'headlight_r',value:4}],repairable:true,lightCandidates:1,conditionResettable:true,normalizedResettable:true,normalizedState:0.51,appearanceEditable:true,appearanceCandidate:'1f1e1d',appearancePresets:['1f1e1d','0d0c0a','100c08'],componentHashes:['9620fe54','93184c07'],costResettable:true,inventoryLinks:[{character:'Lucia',itemHash:'3a96d083',repairCost:610,presetHash:'9cf6ca14',slotHash:'1142580e'}]},{row:1,id:'23456789',crc:'abcdef34',crcValid:true,model:'comet7',modelHash:'440851d8',bytes:878,plate:'DEMO 456',editable:false}]},inventory:{readOnly:true,characters:[{key:'lucia',name:'Lucia',itemsFree:1200,problem:null,categories:{consumables:[{id:'69bc5388',slot:'12345678',quantity:2,label:'Demo water',name:'consumable_drink_water_bottle_001'}],tools:[],wardrobe:[],vehicles:[]}}]}};
ammoDetail.inventory.editOptions=[{inv:0,idx:8,id:'12345678',slot:'dfb35a06',guid:'101',value:2,max:4,missing:false,label:'Demo pills',category:'pocket'},{inv:1,idx:-123,id:'0000007b',slot:'c4de1c03',guid:null,value:0,max:1,missing:true,label:'Demo parachute',category:'tool'}];
ammoDetail.appearance={characters:[{key:'lucia',name:'Lucia',values:{DirtinessSkin:251,Dirtiness:769,SweatScale:0.75,WetnessWhole:0,WetnessRain:0,WetnessHair:0},cleanable:true,outfits:[{id:'0x1116fccb',active:true,preferred:true,kits:[{kit:'0x0ef64932',state:'0x44e21c90'}]}],cachedKits:[{kit:'0x12345678',category:'0x00000000',preset:'0x00000000'}],makeup:{kit:'0x00000000',state:'0x00000000'}}]};
ammoDetail.inventory.weaponCustom={weapons:[{character:'lucia',name:'Lucia',weapon:'Demo pistol',weaponHash:'12345678',guid:'13',kit:'Demo kit',parts:[{id:'12345678',name:'Demo magazine',slot:'abcdef12',equipped:true,edit:{inv:0,weaponGuid:'13',kitGuid:'30',guid:'31',slot:'abcdef12',value:'12345678',choices:[{id:'87654321',label:'Demo extended magazine',mode:'replace'}]}}]}]};
ammoDetail.appearance.wardrobeOptions=[{character:'lucia',outfit:'0x12345678',kitIndex:0,kit:'0x11111111',state:'0x44e21c90',label:'Demo tank top',choices:[{id:'0x22222222',label:'Demo tank top variant'}]}];
const levels = {characters:['lucia','jason'].map(key=>({key,levels:{muscle:{value:2,max:4},cardio:{value:1,max:3},focus:{value:2,max:3}}}))};
const realFetch=window.fetch;
window.fetch=async (url,opts)=>{
 const path=String(url);
 if(path.startsWith('/api/')) return new Response(JSON.stringify(path.startsWith('/api/state')?state:path.startsWith('/api/world')?{levels,clock:{hour:12,minute:0,day:1,month:1,year:1970},health:100,healthMax:250,armour:0,armourMax:0,advanced:{position:{character:'lucia',ped:[100,200,5],spawn:[101,200,5],editable:true},heat:{factionEntries:0,lawRequests:1,lawNonzero:0}}}:path.startsWith('/api/slot')?ammoDetail:{}),{headers:{'Content-Type':'application/json'}});
 return realFetch(url,opts);
};
window.addEventListener('DOMContentLoaded',()=>{
 const badge=document.createElement('div');badge.textContent='DEMO - SYNTHETIC DATA - NO CONSOLE CONNECTED';
 badge.style='background:#253832;color:#b8e4d7;border-bottom:1px solid #49635b;text-align:center;padding:6px 12px;font:600 11px/1.3 Arial';document.body.prepend(badge);
 if(phase>0)setTimeout(()=>document.querySelector(profile==='world-position'?'[data-tab="world"]':(profile==='appearance'||profile==='wardrobe')?'[data-tab="appearance"]':profile.startsWith('vehicle')?'[data-tab="vehicles"]':(profile==='missing-ammo'||profile==='consumables'||profile==='weapon-custom')?'[data-tab="ammo"]':'[data-tab="money"]')?.click(),500);
 if(phase>1)setTimeout(()=>{
   if(profile==='weapon-custom'){
     const input=document.querySelector('[data-weapon-custom="0:13:abcdef12"]');
     if(input){input.value='87654321';input.dispatchEvent(new Event('change',{bubbles:true}));}
     document.querySelector('[data-act="review"]')?.click();
   }else if(profile==='wardrobe'){
     const input=document.querySelector('[data-wardrobe-character="lucia"]');
     if(input){input.value='0x22222222';input.dispatchEvent(new Event('change',{bubbles:true}));}
     document.querySelector('[data-act="review"]')?.click();
   }else if(profile==='consumables'){
     for(const [key,value] of [['0:8','4'],['1:-123','1']]){
       const input=document.querySelector('[data-inventory-edit="'+key+'"]');
       if(input){input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}));}
     }
     document.querySelector('[data-act="review"]')?.click();
   }else if(profile==='world-position'){
     const input=document.querySelector('[data-position-axis="0"]');
     if(input){input.value='500';input.dispatchEvent(new Event('input',{bubbles:true}));}
     document.querySelector('[data-act="review"]')?.click();
   }else if(profile==='appearance'){
     document.querySelector('[data-clean-character="lucia"]')?.click();
     document.querySelector('[data-act="review"]')?.click();
   }else if(profile.startsWith('vehicle')){
     const input=document.querySelector('[data-plate="0"]');
     if(input){input.value='VICEHEX';input.dispatchEvent(new Event('input',{bubbles:true}));}
     document.querySelector('[data-repair-lights="0"]')?.click();
     if(profile==='vehicle-condition') document.querySelector('[data-vehicle-reset="resetCondition"]')?.click();
     if(profile==='vehicle-fuel') document.querySelector('[data-vehicle-reset="resetNormalized"]')?.click();
     if(profile==='vehicle-cost') document.querySelector('[data-vehicle-reset="resetRepairCost"]')?.click();
     if(profile==='vehicle-appearance'){
       const field=document.querySelector('[data-vehicle-appearance="0"]');
       if(field){field.value='100c08';field.dispatchEvent(new Event('change',{bubbles:true}));}
     }
     document.querySelector('[data-act="review"]')?.click();
   }else if(profile==='missing-ammo'){
     document.querySelector('[data-act="fillall"][data-scope="ammo-1"]')?.click();
     const input=document.querySelector('input[data-edit="ammo"][data-idx="-194"]');
     document.documentElement.dataset.refillIsolated=String(input?.value==='0');
     if(input){input.value='40';input.dispatchEvent(new Event('input',{bubbles:true}));}
   }else{let field=document.querySelector('input[data-edit="money"]');if(field){field.value=demoValue;field.dispatchEvent(new Event('input',{bubbles:true}));field.dispatchEvent(new Event('change',{bubbles:true}));}}
 },1050);
});
</script>"""
MOCK = MOCK.replace('__VICEHEX_VERSION__', re.search(r"VERSION = '([0-9.]+)'",
    (ROOT / 'engine/app.py').read_text(encoding='utf-8'))[1])


def main():
    from PIL import Image, ImageChops
    if len(sys.argv)!=2: raise SystemExit(__doc__)
    chrome=sys.argv[1]
    with tempfile.TemporaryDirectory() as td:
        tmp=pathlib.Path(td)
        shutil.copytree(ROOT/'ui',tmp/'ui',ignore=shutil.ignore_patterns('*.bak.*'))
        page=tmp/'ui'/'index.html'
        page.write_text(page.read_text(encoding='utf-8').replace('</head>',MOCK+'</head>'),encoding='utf-8')
        frames=[]
        for phase in range(3):
            shot=tmp/f'frame-{phase}.png'
            url=page.as_uri()+f'?phase={phase}'
            args=[chrome,'--no-sandbox','--disable-gpu','--allow-file-access-from-files','--hide-scrollbars','--window-size=1440,1000','--virtual-time-budget=2600',f'--screenshot={shot}',url]
            subprocess.run(args,check=True,capture_output=True,timeout=30)
            frames.append(Image.open(shot).convert('RGB').resize((960,667),Image.Resampling.LANCZOS))
        if any(ImageChops.difference(a,b).getbbox() is None for a,b in zip(frames,frames[1:])):
            raise RuntimeError('Demo frames did not change')
        frames[0].save(ROOT/'assets'/'demo.gif',save_all=True,append_images=frames[1:],duration=[2200,2200,3000],loop=0,optimize=True)
        frames[0].save(ROOT/'assets'/'demo-overview.png',optimize=True)
        print('Rendered 3 UI frames; synthetic data only.')
if __name__=='__main__':main()
