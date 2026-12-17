// Offline headless browser test. node test.mjs [path to Edge/Chromium]
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {spawnSync} from 'node:child_process';
const here=path.dirname(fileURLToPath(import.meta.url)), temp=fs.mkdtempSync(path.join(here,'check-'));
const browser=process.argv[2]||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
async function test(){
 const passed=[]; const ok=(v,k)=>{if(!v)throw Error(k);passed.push(k)};
 try{
 ok(P.n===6&&P.layers.length===2,'demo');const demoRecipe=recipe(P);ok(demoRecipe.layers[0].frames_rows.length===6,'frames_rows');
 install(newProject(8,8,'test'));setInk(0xfa4169ff);line(0,0,7,7,ink);ok(pixels().filter(Boolean).length===8,'line');
 clickBtn('copy');ok(P.n===2&&fi===1,'copy');clickBtn('clear');ok(!pixels().some(Boolean),'clear');clickBtn('undo');ok(pixels()[0]===ink,'undo');clickBtn('redo');ok(!pixels().some(Boolean),'redo');
 clickBtn('addLayer');ok(li===1&&P.layers.length===2,'layer');flood(1,1,ink);ok(pixels().every(x=>x===ink),'flood');stamp(0,0,0);ok(pixels()[0]===0,'eraser');
 const bytes=serialize(P);ok(serialize(deserialize(bytes))===bytes,'JSON');ok(recipe(P).layers[1].frames_rows[1][0]==='.AAAAAAA','grid');
 const blob=await new Promise(resolve=>png(true).toBlob(resolve,'image/png'));const c=await readPNG(blob);ok(c.width===16&&c.height===8&&readPixels(c,16,8)[9]===ink,'PNG-strip-roundtrip');
 const hit=$('board').getBoundingClientRect();board.onpointerdown({isPrimary:true,button:0,preventDefault(){},altKey:true,clientX:hit.left+1.5*zoom,clientY:hit.top+.5*zoom});ok(ink===0xfa4169ff,'picker');
 clickBtn('back');ok(fi===0&&pixels()[1]===ink,'frame-move');clickBtn('play');ok(playing,'play');clickBtn('play');ok(!playing,'pause');
 active().visible=false;ok(recipe(P).layers.length===1,'hide');let invalid=false;try{deserialize('{}')}catch{invalid=true}ok(invalid,'reject-invalid');
 install(demo());setInk(0xff935fff);document.title='PASS '+passed.join(',');document.body.dataset.example=btoa(JSON.stringify(recipe(P)));document.body.dataset.strip=png(true).toDataURL();
 }catch(e){document.title='FAIL '+e.message+' '+e.stack}
 function clickBtn(s){$(s).click()}
}
try{
 const src=fs.readFileSync(path.join(here,'index.html'),'utf8').replace('</body>',`<script>(${test.toString()})();</script></body>`);
 const page=path.join(temp,'test.html');fs.writeFileSync(page,src);
 const options=['--headless','--no-first-run','--no-default-browser-check','--disable-gpu','--disable-background-networking','--disable-sync','--host-resolver-rules=MAP * ~NOTFOUND','--user-data-dir='+path.join(temp,'profile'),'--window-size=1300,860','--virtual-time-budget=5000'];
 function run(args,file){const fd=fs.openSync(file,'w');const res=spawnSync(browser,[...options,...args,pathToFileURL(page).href],{stdio:['ignore',fd,'ignore'],timeout:30000});fs.closeSync(fd);if(res.error||res.status!==0)throw res.error||Error('browser exit '+res.status)}
 const out=path.join(temp,'dom');run(['--dump-dom'],out);const title=fs.readFileSync(out,'utf8').match(/<title>([\s\S]*?)<\/title>/)?.[1];console.log(title);if(!title?.startsWith('PASS'))throw Error('Not all tests passed');
 if(process.argv.includes('--screenshot')){
 const html=fs.readFileSync(out,'utf8');fs.writeFileSync(path.join(here,'demo.studio.json'),JSON.stringify(JSON.parse(Buffer.from(html.match(/data-example="([^"]+)"/)[1],'base64')),null,2));fs.writeFileSync(path.join(here,'demo.png'),Buffer.from(html.match(/data-strip="data:image\/png;base64,([^"]+)"/)[1],'base64'));run(['--screenshot='+path.join(here,'preview.png')],out);
 }
}finally{
 if(path.dirname(fs.realpathSync(temp))===fs.realpathSync(here)&&/^check-[a-zA-Z0-9_-]{6}$/.test(path.basename(temp)))fs.rmSync(temp,{recursive:true,maxRetries:5,retryDelay:200});
}
