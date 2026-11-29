"""Browser smoke test for the UI workspace using the same synthetic demo API.

Usage: python tools/check_ui.py PATH_TO_CHROMIUM
No actual PS5, save data or service credentials are accessed.
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from make_demo import MOCK, ROOT

CHECK = r"""<script>
window.addEventListener('DOMContentLoaded',()=>{
  setTimeout(()=>{
    const failures=[];
    const assert=(cond,message)=>{if(!cond)failures.push(message);};
    const query=(s)=>document.querySelector(s);
    const tabs=[...document.querySelectorAll('.editor-sidebar [role=tab]')];
    assert(tabs.length===11,'all editor tabs present');
    assert(tabs.filter(t=>t.getAttribute('aria-selected')==='true').length===1,'one selected tab');
    assert(!!query('.editor-sidebar .save[aria-pressed=true]'),'selected save visible');
    assert(document.documentElement.scrollWidth<=document.documentElement.clientWidth+1,'page does not overflow');
    assert(getComputedStyle(query('.mast-art')).display==='none','decorative masthead disabled');
    assert(query('.foot details')?.textContent.includes('https://github.com/NotHGM/save-garage'),'full attribution retained');
    if(phase===0){
      assert(!!query('.overview .char'),'overview rendered');
      assert([...document.querySelectorAll('.char-art img')].every(i=>i.complete&&i.naturalWidth>0),'portraits loaded');
    }else if(profile==='weapon-custom'){
      assert(query('#tab-ammo')?.getAttribute('aria-selected')==='true','inventory selected');
      assert(query('[data-weapon-custom="0:13:abcdef12"]')?.value==='87654321','weapon customization retained');
      assert(query('#pending .review')?.textContent.includes('Demo extended magazine'),'weapon variant listed in review');
    }else if(profile==='wardrobe'){
      assert(query('#tab-appearance')?.getAttribute('aria-selected')==='true','appearance selected');
      assert(query('[data-wardrobe-character="lucia"]')?.value==='0x22222222','wardrobe selection retained');
      assert(query('#pending .review')?.textContent.includes('Demo tank top variant'),'wardrobe listed in review');
    }else if(profile==='consumables'){
      assert(query('#tab-ammo')?.getAttribute('aria-selected')==='true','inventory selected');
      assert(query('[data-inventory-edit="0:8"]')?.value==='4','quantity draft retained');
      assert(query('[data-inventory-edit="1:-123"]')?.value==='1','tool addition draft retained');
      assert(query('#pending .review')?.textContent.includes('Demo pills'),'quantity in review');
      assert(query('#pending .review')?.textContent.includes('Demo parachute'),'tool in review');
      assert(!query('.inventory-report')?.querySelector('input'),'raw inventory remains read-only');
    }else if(profile==='world-position'){
      assert(query('#tab-world')?.getAttribute('aria-selected')==='true','world selected');
      assert(query('[data-position-axis="0"]')?.value==='500','position draft set');
      assert(document.querySelectorAll('[data-position-axis]').length===3,'three axes');
      assert(query('#pending .review')?.textContent.includes('Experimental save position'),'position review');
      assert(query('#panel')?.textContent.includes('Gang and law state (read-only)'),'heat read-only');
    }else if(profile==='appearance'){
      assert(query('#tab-appearance')?.getAttribute('aria-selected')==='true','appearance selected');
      assert(query('[data-clean-character="lucia"]')?.checked,'cleaning selected');
      assert(query('.appearance-values')?.textContent.includes('769'),'stored dirt displayed');
      assert(query('#panel')?.textContent.includes('0x1116fccb'),'outfit slot shown');
      assert(query('#pending .review')?.textContent.includes('Experimental cleaning'),'cleaning listed in review');
      assert(query('.section-head .risk.caution'),'experimental warning visible');
    }else if(profile.startsWith('vehicle')){
      assert(query('#tab-vehicles')?.getAttribute('aria-selected')==='true','vehicles selected');
      assert(query('[data-plate="0"]')?.value==='VICEHEX','plate draft set');
      assert(document.querySelectorAll('[data-plate]').length===1,'unsupported record read-only');
      assert(query('#pending')&&!query('#pending').hidden,'pending review shown');
      assert(query('[data-repair-lights="0"]')?.checked===(profile==='vehicle'),'light reset exclusive');
      assert(query('[data-vehicle-reset="resetCondition"]')?.checked===(profile==='vehicle-condition'),'condition reset exclusive');
      assert(query('[data-vehicle-reset="resetNormalized"]')?.checked===(profile==='vehicle-fuel'),'fuel candidate exclusive');
      assert(query('[data-vehicle-reset="resetRepairCost"]')?.checked===(profile==='vehicle-cost'),'cost reset exclusive');
      assert(query('[data-vehicle-appearance="0"]')?.value===(profile==='vehicle-appearance'?'100c08':''),'appearance candidate exclusive');
      assert(query('.component-hashes')?.textContent.includes('0x9620fe54'),'component hashes displayed');
      assert(query('.vehicle-card')?.textContent.includes('3a96d083'),'inventory association displayed');
      assert(query('.vehicle-card')?.textContent.includes('headlight_l'),'stored components shown');
      assert(query('#pending .review')?.textContent.includes(profile==='vehicle-condition'?'Experimental full condition reset':profile==='vehicle-fuel'?'Experimental fuel candidate':profile==='vehicle-appearance'?'Experimental RGB-like field':profile==='vehicle-cost'?'Experimental repair cost reset':'Experimental light repair'),'selected reset listed in review');
      assert(query('.section-head .risk.caution'),'experimental warning visible');
    }else if(profile==='missing-ammo'){
      assert(query('#tab-ammo')?.getAttribute('aria-selected')==='true','ammo selected');
      assert(query('input[data-edit="ammo"][data-idx="-194"]')?.value==='40','missing ammo draft set');
      assert(document.documentElement.dataset.refillIsolated==='true','refill all excludes missing ammo');
      const report=query('.inventory-report');
      assert(report?.querySelectorAll('details').length===4,'inventory categories visible');
      assert(report?.textContent.includes('Demo water'),'registered inventory row shown');
      assert(!report?.querySelector('input'),'inventory inspector read-only');
      assert(query('#pending')&&!query('#pending').hidden,'pending review bar shown');
      assert([...document.querySelectorAll('.section-head')].some(h=>h.textContent.includes('Add missing ammo')&&h.querySelector('.risk.caution')),'experimental warning visible');
    }else{
      assert(query('#tab-money')?.getAttribute('aria-selected')==='true','money selected');
      assert(query('input[data-edit=money]')?.value===demoValue,'draft value retained');
      if(profile==='stash') {
        assert(document.querySelectorAll('input[data-edit=money]').length===1,'only stash is writable');
        assert(query('input[data-edit=money]')?.dataset.idx==='4','stash row selected');
        assert(query('.section-head .risk.caution'),'experimental warning visible');
      } else {
        const expected=profile==='empty-bank'?'12,000':'50,000';
        assert(query('[data-face="0:1"]')?.textContent.includes(expected),'bank preview updated');
        if(profile==='empty-bank') assert(query('.section-head .risk.caution'),'experimental warning visible');
      }
      assert(query('#pending')&&!query('#pending').hidden,'pending review bar shown');
      const tab=query('#tab-money');
      tab?.focus();
      tab?.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));
      assert(document.activeElement?.id==='tab-ammo','keyboard navigates downward');
    }
    document.documentElement.setAttribute('data-ui-result',failures.length?'FAIL: '+failures.join('; '):'PASS');
  },2200);
});
</script>"""


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    chrome = sys.argv[1]
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        shutil.copytree(ROOT / 'ui', root / 'ui', ignore=shutil.ignore_patterns('*.bak.*'))
        page = root / 'ui/index.html'
        page.write_text(page.read_text(encoding='utf-8').replace('</head>', MOCK + CHECK + '</head>'), encoding='utf-8')
        for width, height in ((1440, 1000), (1024, 768), (390, 844), (360, 800)):
            for phase, profile in ((0,'normal'), (2,'normal'), (2,'stash'), (2,'empty-bank'), (2,'missing-ammo'), (2,'vehicle'),(2,'vehicle-condition'),(2,'vehicle-fuel'),(2,'vehicle-appearance'),(2,'vehicle-cost'),(2,'appearance'),(2,'world-position'),(2,'consumables'),(2,'wardrobe'),(2,'weapon-custom')):
                run = subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
                                      '--allow-file-access-from-files', f'--window-size={width},{height}',
                                      '--virtual-time-budget=3000', '--dump-dom', page.as_uri() + f'?phase={phase}&profile={profile}'],
                                     capture_output=True, check=True, timeout=30)
                found = re.search(r'data-ui-result="([^"]+)"', run.stdout.decode('utf-8', errors='replace'))
                result = found.group(1) if found else 'No browser test result'
                print(f'{width}x{height}, {profile}, phase {phase}: {result}', flush=True)
                if result != 'PASS':
                    raise SystemExit(1)


if __name__ == '__main__':
    main()
