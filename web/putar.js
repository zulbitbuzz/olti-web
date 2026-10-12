// A finished video from a PC, played in this browser: the PC sends it in 4 MB parts (HTTP Range) through the website.
// "Unduh video" fetches every part and saves the whole file here.
(function(){
 let d={};try{d=JSON.parse(decodeURIComponent(location.hash.slice(1)))}catch(e){}
 const $=id=>document.getElementById(id);
 if(!/^(MANAGER|EDITOR_[1-5])$/.test(d.pc||'')||!d.path){$('pesan').textContent='Video tidak dikenal.';$('unduh').disabled=true;return}
 const src='/pc/'+d.pc+'/api/video?path='+encodeURIComponent(d.path), nama=String(d.path).split(/[\\/]/).pop();
 $('v').src=src;$('nama').textContent=String(d.path);let situs='';try{situs=localStorage.getItem('oltiweb_situs')||''}catch(e){}document.title=nama+(situs?' · '+situs:'');
 try{const t=localStorage.getItem('oltiweb_tema');if(t)document.documentElement.dataset.theme=t}catch(e){}
 $('v').addEventListener('error',()=>{$('pesan').textContent='Video belum bisa diputar (PC mati atau video tidak ada).'});
 $('unduh').addEventListener('click',async()=>{
  const b=$('unduh');b.disabled=true;const parts=[];let at=0,size=null;
  try{
   while(size===null||at<size){
    const r=await fetch(src,{headers:{Range:'bytes='+at+'-'},credentials:'same-origin'});
    if(r.status!==206)throw new Error('PC menjawab '+r.status);
    const m=/\/(\d+)$/.exec(r.headers.get('Content-Range')||'');if(m)size=+m[1];
    const buf=await r.arrayBuffer();if(!buf.byteLength)break;parts.push(buf);at+=buf.byteLength;
    $('pesan').textContent='Mengunduh… '+Math.round(at/1048576)+' / '+Math.round((size||at)/1048576)+' MB'}
   const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(parts,{type:'video/mp4'}));a.download=nama;document.body.appendChild(a);a.click();
   setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},5000);$('pesan').textContent='Selesai: '+nama}
  catch(e){$('pesan').textContent='Gagal mengunduh: '+e.message}finally{b.disabled=false}});
})();
