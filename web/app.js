// Bitbuzz OLTI website (2026-10-12): sign in, categories (OLTI first; more later), each PC's own OLTI app (Aplikasi PC),
// the server summary pages (Dasbor, Riwayat, Naskah, Kandidat) and Pengguna.
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(path,body){const r=await fetch(path,{method:body?'POST':'GET',headers:Object.assign({'X-OLTI':'1'},body?{'Content-Type':'application/json'}:{}),body:body?JSON.stringify(body):undefined,credentials:'same-origin'});
 let j={};try{j=await r.json()}catch(e){}if(r.status===401&&!path.startsWith('/api/masuk')){tampilMasuk();throw new Error(j.error||'Silakan masuk dulu.')}
 if(r.status===404&&path.startsWith('/api/dub'))throw new Error(t('Server website masih versi lama. Nyalakan ulang website (MULAI_WEBSITE.vbs) lalu muat ulang halaman ini.'));
 if(!r.ok||j.ok===false)throw new Error(j.error||('HTTP '+r.status));return j}
// ----- time in WIB -----
function wibDate(v){if(v==null||v==='')return null;const d=new Date(typeof v==='number'?v*1000:v);return isNaN(d)?null:d}
function wib(v){const d=wibDate(v);if(!d)return esc(v||'');const loc=LANG==='ko'?'ko-KR':LANG==='en'?'en-GB':'id-ID';
 return new Intl.DateTimeFormat(loc,{timeZone:'Asia/Jakarta',weekday:'short',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'}).format(d)+' WIB'}
const hariKey=v=>{const d=wibDate(v);return d?new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Jakarta'}).format(d):''};
function lalu(ts){if(!ts)return t('belum terlihat');const s=Math.max(0,Date.now()/1000-ts);const x=s<90?Math.round(s)+' dtk':s<5400?Math.round(s/60)+' mnt':s<172800?Math.round(s/3600)+' jam':Math.round(s/86400)+' hari';return x+' '+t('lalu')}
function dur(a,b){const x=wibDate(a),y=wibDate(b);if(!x||!y)return '';const s=Math.round((y-x)/1000);return s<60?s+' dtk':Math.floor(s/60)+' mnt '+(s%60)+' dtk'}
function jenisStatus(s){s=String(s||'');return /SELESAI/.test(s)?'selesai':/GAGAL|DITOLAK|PERLU/.test(s)?'gagal':/DIPROSES|MENUNGGU|BERJALAN/.test(s)?'proses':'lain'}
function badge(s){const k=jenisStatus(s);return `<span class="b ${k==='selesai'?'ok':k==='gagal'?'er':k==='proses'?'ac':''}">${esc(s)}</span>`}
const JEN={SCRIPT:'Naskah',VIDEO:'Video',SEARCH:'Cari'};
// ----- sign in / invitation -----
let SAYA=null;
function tampil(id){['masuk','undangan','app'].forEach(x=>$(x).classList.toggle('hide',x!==id));terjemahHalaman()}
function tampilMasuk(){SAYA=null;tampil('masuk')}
$('fMasuk').addEventListener('submit',async e=>{e.preventDefault();$('mPesan').textContent='';
 try{await api('/api/masuk',{id:$('mUser').value,password:$('mPass').value});$('mPass').value='';await mulai()}catch(err){$('mPesan').textContent=err.message}});
$('fUndang').addEventListener('submit',async e=>{e.preventDefault();$('uPesan').textContent='';
 if($('uPass').value!==$('uPass2').value)return $('uPesan').textContent=t('Password tidak sama.');
 try{const tok=location.pathname.split('/undangan/')[1]||'';await api('/api/undangan',{t:tok,id:$('uId').value.trim(),password:$('uPass').value});history.replaceState(null,'','/');
  tampil('masuk');$('mPesan').className='ok';$('mPesan').textContent=t('ID dan password tersimpan. Silakan masuk.');$('mUser').value=$('uId').value.trim()}catch(err){$('uPesan').textContent=err.message}});
$('keluar').addEventListener('click',async()=>{try{await api('/api/keluar',{})}catch(e){}tampilMasuk()});
function tandaiBahasa(){document.querySelectorAll('[data-lang]').forEach(b=>b.classList.toggle('on',b.dataset.lang===LANG))}
document.querySelectorAll('[data-lang]').forEach(b=>b.addEventListener('click',()=>{LANG=b.dataset.lang;try{localStorage.setItem('oltiweb_bahasa',LANG)}catch(e){}terjemahHalaman();tandaiBahasa();tema(document.documentElement.dataset.theme);if(SAYA)buka(HAL)}));
// ----- line icons (inline SVG — allowed by the CSP, no files from the internet) -----
const IKON={home:'<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
 monitor:'<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',chart:'<path d="M4 20V11M10 20V5M16 20v-6M2 20h20"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',file:'<path d="M14 3H6.5A1.5 1.5 0 0 0 5 4.5v15A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
 target:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
 users:'<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6M16 4.5a3.5 3.5 0 0 1 0 7M21.5 20c0-2.8-1.6-4.8-4-5.6"/>',
 film:'<rect x="3" y="3" width="18" height="18" rx="2.5"/><path d="M7.5 3v18M16.5 3v18M3 8h4.5M3 16h4.5M16.5 8H21M16.5 16H21"/>',
 lang:'<path d="m5 8 6 6M4 14l6-6 2-3M2 5h12M7 2h1M22 22l-5-10-5 10M14 18h6"/>',upload:'<path d="M12 16V4M7 9l5-5 5 5M4 20h16"/>',
 list:'<path d="M8 6h13M8 12h13M8 18h13M3.5 6h.01M3.5 12h.01M3.5 18h.01"/>',play:'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="m10 9 5 3-5 3z"/>',
 layers:'<path d="M12 3 2.5 8 12 13l9.5-5zM2.5 16 12 21l9.5-5M2.5 12 12 17l9.5-5"/>',check:'<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
 sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
 moon:'<path d="M20.5 14.5A8.5 8.5 0 1 1 9.5 3.5a7 7 0 0 0 11 11z"/>',logout:'<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
 menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',more:'<circle cx="12" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="12" cy="19" r="1"/>',
 refresh:'<path d="M20.5 12a8.5 8.5 0 1 1-2.5-6l2.5 2.5M20.5 3.5v5h-5"/>',spark:'<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 3v4M21 5h-4"/>',
 trend:'<path d="m3 17 6-6 4 4 8-8M15 7h6v6"/>'};
const ic=n=>`<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${IKON[n]||''}</svg>`;
// Theme: light by default (the new look). 'oltiweb_tema' stays because pc_shim.js / putar.js pass it on to the PC pages.
function tema(x){document.documentElement.dataset.theme=x;$('tema').innerHTML=ic(x==='light'?'moon':'sun');$('tema').title=t(x==='light'?'Mode gelap':'Mode terang');
 try{localStorage.setItem('oltiweb_tema2',x);localStorage.setItem('oltiweb_tema',x)}catch(e){}}
$('tema').addEventListener('click',()=>{tema(document.documentElement.dataset.theme==='light'?'dark':'light');if(HAL==='aplikasi')buka(HAL)});
try{tema(localStorage.getItem('oltiweb_tema2')||'light')}catch(e){tema('light')}
$('ciut').innerHTML=ic('menu');$('muat').innerHTML=ic('refresh');tandaiBahasa();
$('muat').addEventListener('click',()=>{if(SAYA)buka(HAL)});
$('btnSegar').addEventListener('click',()=>location.reload());
// ----- version + update log (like the OLTI app: shown once after a new version, again from the button) -----
let VERSI='';
const UPDATE_LOG=[['web v1.1','14 Okt 2026',['Seri disimpan di website untuk semua PC: tokoh yang sama memakai suara yang sama di PC mana pun (skill dub-1.3).',
 'Kesiapan PC menunjukkan PC yang ditolak website beserta alasannya, status Telegram, GPU dan versi Claude Code di tiap PC.',
 'PC admin menerbitkan update skill Dubbing sendiri saat nomor VERSION-nya naik.',
 'Kabar Telegram saat dubbing selesai atau gagal (setelah bot OLTI disambungkan).']],
 ['web v1.0','12 Okt 2026',['Website pertama bitbuzzproduction-local (web v1.0). Versi website terpisah dari OLTI (v4.0) dan skill Dubbing (dub-1.1).',
 'Tampilan baru: terang dan bersih, kotak pilihan kategori di atas menu, beranda per kategori, mode gelap tetap ada.',
 'Kategori Dubbing CN→KO: unggah video atau tempel folder, pilih PC, lalu semua tahap berjalan sendiri (mesin PC + Claude otomatis + render + CapCut).',
 'Antrean dubbing tiap PC terlihat langsung (diperbarui 5 detik), hasil bisa diputar dan diunduh, beserta judul dan prompt thumbnail siap tempel (KO · 中文 · ID).',
 'Halaman Seri dan Kesiapan PC. Admin bisa menerbitkan update skill Dubbing; PC memasangnya sendiri saat antrean kosong, dengan cadangan.',
 'Pojok kiri bawah seperti aplikasi OLTI: versi website + versi OLTI / Dubbing di PC yang dipilih, Segarkan, Update log, bahasa dan tema.']]];
// bottom-left: website version + the version of the open category on the chosen PC (reported by that PC's OLTI / Dubbing panel)
async function versiKiri(){const kat=katDari(HAL).id;let ext='';
 try{if(kat==='olti'){const pcs=(await api('/api/pc')).pc;let id=PCSEL;try{id=id||sessionStorage.getItem('oltiweb_pc')||''}catch(e){}
   const p=pcs.find(x=>x.id===id)||(SAYA.peran==='editor'?pcs.find(x=>x.id===SAYA.editor):null)||pcs.find(x=>x.tersambung)||pcs[0];
   if(p)ext=`OLTI ${p.versi||t('belum tersambung')} (${p.label})`}
  else if(kat==='dub'){const d=await api('/api/dub/pc');const pcs=d.pc;let id=DUBPC;try{id=id||sessionStorage.getItem('oltiweb_dubpc')||''}catch(e){}
   const p=pcs.find(x=>x.id===id)||pcs.find(x=>x.tersambung)||pcs[0];
   // 2026-10-15 (the user: "di tempatku sudah 1.6 tetapi di web tertulis 1.4"): lead with the newest published version,
   // then the PC chosen in the Dubbing pages and its own state, so it never reads as the viewer's own version
   const pc=p?`${p.label}: ${!p.versi?t('belum tersambung'):d.terbaru&&p.versi!==d.terbaru.versi?p.versi+', '+t('update menunggu'):p.versi+' ('+t('terbaru')+')'}`:'';
   ext=d.terbaru?`Dubbing ${d.terbaru.versi} · ${pc}`:(p?`Dubbing · ${pc}`:'')}}catch(e){}
 $('sVersi').textContent=VERSI+(ext?' · '+ext:'')}
setInterval(()=>{if(SAYA&&document.visibilityState==='visible')versiKiri()},60000);   // versions change while the page stays open
function bukaLog(){$('logJudul').textContent=t('Update log')+' · '+VERSI;
 $('logIsi').innerHTML=UPDATE_LOG.map(([v,tgl,isi])=>`<div class="logVer"><b>${esc(v)}</b> <span class="m kecil">${esc(tgl)}</span><ul>${isi.map(x=>`<li>${esc(t(x))}</li>`).join('')}</ul></div>`).join('');
 $('logBox').classList.remove('hide');try{localStorage.setItem('oltiweb_log_dilihat',VERSI)}catch(e){}}
$('btnLog').addEventListener('click',bukaLog);$('logTutup').addEventListener('click',()=>$('logBox').classList.add('hide'));
$('logBox').addEventListener('click',e=>{if(e.target===$('logBox'))$('logBox').classList.add('hide')});
// ----- pages -----
let HAL='',TIMER=null;
// Categories (switcher at the top of the menu): id, name, small sub-label, icon, pages [key, label, icon, tag].
// A new category (another kind of content) = one more entry here plus its pages; login, people and roles stay shared.
const KATEGORI=()=>[
 {id:'olti',nama:'OLTI',sub:'Rekap film',ikon:'film',hal:[['olti_beranda','Beranda','home'],['aplikasi',SAYA.peran==='editor'?'Aplikasi saya':'Aplikasi PC','monitor'],
  ...(SAYA.peran!=='editor'?[['dasbor','Dasbor','chart']]:[]),['riwayat','Riwayat','clock'],['naskah','Naskah','file'],['kandidat','Kandidat','target']]},
 {id:'dub',nama:'Dubbing',sub:'CN → KO',ikon:'lang',hal:[['dub_beranda','Beranda','home'],['dub_buat','Buat dubbing','upload'],['dub_antrean','Antrean','list'],
  ['dub_hasil','Hasil','play'],['dub_seri','Seri','layers'],['dub_pc','Kesiapan PC','check']]},
 ...(SAYA.peran==='admin'?[{id:'web',nama:'Website',sub:'Admin',ikon:'users',hal:[['pengguna','Pengguna','users']]}]:[])];
const HALAMAN=()=>KATEGORI().flatMap(k=>k.hal);
const katDari=h=>KATEGORI().find(k=>k.hal.some(([x])=>x===h))||KATEGORI()[0];
function nav(){const kat=katDari(HAL);
 $('kats').innerHTML=KATEGORI().map(k=>`<button data-kat="${k.id}" class="${k.id===kat.id?'on':''}" title="${esc(t(k.nama))} · ${esc(t(k.sub))}">${ic(k.ikon)}<span class="nm">${esc(t(k.nama))}<small>${esc(t(k.sub))}</small></span></button>`).join('');
 $('kats').querySelectorAll('[data-kat]').forEach(b=>b.addEventListener('click',()=>buka(KATEGORI().find(k=>k.id===b.dataset.kat).hal[0][0])));
 $('nav').innerHTML=kat.hal.map(([h,n,i,tag])=>`<button data-hal="${h}" class="${h===HAL?'on':''}" title="${esc(t(n))}"><span class="ik">${ic(i)}</span><span class="nm">${esc(t(n))}</span>${tag?`<span class="tag">${esc(t(tag))}</span>`:''}</button>`).join('');
 $('nav').querySelectorAll('[data-hal]').forEach(b=>b.addEventListener('click',()=>buka(b.dataset.hal)));
 const p=HALAMAN().find(([x])=>x===HAL);$('judul').textContent=p?(t(kat.nama)+'  ·  '+t(p[1])):'';
 if(kat.id!==nav.kat||HAL==='dub_pc'){nav.kat=kat.id;versiKiri()}}
function ciut(x){$('app').classList.toggle('ciut',x)}
$('ciut').addEventListener('click',()=>ciut(!$('app').classList.contains('ciut')));
async function buka(h){HAL=h;nav();clearInterval(TIMER);try{sessionStorage.setItem('oltiweb_hal',h)}catch(e){}
 $('isi').classList.toggle('penuh',h==='aplikasi');ciut(h==='aplikasi');
 $('isi').innerHTML=`<div class="m">${t('Sedang memuat…')}</div>`;
 const H={olti_beranda:hOltiBeranda,aplikasi:hAplikasi,dasbor:hDasbor,riwayat:hRiwayat,naskah:hNaskah,kandidat:hKandidat,pengguna:hPengguna,
  dub_beranda:hDubBeranda,dub_buat:hDubBuat,dub_antrean:hDubAntrean,dub_hasil:hDubHasil,dub_seri:hDubSeri,dub_pc:hDubPc};
 try{await (H[h]||hSegera)()}catch(e){$('isi').innerHTML=`<div class="card err">${esc(e.message)}</div>`}}
// ----- category home pages: greeting + quick action cards -----
function sapaan(){const j=+new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Jakarta',hour:'numeric',hour12:false}).format(new Date());
 return t(j<11?'Selamat pagi':j<15?'Selamat siang':j<18?'Selamat sore':'Selamat malam')}
const inisial=n=>String(n||'?').trim().charAt(0).toUpperCase()||'?';
function heroHtml(chip,judul,teks){return `<div class="hero"><div><span class="chip">${ic('trend')}${esc(t(chip))}</span><h1>${esc(t(judul))}</h1><p>${esc(t(teks))}</p></div>
 <div class="sapa"><span class="avatar">${esc(inisial(SAYA.nama))}</span><div><b>${esc(sapaan())}, ${esc(SAYA.nama)}</b><span class="m kecil">${esc(t('Semoga pekerjaan hari ini lancar.'))}</span></div></div></div>`}
function aksiHtml(list){return `<div class="aksiCepat">${list.map(([h,n,i,ket,segera])=>`<button data-ke="${h}" ${segera?'disabled':''}><span class="bulat">${ic(i)}</span>
 <span><b>${esc(t(n))}</b>${segera?` <span class="tag">${esc(t('Segera'))}</span>`:''}<br><span class="m">${esc(t(ket))}</span></span></button>`).join('')}</div>`}
function ikatAksi(){$('isi').querySelectorAll('[data-ke]').forEach(b=>b.addEventListener('click',()=>buka(b.dataset.ke)))}
const statKartu=(judul,angka,kelas,ket)=>`<div class="card stat"><span class="m kecil">${esc(t(judul))}</span><span class="angka">${angka}<small>${esc(t('pekerjaan'))}</small></span>${kelas?`<span class="b ${kelas}">${esc(t(ket||''))}</span>`:''}</div>`;
async function hOltiBeranda(){const d=await api('/api/riwayat');const today=hariKey(new Date().toISOString());const rows=d.rows.filter(r=>hariKey(r.mulai)===today);
 const n=k=>rows.filter(r=>jenisStatus(r.status)===k).length;const ed=SAYA.peran==='editor';
 $('isi').innerHTML=heroHtml('OLTI home','Mau mulai dari mana hari ini?','Rekap film Shorts: dari naskah sampai video jadi, dikerjakan agent OLTI di tiap PC.')+
  aksiHtml([['aplikasi',ed?'Aplikasi saya':'Aplikasi PC','monitor','Buat naskah, video, antrean dan hasil di PC'],...(ed?[]:[['dasbor','Dasbor','chart','Status semua PC editor saat ini']]),
   ['riwayat','Riwayat','clock','Semua pekerjaan beserta hasilnya'],['naskah','Naskah','file','Naskah per bahasa, judul dan deskripsi'],['kandidat','Kandidat','target','Video referensi yang bisa dipilih']])+
  `<div class="grid">${statKartu('Selesai hari ini',n('selesai'),'ok','Selesai')}${statKartu('Sedang diproses',n('proses'),'ac','Diproses')}${statKartu('Gagal / perlu bantuan',n('gagal'),'er','Gagal')}</div>`;
 ikatAksi()}
async function hDubBeranda(){
 $('isi').innerHTML=heroHtml('Dubbing home','Video Mandarin mana yang mau dibuat versi Korea?','Sulih suara Korea + subtitle Korea untuk video anime AI Tiongkok. Setiap PC memproses sendiri; website ini panel kontrolnya.')+
  aksiHtml([['dub_buat','Buat dubbing','upload','Tempel folder video, pilih PC, mulai'],['dub_antrean','Antrean','list','Status tiap video per tahap'],['dub_hasil','Hasil','play','Video, SRT, CapCut, judul dan thumbnail'],
   ['dub_seri','Seri','layers','Nama tokoh dan suara tiap seri'],['dub_pc','Kesiapan PC','check','ffmpeg, Python, API key, CapCut']])+
  `<div class="card"><h3>${esc(t('Alur kerja'))}</h3><div class="langkah">${[['1','Tempel folder video','Video mp4 Mandarin (suara + subtitle) masuk antrean PC'],['2','Mesin PC menyiapkan','Baca subtitle, pisahkan suara dan BGM, kenali pembicara, teks panel'],
   ['3','Claude menerjemahkan','Peran, suara, terjemahan Korea dan teks panel, otomatis'],['4','Render dan CapCut','Dubbing Typecast, kotak penutup, subtitle Korea, QC, draf CapCut'],['5','Hasil siap','Video, SRT, judul dan prompt thumbnail (KO · 中文 · ID)']]
   .map(([n,j,k])=>`<div class="stat"><span class="b ac">${n}</span><b>${esc(t(j))}</b><span class="m kecil">${esc(t(k))}</span></div>`).join('')}</div></div>`;
 ikatAksi()}
// ----- Dubbing CN→KO: each PC's Dubbing panel (skill bitbuzz-cn-dubbing, cd_panel.py) through the website -----
let DUBPC='';
let DUBINFO={};
async function dubPcs(){const d=await api('/api/dub/pc');DUBINFO=d;const pcs=d.pc;try{DUBPC=DUBPC||sessionStorage.getItem('oltiweb_dubpc')||''}catch(e){}
 if(!pcs.some(p=>p.id===DUBPC))DUBPC=(pcs.find(p=>p.tersambung)||pcs[0]||{}).id||'';return pcs}
function pcPilih(pcs,ulang){return `<div class="pcpilih"><span class="m kecil">${esc(t('PC'))}</span><select id="dubPc">${pcs.map(p=>`<option value="${p.id}" ${p.id===DUBPC?'selected':''}>${p.tersambung?'●':'○'} ${esc(p.label)}${p.tersambung?'':' — '+esc(t('belum tersambung'))}</option>`).join('')}</select></div>`}
function ikatPc(ulang){const s=$('dubPc');if(s)s.addEventListener('change',()=>{DUBPC=s.value;try{sessionStorage.setItem('oltiweb_dubpc',DUBPC)}catch(e){}versiKiri();ulang()})}
const dubApi=(p,b)=>api('/api/dub/'+DUBPC+p,b);
const berkasUrl=(tag,nama)=>'/api/dub/'+DUBPC+'/berkas?'+new URLSearchParams({tag,nama});
const DST={queued:['Menunggu giliran','',0],prepping:['Mesin menyiapkan','ac',1],prepped:['Claude menerjemahkan','ac',2],ready:['Menunggu render','ac',3],
 rendering:['Dubbing, render, QC','ac',3],needs_split:['Claude membagi video','wr',3],done:['Selesai','ok',4],error:['Gagal','er',-1],paused:['Dijeda','wr',-1],split:['Dibagi','ok',1]};
const TAHAP=['Antre','Persiapan','Terjemahan','Render','Selesai'];
// step names come from cd_queue.py (Korean); shown in the website's language
const LANGKAH={'트랙 확인':'Cek trek audio','자막 읽기':'Membaca subtitle','음원 분리':'Memisahkan suara dan BGM','화자 묶기':'Mengenali pembicara','창 글자 찾기':'Mencari teks panel',
 '화면 모음':'Gambar wajah per dialog','번역 시트':'Tabel terjemahan','더빙(TTS)':'Dubbing Typecast','렌더':'Render video','검수':'QC','SRT':'Subtitle SRT','캡컷':'Draf CapCut','대본 표':'Tabel naskah'};
const langkah=s=>{const m=String(s||'').match(/^(.*?)(_Part\d+of\d+)?$/);return t(LANGKAH[m[1]]||m[1])+(m[2]?' · '+m[2].slice(1):'')};
// estimated time (panel dub-1.6+: perkiraan {durasi, sisa, langkah, mulai}); older panels send nothing → nothing shown
const angkaVersi=v=>{const m=String(v||'').match(/(\d+)\.(\d+)/);return m?(+m[1])*1000+(+m[2]):0};
const durasiTeks=d=>{const m=Math.max(1,Math.round(d/60));return m<60?m+' '+t('mnt'):Math.floor(m/60)+' '+t('jam')+(m%60?' '+(m%60)+' '+t('mnt'):'')};
function etaHtml(it,umur){const p=it.perkiraan||{};if(!p.sisa)return '';
 const sisa=Math.max(0,p.sisa-(umur||0)),jam=new Date(Date.now()+sisa*1000).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'});
 if(['queued'].includes(it.status))return `<div class="m kecil">${esc(t('Video'))} ${durasiTeks(p.durasi)} · ${esc(t('lama proses ±'))}${durasiTeks(sisa)} ${esc(t('setelah gilirannya tiba'))}</div>`;
 const kerja=p.langkah==='Claude'?t('Claude sedang menerjemahkan'):p.langkah?langkah(p.langkah):t(DST[it.status]?DST[it.status][0]:'');
 return `<div class="eta"><span class="putar">⟳</span><b>${esc(kerja)}</b>${p.mulai?` · ${esc(t('berjalan'))} ${durasiTeks(Date.now()/1000-p.mulai)}`:''}
  <span style="flex:1"></span><span>${esc(t('perkiraan selesai'))} <b>±${durasiTeks(sisa)}</b> ${esc(t('lagi'))} (${esc(t('pukul'))} ${esc(jam)})</span></div>`}
function tahapHtml(st){const i=(DST[st]||['','',0])[2];return `<div class="tahap">${TAHAP.map((n,k)=>`<span class="${i<0?'':k<i?'lewat':k===i?'kini':''}">${esc(t(n))}</span>`).join('')}</div>`}
const namaVideo=v=>String(v||'').split(/[\\/]/).pop();
async function hDubBuat(){const pcs=await dubPcs();const pc=pcs.find(p=>p.id===DUBPC);
 const hidup=!!(pc&&pc.tersambung);
 $('isi').innerHTML=`<h2>${t('Buat dubbing')}</h2><p class="lead">${t('Video Mandarin (suara + subtitle tertanam) diproses di PC yang dipilih. Semua tahap berjalan sendiri sampai hasil siap.')}</p>
  <div class="dua"><div class="card"><h3>${t('Video')}</h3>${pcPilih(pcs)}
   ${hidup?'':`<div class="b wr" style="margin-bottom:10px">${esc(t('Panel Dubbing di PC ini belum tersambung.'))}</div>`}
   <label class="dropzone ${hidup?'':'mati'}" id="dZone"><input type="file" id="dFile" accept="video/mp4,.mp4" ${hidup?'':'disabled'}>
    <span class="bulat">${ic('upload')}</span><b>${t('Unggah video dari komputer ini')}</b><span class="m kecil" id="dFileNama">${t('Klik atau tarik berkas .mp4 ke sini — dikirim ke PC yang dipilih')}</span>
    <span class="progres hide" id="dProg"><i id="dProgBar"></i></span></label>
   <div class="atau"><span>${t('atau')}</span></div>
   <label class="lbl">${t('Folder atau file video yang sudah ada di PC itu')}<input id="dPath" placeholder="D:\\Video\\Seri A\\Episode 1" ${hidup?'':'disabled'}></label>
   <label class="lbl">${t('Folder proyek (opsional)')}<input id="dProj" placeholder="${esc(t('Kosongkan: dicari otomatis (folder yang berisi series)'))}" ${hidup?'':'disabled'}></label>
   <div class="row" style="margin-top:6px"><button class="p" id="dMulai" ${hidup?'':'disabled'}>${t('Masukkan ke antrean')}</button><span id="dPesan" class="m kecil"></span></div></div>
  <div class="card"><h3>${t('Yang terjadi setelah ini')}</h3><ol class="m daftar"><li>${t('Mesin PC membaca subtitle, memisahkan suara dan BGM, mengenali pembicara dan teks panel.')}</li>
   <li>${t('Claude di PC itu menentukan peran, suara, dan menerjemahkan ke Korea secara otomatis.')}</li><li>${t('Dubbing Typecast, kotak penutup, subtitle Korea, QC, lalu draf CapCut.')}</li>
   <li>${t('Hasil muncul di halaman Hasil. Video 100 menit di PC tanpa GPU butuh sekitar 8–10 jam.')}</li></ol></div></div>`;
 ikatPc(hDubBuat);
 const berhasil=()=>{$('dPesan').innerHTML=`<span class="ok">${esc(t('Masuk antrean.'))}</span> <button class="sm" id="dLihat">${esc(t('Lihat antrean'))}</button>`;$('dLihat').addEventListener('click',()=>buka('dub_antrean'))};
 const gagal=e=>{$('dPesan').innerHTML=`<span class="err">${esc(e.message)}</span>`};
 $('dMulai').addEventListener('click',async()=>{$('dPesan').textContent=t('Mengirim…');$('dMulai').disabled=true;
  try{await dubApi('/tambah',{path:$('dPath').value,project:$('dProj').value});berhasil()}catch(e){gagal(e)}$('dMulai').disabled=false});
 // upload: the file goes to that PC in 8 MB parts (Documents\Dubbing\masuk), then joins the queue by itself
 const kirim=async file=>{if(!file)return;if(!/\.mp4$/i.test(file.name))return gagal(new Error(t('Hanya berkas .mp4.')));
  $('dFileNama').textContent=file.name+' · '+(file.size/1048576).toFixed(0)+' MB';$('dProg').classList.remove('hide');$('dFile').disabled=true;$('dPesan').textContent=t('Mengunggah…');
  try{const PART=8*1024*1024;let at=0,last=null;
   while(at<file.size||at===0){const part=file.slice(at,Math.min(file.size,at+PART));
    const r=await fetch('/api/dub/'+DUBPC+'/unggah?'+new URLSearchParams({nama:file.name,mulai:at,total:file.size}),{method:'POST',headers:{'X-OLTI':'1','Content-Type':'application/octet-stream'},body:part,credentials:'same-origin'});
    let j={};try{j=await r.json()}catch(x){}if(!r.ok||j.ok===false)throw new Error(j.error||(r.status===404?t('Server website masih versi lama. Nyalakan ulang website (MULAI_WEBSITE.vbs) lalu muat ulang halaman ini.'):'HTTP '+r.status));
    last=j;at+=part.size;$('dProgBar').style.width=Math.round(100*at/Math.max(file.size,1))+'%';if(!part.size)break}
   $('dPesan').textContent=t('Memasukkan ke antrean…');await dubApi('/tambah',{path:last.path,project:$('dProj').value||last.proyek});berhasil()}
  catch(e){gagal(e)}$('dFile').disabled=false};
 $('dFile').addEventListener('change',()=>kirim($('dFile').files[0]));
 ['dragover','dragenter'].forEach(ev=>$('dZone').addEventListener(ev,e=>{e.preventDefault();$('dZone').classList.add('aktif')}));
 ['dragleave','drop'].forEach(ev=>$('dZone').addEventListener(ev,e=>{e.preventDefault();$('dZone').classList.remove('aktif')}));
 $('dZone').addEventListener('drop',e=>{if(hidup)kirim(e.dataTransfer.files[0])})}
async function hDubAntrean(){const pcs=await dubPcs();
 const draw=async()=>{let d;try{d=await dubApi('/status')}catch(e){if(HAL!=='dub_antrean')return;$('qIsi').innerHTML=`<div class="card kosong"><div class="bulat">${ic('monitor')}</div><b>${esc(t('PC ini belum tersambung'))}</b>${esc(e.message)}</div>`;return}
  if(HAL!=='dub_antrean')return;
  if($('qMati'))$('qMati').remove();
  $('qHead').innerHTML=`<span class="b ${d.worker?'ok':''}">${esc(t(d.worker?'Antrean berjalan':'Antrean berhenti'))}</span><span class="b ${d.claude.keadaan==='berjalan'?'ac':d.claude.keadaan==='menunggu'?'wr':''}">${esc(d.otak||'Claude')}: ${esc(d.claude.keadaan==='berjalan'?t('bekerja')+' · '+d.claude.tag:d.claude.keadaan==='menunggu'?t('menunggu top up'):t('menunggu'))}</span>${d.saldo_deepseek&&d.saldo_deepseek.usd!=null?`<span class="b ${d.saldo_deepseek.usd<=0.5?'er':''}">${esc(t('saldo DeepSeek'))} USD ${(+d.saldo_deepseek.usd).toFixed(2)}</span>`:''}
   <span class="m kecil">${esc(d.claude.pesan||'')}</span><span style="flex:1"></span>${d.umur>15?`<span class="m kecil">${esc(t('diperbarui'))} ${lalu(Date.now()/1000-d.umur)}</span>`:''}<button class="sm" data-op="${d.worker?'stop':'start'}">${esc(t(d.worker?'Hentikan antrean':'Jalankan antrean'))}</button>`;
  const nunggu=d.items.filter(it=>['queued','prepping','ready','rendering'].includes(it.status)).length;
  if(!d.worker&&nunggu&&!d.worker_stop)$('qHead').insertAdjacentHTML('afterend',`<div class="card err" id="qMati"><b>${esc(t('Antrean berhenti padahal masih ada video.'))}</b> ${esc(t('Tekan Jalankan antrean. Panel dub-1.6 ke atas menyalakannya lagi sendiri dalam 30 detik.'))}
   ${(d.worker_log||[]).length?`<details style="margin-top:6px"><summary class="kecil">${esc(t('Catatan terakhir pekerja antrean'))}</summary><pre class="kecil" style="white-space:pre-wrap">${esc(d.worker_log.join('\n'))}</pre></details>`:''}</div>`);
  const gagal=d.claude_gagal||{};const bisaJeda=angkaVersi(d.versi)>=angkaVersi('dub-1.7');
  $('qIsi').innerHTML=d.items.length?d.items.slice().reverse().map(it=>{const s=DST[it.status]||[it.status,'',0];
   const bag=it.bagian&&it.bagian.length===2?`<span class="b ac" style="margin-right:6px">${esc(t('Bagian'))} ${it.bagian[0]}/${it.bagian[1]}</span>`:'';
   const nama=it.induk?String(it.tag).replace(/_Bagian\d+of\d+$/,''):it.tag;
   return `<div class="card antre"><div class="row" style="justify-content:space-between"><div>${bag}<b>${esc(nama)}</b><div class="m kecil">${esc(it.induk?t('Potongan otomatis dari video panjang'):it.video)}</div>${it.status==='split'?`<div class="m kecil">${esc(t('Video panjang ini dibagi menjadi'))} ${it.bagian_n||''} ${esc(t('bagian; tiap bagian diproses sendiri di bawah.'))}</div>`:''}</div><span>${it.priority&&['queued','ready','paused'].includes(it.status)?`<span class="b ac">${esc(t('Diutamakan'))}</span> `:''}<span class="b ${s[1]}">${esc(t(s[0]))}</span></span></div>
    ${tahapHtml(it.status==='paused'?(it.status_before||'queued'):it.status)}${etaHtml(it,d.umur)||(it.step&&['prepping','rendering'].includes(it.status)?`<div class="m kecil">⟳ ${esc(langkah(it.step))}</div>`:'')}${it.error?`<div class="err kecil">${esc(it.error)}</div>`:''}${it.log_galat?`<details style="margin-top:4px"><summary class="kecil">${esc(t('Lihat catatan kegagalan'))}</summary><pre class="kecil" style="white-space:pre-wrap;max-height:260px;overflow:auto">${esc(it.log_galat)}</pre></details>`:''}
    ${(gagal[it.tag]||0)>=2&&['prepped','needs_split'].includes(it.status)?`<div class="err kecil">${esc(t('Claude gagal menyelesaikan video ini dua kali. Log di PC:'))} ~/.cndub/queue/logs/${esc(it.tag)}.claude.log</div>`:''}
    <div class="row" style="margin-top:8px">${(gagal[it.tag]||0)>=2?`<button class="sm p" data-op="claude" data-tag="${esc(it.tag)}">${esc(t('Coba Claude lagi'))}</button>`:''}${it.status==='done'?`<button class="sm p" data-hasil="${esc(it.tag)}">${esc(t('Lihat hasil'))}</button>`:''}${it.status==='error'?`<button class="sm" data-op="retry" data-tag="${esc(it.tag)}">${esc(t('Ulangi'))}</button>`:''}
    ${it.status==='paused'?`<button class="sm p" data-op="resume" data-tag="${esc(it.tag)}">▶ ${esc(t('Lanjutkan'))}</button>`:''}
    ${['queued','prepping','prepped','ready','rendering','needs_split'].includes(it.status)&&bisaJeda?`<button class="sm" data-op="pause" data-tag="${esc(it.tag)}">⏸ ${esc(t('Jeda'))}</button>`:''}
    ${['queued','ready','paused'].includes(it.status)&&bisaJeda?`<button class="sm" data-op="first" data-tag="${esc(it.tag)}">⤒ ${esc(t('Utamakan'))}</button>`:''}
    <button class="sm" data-op="remove" data-tag="${esc(it.tag)}">${esc(t('Hapus dari antrean'))}</button><span class="m kecil" style="margin-left:auto">${esc(it.updated||'')}</span></div></div>`}).join('')
   :`<div class="card kosong"><div class="bulat">${ic('list')}</div><b>${esc(t('Antrean kosong'))}</b>${esc(t('Tambahkan video di halaman Buat dubbing.'))}</div>`;
  $('isi').querySelectorAll('[data-op]').forEach(b=>b.addEventListener('click',async()=>{if(b.dataset.op==='remove'&&!confirm(t('Hapus video ini dari antrean? Berkas hasil tidak ikut terhapus.')))return;
   if(b.dataset.op==='pause'&&!confirm(t('Jeda video ini? Langkah yang sedang berjalan dihentikan (diulang dari awal langkah itu saat dilanjutkan); langkah yang sudah selesai tetap tersimpan. Antrean lanjut ke video berikutnya.')))return;
   b.disabled=true;try{await dubApi('/aksi',{op:b.dataset.op,tag:b.dataset.tag||''})}catch(e){alert(e.message)}draw()}));
  $('isi').querySelectorAll('[data-hasil]').forEach(b=>b.addEventListener('click',()=>{DUBTAG=b.dataset.hasil;buka('dub_hasil')}))};
 $('isi').innerHTML=`<h2>${t('Antrean')}</h2><p class="lead">${t('Diperbarui otomatis setiap 5 detik.')}</p><div class="row" style="margin-bottom:14px">${pcPilih(pcs)}</div><div class="card row" id="qHead"><span class="m">${esc(t('Menunggu jawaban dari PC itu… (bisa lebih lama bila PC sedang memproses video)'))}</span></div><div id="qIsi"></div>`;
 ikatPc(hDubAntrean);await draw();TIMER=setInterval(()=>draw().catch(()=>{}),5000)}
let DUBTAG='';
// copy: navigator.clipboard only works on https/localhost; on http://ZUL-KANTOR:8080 fall back to a hidden textarea
function salin(teks,btn){const ok=()=>{if(btn){const a=btn.textContent;btn.textContent=t('Tersalin');setTimeout(()=>btn.textContent=a,1500)}};
 if(navigator.clipboard&&window.isSecureContext)return navigator.clipboard.writeText(teks).then(ok);
 const ta=document.createElement('textarea');ta.value=teks;ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);ta.select();
 try{document.execCommand('copy');ok()}catch(e){alert(t('Tidak bisa menyalin otomatis. Pilih teksnya lalu tekan Ctrl+C.'))}ta.remove()}
async function hDubHasil(){const pcs=await dubPcs();let d;
 $('isi').innerHTML=`<h2>${t('Hasil')}</h2><p class="lead">${t('Video jadi, subtitle, draf CapCut, judul dan prompt thumbnail.')}</p><div class="row" style="margin-bottom:14px">${pcPilih(pcs)}</div><div id="hIsi"></div>`;ikatPc(hDubHasil);
 try{d=await dubApi('/status')}catch(e){$('hIsi').innerHTML=`<div class="card kosong"><div class="bulat">${ic('monitor')}</div><b>${esc(t('PC ini belum tersambung'))}</b>${esc(e.message)}</div>`;return}
 const done=d.items.filter(it=>it.status==='done').reverse();
 if(!done.length){$('hIsi').innerHTML=`<div class="card kosong"><div class="bulat">${ic('play')}</div><b>${esc(t('Belum ada hasil'))}</b>${esc(t('Video yang selesai diproses akan muncul di sini.'))}</div>`;return}
 if(!done.some(it=>it.tag===DUBTAG))DUBTAG=done[0].tag;
 $('hIsi').innerHTML=`<div class="hasil"><div class="card daftarHasil">${done.map(it=>`<button class="${it.tag===DUBTAG?'on':''}" data-tag="${esc(it.tag)}"><b>${esc(it.tag)}</b><span class="m kecil">${esc(it.updated||'')}</span></button>`).join('')}</div><div id="hDetail"><div class="m">${t('Sedang memuat…')}</div></div></div>`;
 $('hIsi').querySelectorAll('[data-tag]').forEach(b=>b.addEventListener('click',()=>{DUBTAG=b.dataset.tag;hDubHasil()}));
 const h=await dubApi('/hasil?tag='+encodeURIComponent(DUBTAG));const mp4=h.berkas.filter(f=>/\.mp4$/i.test(f.nama));
 const blok=(j,x)=>x?`<div class="card"><h3>${esc(t(j))}</h3><div class="txt">${esc(x)}</div></div>`:'';
 // thumbnail prompt ready to paste: the English prompt is the ``` block of 썸네일_프롬프트.md
 const kode=(String(h.prompt||'').match(/```[a-z]*\r?\n([\s\S]*?)```/)||[])[1]||'';
 const kartuPrompt=h.prompt?`<div class="card"><div class="row" style="justify-content:space-between"><h3 style="margin:0">${esc(t('Prompt thumbnail (siap tempel)'))}</h3>
   <div class="row">${h.seri?`<span class="b ${h.thumbnail_ada?'ok':'wr'}">${esc(h.seri)} · ${esc(t(h.thumbnail_ada?'Thumbnail ada':'Thumbnail belum ada'))}</span>`:''}${kode?`<button class="sm p" id="hSalinPrompt">${esc(t('Salin prompt'))}</button>`:''}</div></div>
   <p class="m kecil">${esc(t('Tempel ke pembuat gambar (mis. ChatGPT / Midjourney). Teks logo Korea sudah ada di dalam prompt; periksa ejaannya setelah gambar jadi.'))}</p>
   ${kode?`<div class="txt kode">${esc(kode.trim())}</div>`:''}<details style="margin-top:10px"><summary class="m">${esc(t('Lihat lengkap (teks logo, arti KO · 中文 · ID, langkah kerja)'))}</summary><div class="txt">${esc(h.prompt)}</div></details></div>`:'';
 const kartuJudul=h.judul?`<div class="card"><div class="row" style="justify-content:space-between"><h3 style="margin:0">${esc(t('Judul dan teks thumbnail (KO · 中文 · ID)'))}</h3><button class="sm" id="hSalinJudul">${esc(t('Salin semua'))}</button></div><div class="txt" style="margin-top:10px">${esc(h.judul)}</div></div>`:'';
 $('hDetail').innerHTML=`${mp4.length?`<div class="card"><video class="pemutar" controls preload="metadata" src="${berkasUrl(h.tag,mp4[0].nama)}"></video>
   ${mp4.length>1?`<div class="row" style="margin-top:8px">${mp4.map((f,i)=>`<button class="sm ${i?'':'on'}" data-mp4="${esc(f.nama)}">${esc(f.nama.replace(/_한국어더빙\.mp4$/,''))}</button>`).join('')}</div>`:''}</div>`:''}
  <div class="card"><h3>${t('Berkas')}</h3><table><tbody>${h.berkas.map(f=>`<tr><td>${esc(f.nama)}</td><td class="m kecil">${f.kb.toLocaleString()} KB</td><td><a href="${berkasUrl(h.tag,f.nama)}" download="${esc(f.nama)}">${t('Unduh')}</a></td></tr>`).join('')}</tbody></table>
   <div class="m kecil" style="margin-top:8px">${t('Folder di PC')}: ${esc(h.folder)}</div>${h.capcut.length?`<div style="margin-top:8px"><span class="m kecil">${t('Draf CapCut (buka di CapCut PC itu)')}:</span> ${h.capcut.map(c=>`<span class="b ac">${esc(c)}</span>`).join(' ')}</div>`:''}</div>
  ${kartuJudul}${kartuPrompt}${blok('Laporan Claude (baris tidak yakin, peran baru)',h.laporan)}${blok('Hasil QC',h.qc)}`;
 if($('hSalinPrompt'))$('hSalinPrompt').addEventListener('click',()=>salin(kode.trim(),$('hSalinPrompt')));
 if($('hSalinJudul'))$('hSalinJudul').addEventListener('click',()=>salin(h.judul,$('hSalinJudul')));
 $('hDetail').querySelectorAll('[data-mp4]').forEach(b=>b.addEventListener('click',()=>{$('hDetail').querySelectorAll('[data-mp4]').forEach(x=>x.classList.toggle('on',x===b));$('hDetail').querySelector('video').src=berkasUrl(h.tag,b.dataset.mp4)}))}
async function hDubSeri(){   // web v1.1: one series book on the website, shared by every PC
 $('isi').innerHTML=`<h2>${t('Seri')}</h2><p class="lead">${t('Satu buku seri untuk semua PC: nama tokoh dan suaranya tetap sama di setiap episode dan di PC mana pun. Diisi otomatis oleh Claude.')}</p><div id="sIsi"></div>`;
 let d;try{d=await api('/api/dub/seri')}catch(e){$('sIsi').innerHTML=`<div class="card err">${esc(e.message)}</div>`;return}
 $('sIsi').innerHTML=d.seri.length?d.seri.map(s=>`<div class="card"><div class="row" style="justify-content:space-between"><div><b style="font-size:16px">${esc(s.seri)}</b><div class="m kecil">${esc(s.judul)} · ${esc(t('versi'))} ${s.versi} · ${esc(s.waktu)}${s.dari?' · '+esc(s.dari):''} · ${s.istilah} ${esc(t('istilah'))}</div></div>
  <span class="b ${s.prompt?'ok':'wr'}">${esc(t(s.prompt?'Prompt thumbnail ada':'Prompt thumbnail belum ada'))}</span></div>
  ${(s.konflik||[]).length?`<div class="txt" style="margin-top:8px"><b>${esc(t('Suara berbeda dari PC lain (yang tersimpan tetap dipakai)'))}:</b><br>${s.konflik.map(esc).join('<br>')}</div>`:''}
  <table style="margin-top:8px"><thead><tr><th>${t('Peran')}</th><th>${t('Suara')}</th><th>${t('Ciri')}</th></tr></thead><tbody>${Object.entries(s.cast||{}).map(([r,c])=>`<tr><td><b>${esc(r)}</b></td><td>${esc(c.voice)}</td><td class="m kecil">${esc(c.look)}</td></tr>`).join('')}</tbody></table></div>`).join('')
  :`<div class="card kosong"><div class="bulat">${ic('layers')}</div><b>${esc(t('Belum ada seri'))}</b>${esc(t('Seri dibuat otomatis saat video pertama diterjemahkan.'))}</div>`}
async function hDubPc(){const pcs=await dubPcs();const tb=DUBINFO.terbaru,admin=!!DUBINFO.admin,hidup=pcs.filter(p=>p.tersambung);
 const kartuUpdate=`<div class="card"><div class="row" style="justify-content:space-between"><h3 style="margin:0">${esc(t('Update skill Dubbing'))}</h3>
   ${tb?`<span class="b ac">${esc(t('Diterbitkan'))}: ${esc(tb.versi)} · ${esc(tb.waktu)}</span>`:`<span class="b">${esc(t('Belum ada yang diterbitkan'))}</span>`}</div>
  <p class="m kecil">${esc(t('PC yang tersambung memasang versi terbitan sendiri saat antreannya kosong (versi lama disimpan sebagai cadangan). Python/model baru tidak dipasang otomatis.'))}</p>
  ${tb&&tb.catatan?`<div class="txt" style="margin-bottom:10px">${esc(tb.catatan)}</div>`:''}
  <p class="m kecil">${esc(t('PC admin menerbitkan sendiri saat nomor VERSION skill-nya naik.'))} · ${DUBINFO.telegram?`<span class="ok">${esc(t('Telegram tersambung'))}</span>`:esc(t('Telegram belum disambungkan (sambungkan bot di aplikasi OLTI admin)'))}</p>
  ${admin?`<div class="row"><select id="tPc">${hidup.map(p=>`<option value="${p.id}">${esc(p.label)} · ${esc(p.versi||'?')}</option>`).join('')}</select>
   <input id="tCatatan" placeholder="${esc(t('Catatan update (apa yang berubah)'))}" style="flex:1;min-width:240px">
   <button class="p" id="tGo" ${hidup.length?'':'disabled'}>${esc(t('Terbitkan update skill'))}</button></div><div id="tPesan" class="m kecil" style="margin-top:6px">${esc(t('Skill di PC yang dipilih dipaketkan apa adanya. Naikkan dulu nomor di berkas VERSION skill itu.'))}</div>`:''}</div>`;
 $('isi').innerHTML=`<h2>${t('Kesiapan PC')}</h2><p class="lead">${t('Semua PC yang bisa menjalankan Dubbing. Yang tersambung diperiksa langsung.')}</p>${kartuUpdate}<div class="grid" id="pIsi">${pcs.map(p=>`<div class="card" id="pc_${p.id}"><div class="row" style="justify-content:space-between"><b>${esc(p.label)}</b>
  <span class="b ${p.tersambung?'ok':''}">${esc(t(p.tersambung?'Tersambung':'Belum tersambung'))}</span></div>
  <div class="m kecil">${p.versi?`<b>${esc(p.versi)}</b>${tb&&p.versi!==tb.versi?` <span class="b wr">${esc(t('update'))} ${esc(tb.versi)}</span>`:tb?` <span class="b ok">${esc(t('terbaru'))}</span>`:''} · `:''}${esc(t('aktif'))} ${lalu(p.terlihat)}</div>
  ${p.ditolak?`<div class="txt err" style="margin:6px 0">${esc(t('Ditolak website'))} ${lalu(p.ditolak.waktu)}: ${esc(t(p.ditolak.alasan))} (${esc(p.ditolak.ip)})</div>`:''}
  <div class="pemb m kecil"></div><div class="cek m kecil">${p.tersambung?t('Sedang memeriksa…'):t('Nyalakan MULAI_PANEL_DUBBING.vbs di PC ini.')}</div></div>`).join('')}</div>
  ${Object.entries(DUBINFO.ditolak_lain||{}).map(([id,x])=>`<div class="card err">${esc(t('Ditolak website'))}: ${esc(id)} ${lalu(x.waktu)} · ${esc(t(x.alasan))} (${esc(x.ip)})</div>`).join('')}`;
 if($('tGo'))$('tGo').addEventListener('click',async()=>{if(!confirm(t('Terbitkan skill dari PC ini ke semua PC?')))return;$('tGo').disabled=true;$('tPesan').textContent=t('Membuat paket di PC itu…');
  try{const r=await api('/api/dub-terbit',{pc:$('tPc').value,catatan:$('tCatatan').value});$('tPesan').innerHTML=`<span class="ok">${esc(t('Diterbitkan'))}: ${esc(r.terbaru.versi)} (${Math.round(r.terbaru.ukuran/1024)} KB)</span>`;setTimeout(hDubPc,1200)}
  catch(e){$('tPesan').innerHTML=`<span class="err">${esc(e.message)}</span>`;$('tGo').disabled=false}});
 for(const p of hidup){try{const k=await api('/api/dub/'+p.id+'/kesiapan');if(HAL!=='dub_pc')return;const box=$('pc_'+p.id);
   const pb=k.pembaruan||{};box.querySelector('.pemb').innerHTML=(pb.keadaan?`<span class="b ${/gagal/.test(pb.keadaan)?'er':'ac'}">${esc(t('Pembaruan'))} ${esc(pb.versi)}: ${esc(t(pb.keadaan))}</span> `:'')+
    (k.cadangan&&admin?`<button class="sm" data-kembali="${p.id}">${esc(t('Kembali ke'))} ${esc(k.cadangan)}</button>`:'');
   const g=k.gpu||{},gp=g.pasang||{},jalan=['mengunduh','menunggu saat aman','memasang'].includes(gp.keadaan);
   box.querySelector('.cek').innerHTML=`<ul class="cekList">${k.cek.map(c=>`<li class="${c.ok?'ok':'err'}"><span>${c.ok?'✓':'✗'}</span><b>${esc(t(c.nama))}</b><span class="m">${esc(c.ket)}</span></li>`).join('')}</ul>`+
    (gp.keadaan?`<div class="txt ${gp.keadaan==='gagal'?'err':''}" style="margin-top:6px">${esc(t('Pasang GPU'))}: <b>${esc(t(gp.keadaan))}</b> ${esc(gp.pesan||'')}</div>`:'')+
    (admin&&g.nama&&!g.cuda&&!jalan?`<button class="sm p" style="margin-top:6px" data-gpu="${p.id}">${esc(t('Pasang GPU'))} (±3 GB)</button>`:'');
   const gb=box.querySelector('[data-gpu]');if(gb)gb.addEventListener('click',async()=>{
    if(!confirm(t('Pasang GPU di PC ini? Paket ±3 GB diunduh sambil antrean tetap berjalan, lalu dipasang saat langkah pemisahan suara tidak berjalan.')))return;
    gb.disabled=true;try{const r=await api('/api/dub/'+p.id+'/aksi',{op:'gpu'});alert(r.pesan)}catch(e){alert(e.message)}setTimeout(hDubPc,3000)});
   const kb=box.querySelector('[data-kembali]');if(kb)kb.addEventListener('click',async()=>{if(!confirm(t('Kembalikan skill di PC ini ke versi sebelumnya? Panel menyala ulang sendiri.')))return;
    kb.disabled=true;try{const r=await api('/api/dub/'+p.id+'/aksi',{op:'kembali'});alert(r.pesan)}catch(e){alert(e.message)}setTimeout(hDubPc,8000)})}
  catch(e){$('pc_'+p.id).querySelector('.cek').innerHTML=`<span class="err">${esc(e.message)}</span>`}}}
async function hSegera(){const p=HALAMAN().find(([x])=>x===HAL)||['','','spark'];
 $('isi').innerHTML=`<div class="card kosong"><div class="bulat">${ic(p[2]||'spark')}</div><b>${esc(t(p[1]))}</b>${esc(t('Halaman ini sedang dibuat dan segera hadir.'))}</div>`}
window.addEventListener('message',e=>{if(e.origin!==location.origin||!e.data)return;
 if(e.data.olti==='keluar')tampilMasuk();
 if(e.data.olti==='halaman')try{sessionStorage.setItem('oltiweb_pc_hal_'+e.data.pc,e.data.hash||'')}catch(x){}});
// Aplikasi PC: the OLTI app of a PC, exactly as on that PC (its version, files and queue), through the website
let PCSEL='';
async function hAplikasi(){const d=await api('/api/pc');const pcs=d.pc;if(!pcs.length)throw new Error(t('Tidak ada PC yang boleh dibuka.'));
 try{PCSEL=PCSEL||sessionStorage.getItem('oltiweb_pc')||''}catch(e){}
 if(!pcs.some(p=>p.id===PCSEL))PCSEL=(SAYA.peran==='editor'?pcs.find(p=>p.id===SAYA.editor):null)?.id||(pcs.find(p=>p.tersambung)||pcs[0]).id;
 const bar=()=>pcs.length<2?'':pcs.map(p=>`<button class="sm pcb ${p.id===PCSEL?'on':''}" data-pc="${p.id}"><span class="dot ${p.tersambung?'hidup':''}"></span>${esc(p.label)}${p.versi?' <span class="m">'+esc(p.versi)+'</span>':''}</button>`).join('');
 const sel=pcs.find(p=>p.id===PCSEL);
 $('isi').innerHTML=`<div class="pcbar"><div class="row" id="pcList">${bar()}</div><div class="m kecil" id="pcNote">${sel&&!sel.boleh_ubah?t('Hanya melihat: tombol yang mengubah sesuatu ditolak.'):''}</div></div>
  <iframe id="pcFrame" class="pcframe" title="OLTI"></iframe>`;
 let hash='';try{hash=sessionStorage.getItem('oltiweb_pc_hal_'+PCSEL)||''}catch(e){}
 $('pcFrame').src='/pc/'+PCSEL+'/'+hash;
 const ikat=()=>$('pcList').querySelectorAll('[data-pc]').forEach(b=>b.addEventListener('click',()=>{PCSEL=b.dataset.pc;try{sessionStorage.setItem('oltiweb_pc',PCSEL)}catch(e){}versiKiri();hAplikasi()}));ikat();
 TIMER=setInterval(async()=>{try{const x=await api('/api/pc');if(HAL!=='aplikasi')return;pcs.splice(0,pcs.length,...x.pc);$('pcList').innerHTML=bar();ikat()}catch(e){}},15000)}
function situs(n){if(!n)return;document.title=n;document.querySelectorAll('.situs').forEach(x=>x.textContent=n);try{localStorage.setItem('oltiweb_situs',n)}catch(e){}}
async function mulai(){const s=await api('/api/saya');situs(s.situs);if(!s.masuk)return tampilMasuk();SAYA=s.saya;
 VERSI=s.versi||'';$('brandVer').textContent=VERSI?'studio · '+VERSI:'studio';$('sVersi').textContent=VERSI;nav.kat='';
 let dilihat='';try{dilihat=localStorage.getItem('oltiweb_log_dilihat')||''}catch(e){}if(VERSI&&dilihat!==VERSI)setTimeout(bukaLog,600);
 $('sNama').textContent=SAYA.nama;$('sInisial').textContent=inisial(SAYA.nama);
 $('sPeran').textContent=t(SAYA.peran==='admin'?'Admin':SAYA.peran==='boss'?'Boss':'Editor')+(SAYA.peran==='editor'?' · '+SAYA.label:'');
 tampil('app');let h='';try{h=sessionStorage.getItem('oltiweb_hal')||''}catch(e){}
 buka(HALAMAN().some(([k])=>k===h)?h:HALAMAN()[0][0])}
// Dasbor (admin, boss): every PC + the latest jobs, refreshed every 5 s while open
async function hDasbor(){const draw=async()=>{const d=await api('/api/dasbor');if(HAL!=='dasbor')return;const today=hariKey(new Date().toISOString());
  const kartu=d.panels.filter(p=>p.editor!=='MANAGER').map(p=>{const rows=d.rows.filter(r=>r.editor===p.editor&&hariKey(r.mulai)===today);
   const n=k=>rows.filter(r=>jenisStatus(r.status)===k).length;const putus=p.terlihat&&Date.now()/1000-p.terlihat>300&&/DIPROSES/.test(p.status||'');
   const disk=p.disk?` · <span class="${p.disk.bebas_gb<30?'err':''}">💽 ${Math.round(p.disk.bebas_gb)} ${t('GB bebas')}</span>`:'';
   return `<div class="card" style="${putus?'border-color:var(--er)':''}"><div class="row" style="justify-content:space-between"><b>${esc(p.label)}</b>${badge(p.status||'-')}</div>
    <div class="m kecil">${p.versi?'<b>'+esc(p.versi)+'</b>':t('versi belum diketahui')}${disk}</div>
    <div class="m kecil">${putus?'<span class="err">'+t('TERPUTUS')+'</span> · ':''}${t('aktif')} ${lalu(p.terlihat)}</div>
    <div class="row kecil" style="margin-top:6px"><span>${t('Hari ini')}:</span><span class="b ok">✓ ${n('selesai')}</span><span class="b er">✗ ${n('gagal')}</span><span class="b ac">⟳ ${n('proses')}</span></div>
    <div class="m kecil" style="margin-top:6px;max-height:3.2em;overflow:hidden">${esc(String(p.message||'').slice(0,160))}</div></div>`}).join('');
  $('isi').innerHTML=`<h2>${t('Dasbor')}</h2><div class="m kecil" style="margin:-8px 0 12px">${t('dari server LAN kantor')} · ${wib(d.waktu)}</div><div class="grid">${kartu}</div>
   <div class="card"><b>${t('Pekerjaan terbaru')}</b>${tabelRiwayat(d.rows.slice(0,60),true)}</div>`};
 await draw();TIMER=setInterval(()=>draw().catch(()=>{}),5000)}
function tabelRiwayat(rows,denganEditor){if(!rows.length)return `<div class="m">${t('Tidak ada data.')}</div>`;let hari=null;
 return `<table><thead><tr><th>${t('Waktu')}</th><th>${t('Jenis')}</th><th>${t('Proyek · pesan')}</th>${denganEditor?`<th>${t('Editor')}</th>`:''}<th>${t('Status')}</th></tr></thead><tbody>`+rows.map(r=>{const k=hariKey(r.mulai);
  const head=k!==hari?`<tr><td colspan="5" class="hari">${esc(wib(r.mulai).split(',')[0])} ${esc(k)}</td></tr>`:'';hari=k;
  return head+`<tr><td class="kecil">${wib(r.mulai)}${r.selesai?'<div class="m">⏱ '+dur(r.mulai,r.selesai)+'</div>':''}</td><td>${esc(t(JEN[r.jenis]||r.jenis))}</td>
   <td>${r.kode?'<b>'+esc(r.kode)+'</b><br>':''}<span class="m kecil">${esc(String(r.pesan||'').replace(/^.*?versi v[\d.]+[^|]*\|\s*/,'').slice(0,260))}</span></td>
   ${denganEditor?`<td class="kecil">${esc(r.editor_label||r.editor)}</td>`:''}<td>${badge(r.status)}</td></tr>`}).join('')+'</tbody></table>'}
// Riwayat: filters, search, grouped by day
async function hRiwayat(){const d=await api('/api/riwayat');const semua=SAYA.peran!=='editor';
 $('isi').innerHTML=`<h2>${t('Riwayat')}</h2><div class="card"><div class="row">${semua?`<select id="rEd"><option value="">${t('Semua editor')}</option>${SAYA.editors.filter(e=>e.id!=='MANAGER').map(e=>`<option value="${e.id}">${esc(e.label)}</option>`).join('')}</select>`:''}
  <select id="rSt"><option value="">${t('Semua status')}</option><option value="selesai">${t('Selesai')}</option><option value="gagal">${t('Gagal')}</option><option value="proses">${t('Diproses')}</option></select>
  <select id="rJn"><option value="">${t('Semua jenis')}</option><option value="SCRIPT">${t('Naskah')}</option><option value="VIDEO">${t('Video')}</option><option value="SEARCH">${t('Cari')}</option></select>
  <input id="rQ" placeholder="${t('Cari…')}" style="flex:1;min-width:180px"></div></div><div class="card" id="rList"></div>`;
 const draw=()=>{const ed=semua?$('rEd').value:'',st=$('rSt').value,jn=$('rJn').value,q=$('rQ').value.trim().toLowerCase();
  const rows=d.rows.filter(r=>(!ed||r.editor===ed)&&(!st||jenisStatus(r.status)===st)&&(!jn||r.jenis===jn)&&(!q||[r.kode,r.pesan,r.job].join(' ').toLowerCase().includes(q)));
  $('rList').innerHTML=tabelRiwayat(rows.slice(0,400),semua)};
 ['rSt','rJn','rQ',...(semua?['rEd']:[])].forEach(id=>$(id).addEventListener('input',draw));draw()}
// Naskah: list + one script with every language, titles, banners, description, notes
let NS=[];
async function hNaskah(){const d=await api('/api/naskah');NS=d.rows;const semua=SAYA.peran!=='editor';
 $('isi').innerHTML=`<h2>${t('Naskah')}</h2><div class="card"><div class="row"><input id="nQ" placeholder="${t('Cari…')}" style="flex:1;min-width:200px"><select id="nSel" style="flex:2;min-width:260px"></select></div></div><div id="nIsi"></div>`;
 const fill=()=>{const q=$('nQ').value.trim().toLowerCase();const list=NS.map((r,i)=>[r,i]).filter(([r])=>!q||[r.kode,r.video_id,r.judul_ko,r.publikasi_en,r.editor_label].join(' ').toLowerCase().includes(q));
  $('nSel').innerHTML=list.map(([r,i])=>`<option value="${i}">${esc(r.kode||r.video_id)} · ${esc(r.status)}${semua?' · '+esc(r.editor_label):''}</option>`).join('')||`<option value="">${t('Tidak ada data.')}</option>`;show()};
 const show=()=>{const r=NS[+$('nSel').value];if(!r){$('nIsi').innerHTML='';return}
  const langs=[['ko','naskah_ko','Korea'],['ja','naskah_ja','Jepang'],['en','naskah_en','Inggris'],['id','naskah_id','Indonesia']].filter(([,k])=>String(r[k]||'').trim());
  const blok=(judul,teks)=>String(teks||'').trim()?`<div style="margin-top:10px"><div class="m kecil">${t(judul)}</div><div class="txt">${esc(teks)}</div></div>`:'';
  $('nIsi').innerHTML=`<div class="card"><div class="row" style="justify-content:space-between"><b style="font-size:17px">${esc(r.kode||r.video_id)}</b>${badge(r.status)}</div>
   <div class="m kecil">${esc(r.editor_label)} · ${wib(r.waktu)} · <a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.url)}</a></div>
   <div class="tabs">${langs.map(([l,,n],i)=>`<button class="sm ${i?'':'on'}" data-nl="${l}">${t(n)}</button>`).join('')}</div><div class="txt" id="nTxt">${esc(langs[0]?r[langs[0][1]]:'')}</div>
   ${blok('Judul video',r.judul_ko)}${blok('Judul banner',r.banner_ko)}${blok('Deskripsi',r.deskripsi_ko)}${blok('Teks upload Indonesia',r.publikasi_id)}${blok('Teks upload Inggris',r.publikasi_en)}${blok('Hashtag',r.hashtag)}
   <details style="margin-top:10px"><summary class="m">${t('Catatan')}</summary><div class="txt">${esc(r.catatan)}</div></details></div>`;
  $('nIsi').querySelectorAll('[data-nl]').forEach(b=>b.addEventListener('click',()=>{$('nIsi').querySelectorAll('[data-nl]').forEach(x=>x.classList.toggle('on',x===b));
   const k=langs.find(([l])=>l===b.dataset.nl);$('nTxt').textContent=k?r[k[1]]:''}))};
 $('nQ').addEventListener('input',fill);$('nSel').addEventListener('change',show);fill()}
// Kandidat
async function hKandidat(){const d=await api('/api/kandidat');
 $('isi').innerHTML=`<h2>${t('Kandidat')}</h2><div class="card"><div class="row"><select id="kF"><option value="baru">${t('Baru (7 hari)')}</option><option value="">${t('Semua')}</option></select><input id="kQ" placeholder="${t('Cari…')}" style="flex:1;min-width:200px"></div></div><div class="card" id="kList"></div>`;
 const draw=()=>{const q=$('kQ').value.trim().toLowerCase(),baru=$('kF').value==='baru',batas=Date.now()-7*86400000;
  const rows=d.rows.filter(r=>(!baru||(wibDate(r.waktu)||0)>=batas)&&(!q||[r.judul,r.film,r.channel,r.video_id].join(' ').toLowerCase().includes(q))).slice(0,300);
  $('kList').innerHTML=rows.length?`<table><thead><tr><th>${t('Skor')}</th><th>${t('Views')}</th><th>${t('Judul')}</th><th>${t('Film')}</th><th>${t('Status')}</th></tr></thead><tbody>${rows.map(r=>`<tr>
   <td>${esc(r.skor)}</td><td>${esc(r.views)}</td><td><a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.judul)}</a><div class="m kecil">${esc(r.channel)} · ${esc(r.video_id)}</div></td>
   <td>${esc(r.film)} ${esc(r.tahun)}</td><td>${badge(r.status)}</td></tr>`).join('')}</tbody></table>`:`<div class="m">${t('Tidak ada data.')}</div>`};
 $('kQ').addEventListener('input',draw);$('kF').addEventListener('change',draw);draw()}
// Pengguna (admin): who has a password; one-time invitation links
async function hPengguna(){const d=await api('/api/pengguna');
 $('isi').innerHTML=`<h2>${t('Pengguna')}</h2><div class="card"><table><tbody>${d.pengguna.map(u=>`<tr><td><b>${esc(u.nama)}</b><div class="m kecil">ID: ${esc(u.login_id||'-')} · ${esc(t(u.peran==='admin'?'Admin':u.peran==='boss'?'Boss':'Editor'))}</div></td>
  <td>${u.siap?`<span class="b ok">${t('Siap')}</span>`:`<span class="b wr">${t('Belum mengatur password')}</span>`}</td><td><button class="sm" data-undang="${esc(u.user)}">${t('Buat tautan undangan')}</button></td></tr>`).join('')}</tbody></table></div><div id="uHasil"></div>`;
 $('isi').querySelectorAll('[data-undang]').forEach(b=>b.addEventListener('click',async()=>{try{const x=await api('/api/undang',{user:b.dataset.undang});
  $('uHasil').innerHTML=`<div class="card"><div>${t('Tautan undangan (berlaku')} ${x.berlaku_hari} ${t('hari, sekali pakai). Kirim ke orangnya:')}</div><div class="row" style="margin-top:6px"><input id="uLink" readonly value="${esc(x.tautan)}" style="flex:1"><button id="uSalin">${t('Salin')}</button></div></div>`;
  $('uSalin').addEventListener('click',()=>salin(x.tautan,$('uSalin')))}catch(e){$('uHasil').innerHTML=`<div class="card err">${esc(e.message)}</div>`}}))}
// ----- start -----
(async()=>{try{situs(localStorage.getItem('oltiweb_situs'))}catch(e){}terjemahHalaman();if(location.pathname.startsWith('/undangan/')){const tok=location.pathname.split('/undangan/')[1];
  try{const u=await api('/api/undangan?t='+encodeURIComponent(tok));if(u.ok){$('uNama').textContent=u.nama;$('uId').value=u.saran_id||'';$('uId').minLength=u.min_id;$('uPass').minLength=$('uPass2').minLength=u.min_password;
   tampil('undangan');$('uAturan').textContent=`${t('ID minimal')} ${u.min_id} ${t('karakter (huruf, angka, titik, garis bawah atau strip). Password minimal')} ${u.min_password} ${t('karakter. Jangan dibagikan ke siapa pun.')}`;return}}catch(e){}
  history.replaceState(null,'','/');tampil('masuk');$('mPesan').textContent='Tautan undangan tidak berlaku lagi. Minta tautan baru ke admin.';return}
 try{await mulai()}catch(e){tampilMasuk()}})();
