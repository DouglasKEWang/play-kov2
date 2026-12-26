"""Exercise the standalone roster in Chromium. Run python -B tools/test_challenge_page.py."""
import html
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

BOOK = Path(__file__).resolve().parents[1] / "skills/play-kov2/references/challenge.html"
WIDTHS = (320, 390, 731, 1366)

# Run against an isolated copy. The actual page has no testing or network hooks.
PROBE = r"""
<script>
try {
 const assert=(ok,label)=>{if(!ok)throw Error(label)};
 const names=()=>[...$('list').querySelectorAll('[data-key] b')].map(x=>x.textContent);
 function search(text) {
  $('q').value=text;
  $('q').dispatchEvent(new Event('input'));
  return names();
 }
 const title=()=>$('intro').querySelector('h2').textContent;
 const first=()=>document.querySelector('#moves > .move-grid');
 const sorted=a=>a.slice().sort().join('|');
 const keys=()=>[...$('list').querySelectorAll('[data-key]')].map(b=>b.dataset.key);
 function fit(name){
  assert(document.documentElement.scrollWidth<=innerWidth,name+' page width');
  for(const el of document.querySelectorAll('.sheet,.move-card,.move-keys,.move-head,.move-evidence,.call-notes,.item,.chips,.calls,.call-overview button')) {
   assert(el.scrollWidth<=el.clientWidth+1,name+' overflow '+el.className);
  }
 }
 function checkMoves(p,area) {
  const cards=[...area.querySelectorAll('.move-card')];
  assert(p.moves.length&&cards.length===p.moves.length,p.name+' moves');
  for(const m of p.moves) {
   assert(matches(p,m.name),m.name+' search');
   if(m.input)assert(matches(p,m.input),m.input+' keys');
   assert(cards.some(c=>c.querySelector('h4').textContent===m.name&&
     Object.values(m).every(s=>c.textContent.includes(s))),m.name+' card');
  }
 }
 assert(names().length===41,'roster');
 assert(allies.length===12&&tokens.length===2&&$('list').querySelectorAll('.entry-name em').length===13,'marks');
 for(const p of entries) {
  search(p.name);
  assert(title()===p.name,p.name);
  assert($('hp').innerText.includes(fmt(p.hp)),p.name+' HP');
  assert($('cmp').options.length===41&&[...$('cmp').options].slice(1).every(o=>!summoned(byKey(o.value))),'HP roster');
  checkMoves(p,$('moves'));
  const call=linkedCall(p);
  assert(Boolean(call)===Boolean(boss(p)&&p.trial.seal_item),p.name+' seal');
  assert(Boolean(call)===Boolean($('showCall'))&&Boolean(call)===Boolean($('callMoves')),p.name+' link');
  if(call) {
   assert(call.code===p.trial.seal_item,p.name+' seal ID');
   assert(!$('moves').querySelector('kbd')&&$('callMoves').querySelector('kbd'),p.name+' side');
   checkMoves(call,$('callMoves'));
   $('showCall').click();assert(document.activeElement===$('callMoves'),p.name+' call link');
   const buttons=$('callMoves').querySelectorAll('[data-move]');
   assert(buttons.length===call.moves.length,p.name+' keys overview');
   buttons[0].click();
   assert(document.activeElement===$('callMoves').querySelector('.move-card'),p.name+' shortcut');
   $('callMoves').querySelector('.move-back').click();
   assert(document.activeElement===$('showCall'),p.name+' call return');
  }
  assert(document.querySelectorAll('.throw-card').length===(boss(p)?0:4),p.name+' items');
  fit(p.name);
  if(p.menu)assert(search(p.menu.join('-')).join()===p.name,p.name+' coordinates');
 }
 for(const p of calls) {
  for(const alias of [p.item,...(p.aliases||[]),p.code].filter(Boolean)){
   search(alias);assert(keys().includes(p.key),p.name+' alias '+alias);
  }
  search(p.item);$('list').querySelector('[data-key="'+p.key+'"]').click();
  assert(title()===p.name&&!$('hp')&&!$('cmp')&&$('moves').classList.contains('summon'),p.name+' summon');
  checkMoves(p,$('moves'));
  for(const v of [p.summon,p.cost,p.notes,p.obtain].filter(Boolean)){
   assert($('moves').textContent.includes(v),p.name+' usage');
  }
  fit(p.name);
  const featured=p.moves.find(m=>m.name!=='普通攻击')||p.moves[0];
  search(featured.name);assert(keys().includes(p.key),p.name+' '+featured.name);
  search(featured.input);assert(keys().includes(p.key),p.name+' '+featured.input);
 }
 search('');document.querySelector('[data-kind="ally"]').click();
 assert(keys().length===12&&keys().every(k=>byKey(k).kind==='ally'),'ally filter');
 assert(search('D').length===12,'summon key');
 search('A+B');assert(keys().includes('a31'),'ally power');
 search('许诸');assert(title()==='许褚'&&$('moves').querySelector('kbd'),'ally name');
 $('moves').querySelector('button[data-link]').click();
 assert(title()==='许褚'&&$('hp')&&$('callMoves'),'original boss');
 for(const t of tokens){
  $('calls').querySelector('[data-link="'+t.key+'"]').click();
  assert(title()===t.name&&!$('hp')&&names().length===2,t.name+' shortcut');
 }
 assert(search('战旗').includes('令旗')&&title()==='令旗','flag alias');
 assert(search('0x023B').includes('令旗')&&title()==='令旗','flag code');
 assert(search('虎符').includes('虎符')&&title()==='虎符','tiger seal');
 assert(search('木人锤地').includes('令旗')&&first().textContent.includes('↓↑+B'),'wooden warrior');
 assert(search('地动山摇').includes('虎符')&&first().textContent.includes('↓↑+B'),'war elephant');
 search('司马懿');assert($('moves').querySelector('.call-route button'),'banner source');
 search('真吕布');assert(!$('showCall'),'true Lu Bu');
 assert(search('横戟蓄力').includes('真吕布')&&first().textContent.includes('↓+B')&&
   first().textContent.includes('仍有 48'),'true Lu Bu crouch');
 search('普通吕布');assert($('showCall')&&$('callMoves').textContent.includes('吕布令'),'regular Lu Bu');
 const triple=['普通貂蝉','伪貂蝉','普通马超','锦马超','血赵云'];
 assert(sorted(search('三段跳'))===sorted(triple)&&search('单段跳').length===13,'jump');
 assert(search('文官').length===4&&search('武将').length===14,'thrower');
 assert(search('诸葛亮').length===2&&search('血匕首').length===2,'aliases');
 assert(sorted(search('长枪'))===sorted(['普通赵云','血赵云']),'weapon vs move');
 const numeric=search('28B');
 assert(numeric.includes('血赵云')&&first().querySelector('kbd'),'28B');
 assert(keys().includes('a31')&&!keys().includes('b31'),'playable ally input, not enemy');
 for(const q of ['↓↑B','↓↑+B','２８ｂ','2 8 + b'])assert(sorted(search(q))===sorted(numeric),q);
 assert(search('子龙朱雀').includes('血赵云')&&first().textContent.includes('子龙朱雀'),'move');
 const ground=search('2A');
 assert(ground.includes('普通庞统')&&ground.includes('隐庞统')&&JSON.stringify(ground)===JSON.stringify(search('↓+A')),'ground charm');
 assert($('detail').firstElementChild===$('moves')&&document.querySelector('.move-hit'),'move first');
 const rest=$('moves').querySelector('details');
 if(rest){rest.querySelector('summary').click();assert(rest.open,'expand');}
 $('showMoves').click();
 assert(document.activeElement===$('moves'),'jump to moves');
 document.querySelector('.move-back').click();
 assert(document.activeElement===$('showMoves'),'return');
 const m=source.bosses[0].moves[0];
 assert(search(m.name).includes(source.bosses[0].name)&&first().textContent.includes(m.counter),'boss');
 search('');document.querySelector('[data-kind="hero"]').click();
 assert(names().length===18,'playable');
 document.querySelector('[data-kind="boss"]').click();
 assert(names().length===23&&!search('28B').length&&!$('nomatch').hidden,'boss filter');
 $('nomatch').querySelector('button').click();$('next').click();
 assert(title()==='程昱','reset');
 parent.document.body.setAttribute('data-qa-'+innerWidth,'ok');
} catch(e) {
 parent.document.body.setAttribute('data-qa-'+innerWidth,e.message);
}
</script>
"""


def find_browser():
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        if shutil.which(name):
            return shutil.which(name)
    for root in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if not os.getenv(root):
            continue
        for path in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
            candidate = Path(os.environ[root]) / path
            if candidate.is_file():
                return str(candidate)


class RosterPageTest(unittest.TestCase):
    def test_offline_roster(self):
        browser = find_browser()
        if not browser:
            self.skipTest("需要本地 Chrome、Chromium 或 Edge 才能检查交互和布局")
        page = BOOK.read_text("utf-8").replace("</body>", PROBE + "</body>")
        frames = [f'<iframe width="{width}" height="960" srcdoc="{html.escape(page)}"></iframe>'
                  for width in WIDTHS]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as root:
            path = Path(root).resolve() / "offline.html"
            path.write_text('<!doctype html><meta charset="utf-8"><body>' + "".join(frames), "utf-8")
            args = [browser, "--headless", "--no-first-run", "--no-default-browser-check",
                    "--disable-background-networking", "--disable-sync", "--disable-extensions",
                    "--disable-component-update", "--host-resolver-rules=MAP * ~NOTFOUND",
                    f"--user-data-dir={root}/profile", "--dump-dom", path.as_uri()]
            run = subprocess.run(args, capture_output=True, timeout=120, check=True,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        results = dict(re.findall(r'data-qa-(\d+)="([^"]+)"', run.stdout.decode("utf-8", "replace")))
        self.assertEqual(results, {str(width): "ok" for width in WIDTHS})


if __name__ == "__main__":
    unittest.main()
