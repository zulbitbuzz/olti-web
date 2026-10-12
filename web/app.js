// Bitbuzz OLTI website (2026-10-12): sign in, categories (OLTI first; more later), each PC's own OLTI app (Aplikasi PC),
// the server summary pages (Dasbor, Riwayat, Naskah, Kandidat) and Pengguna.
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(path,body){const r=await fetch(path,{method:body?'POST':'GET',headers:Object.assign({'X-OLTI':'1'},body?{'Content-Type':'application/json'}:{}),body:body?JSON.stringify(body):undefined,credentials:'same-origin'});
 let j={};try{j=await r.json()}catch(e){}if(r.status===401&&!path.startsWith('/api/masuk')){tampilMasuk();throw new Error(j.error||'Silakan masuk dulu.')}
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
document.querySelectorAll('[data-lang]').forEach(b=>b.addEventListener('click',()=>{LANG=b.dataset.lang;try{localStorage.setItem('oltiweb_bahasa',LANG)}catch(e){}terjemahHalaman();if(SAYA)buka(HAL)}));
function tema(x){document.documentElement.dataset.theme=x;$('tema').textContent=x==='light'?'🌙':'☀';try{localStorage.setItem('oltiweb_tema',x)}catch(e){}}
$('tema').addEventListener('click',()=>{tema(document.documentElement.dataset.theme==='light'?'dark':'light');if(HAL==='aplikasi')buka(HAL)});
try{tema(localStorage.getItem('oltiweb_tema')||'dark')}catch(e){tema('dark')}
// ----- pages -----
let HAL='',TIMER=null;
// Categories: each is a group of pages; a new category (e.g. another kind of content) is one more entry here plus its pages.
const KATEGORI=()=>[
 {nama:'OLTI · Rekap film',hal:[['aplikasi',SAYA.peran==='editor'?'Aplikasi saya':'Aplikasi PC','🖥'],...(SAYA.peran!=='editor'?[['dasbor','Dasbor','📊']]:[]),
  ['riwayat','Riwayat','🕘'],['naskah','Naskah','📝'],['kandidat','Kandidat','🎯']]},
 ...(SAYA.peran==='admin'?[{nama:'Website',hal:[['pengguna','Pengguna','👥']]}]:[])];
const HALAMAN=()=>KATEGORI().flatMap(k=>k.hal);
function nav(){$('nav').innerHTML=KATEGORI().map(k=>`<div class="kat">${esc(t(k.nama))}</div>`+k.hal.map(([h,n,i])=>`<button data-hal="${h}" class="${h===HAL?'on':''}" title="${esc(t(n))}"><span class="ik">${i}</span><span class="nm">${esc(t(n))}</span></button>`).join('')).join('');
 $('nav').querySelectorAll('[data-hal]').forEach(b=>b.addEventListener('click',()=>buka(b.dataset.hal)))}
function ciut(x){$('app').classList.toggle('ciut',x)}
$('ciut').addEventListener('click',()=>ciut(!$('app').classList.contains('ciut')));
async function buka(h){HAL=h;nav();clearInterval(TIMER);try{sessionStorage.setItem('oltiweb_hal',h)}catch(e){}
 $('isi').classList.toggle('penuh',h==='aplikasi');ciut(h==='aplikasi');
 $('isi').innerHTML=`<div class="m">${t('Sedang memuat…')}</div>`;
 try{await ({aplikasi:hAplikasi,dasbor:hDasbor,riwayat:hRiwayat,naskah:hNaskah,kandidat:hKandidat,pengguna:hPengguna}[h])()}catch(e){$('isi').innerHTML=`<div class="card err">${esc(e.message)}</div>`}}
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
 const ikat=()=>$('pcList').querySelectorAll('[data-pc]').forEach(b=>b.addEventListener('click',()=>{PCSEL=b.dataset.pc;try{sessionStorage.setItem('oltiweb_pc',PCSEL)}catch(e){}hAplikasi()}));ikat();
 TIMER=setInterval(async()=>{try{const x=await api('/api/pc');if(HAL!=='aplikasi')return;pcs.splice(0,pcs.length,...x.pc);$('pcList').innerHTML=bar();ikat()}catch(e){}},15000)}
function situs(n){if(!n)return;document.title=n;document.querySelectorAll('.situs').forEach(x=>x.textContent=n);try{localStorage.setItem('oltiweb_situs',n)}catch(e){}}
async function mulai(){const s=await api('/api/saya');situs(s.situs);if(!s.masuk)return tampilMasuk();SAYA=s.saya;
 $('sNama').textContent=SAYA.nama;$('sPeran').textContent=t(SAYA.peran==='admin'?'Admin':SAYA.peran==='boss'?'Boss':'Editor')+(SAYA.peran==='editor'?' · '+SAYA.label:'');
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
  $('uSalin').addEventListener('click',()=>{navigator.clipboard.writeText(x.tautan);$('uSalin').textContent=t('Tersalin')})}catch(e){$('uHasil').innerHTML=`<div class="card err">${esc(e.message)}</div>`}}))}
// ----- start -----
(async()=>{try{situs(localStorage.getItem('oltiweb_situs'))}catch(e){}terjemahHalaman();if(location.pathname.startsWith('/undangan/')){const tok=location.pathname.split('/undangan/')[1];
  try{const u=await api('/api/undangan?t='+encodeURIComponent(tok));if(u.ok){$('uNama').textContent=u.nama;$('uId').value=u.saran_id||'';$('uId').minLength=u.min_id;$('uPass').minLength=$('uPass2').minLength=u.min_password;
   tampil('undangan');$('uAturan').textContent=`${t('ID minimal')} ${u.min_id} ${t('karakter (huruf, angka, titik, garis bawah atau strip). Password minimal')} ${u.min_password} ${t('karakter. Jangan dibagikan ke siapa pun.')}`;return}}catch(e){}
  history.replaceState(null,'','/');tampil('masuk');$('mPesan').textContent='Tautan undangan tidak berlaku lagi. Minta tautan baru ke admin.';return}
 try{await mulai()}catch(e){tampilMasuk()}})();
