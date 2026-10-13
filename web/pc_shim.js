// Runs first inside a PC's own OLTI app page (/pc/<editor>/): its calls go to that PC through the website, links open
// in this browser, actions that need someone in front of that PC say so, and the website's language/theme are used.
(function(){
 const pc=document.currentScript.dataset.pc, base='/pc/'+pc, lokal=document.currentScript.dataset.lokal==='1';
 // the app shows website-only parts (Unggah bahan) under html[data-web]; data-lokal = this browser runs on that PC
 document.documentElement.dataset.web='1';if(lokal)document.documentElement.dataset.lokal='1';
 const DI_PC=['/api/open','/api/putar','/api/capcut','/api/typecast','/api/hubungkan','/api/shortcut'];   // open on that PC's screen
 try{const l=localStorage.getItem('oltiweb_bahasa');if(l)localStorage.setItem('olti_bahasa',l);
  const t=localStorage.getItem('oltiweb_tema');if(t)localStorage.setItem('olti_tema',t==='light'?'terang':'gelap')}catch(e){}
 const LOKAL=['/api/open','/api/capcut','/api/typecast','/api/hubungkan','/api/shortcut','/api/unggah','/api/agent','/api/pertama'];
 const PART=8*1024*1024;
 async function unggah(url,file){
  const q=new URLSearchParams(url.split('?')[1]||'');let at=0,last=null;
  while(at<file.size||at===0){
   const part=file.slice(at,Math.min(file.size,at+PART));
   const u=base+'/api/unggah-bagian?'+new URLSearchParams({videoId:q.get('videoId')||'',nama:q.get('nama')||'',mulai:at,total:file.size});
   last=await asli(u,{method:'POST',headers:{'X-OLTI':'1','Content-Type':'application/octet-stream'},body:part,credentials:'same-origin'});
   if(!last.ok)return last;at+=part.size;if(!part.size)break}
  return last}
 const jawab=(obj,status)=>Promise.resolve(new Response(JSON.stringify(obj),{status:status||200,headers:{'Content-Type':'application/json'}}));
 const asli=window.fetch.bind(window);
 window.fetch=function(url,opt){
  opt=opt||{};
  if(typeof url!=='string'||!url.startsWith('/api/'))return asli(url,opt);
  const path=url.split('?')[0],post=(opt.method||'GET').toUpperCase()==='POST';
  if(post&&path==='/api/buka-link'){   // a link opens here, in this browser, not on that PC
   try{const b=JSON.parse(opt.body||'{}');if(/^https?:\/\//i.test(b.url||''))window.open(b.url,'_blank','noopener')}catch(e){}
   return jawab({ok:true,browser:'browser ini'})}
  if(post&&lokal&&DI_PC.includes(path))return kirim(url,opt);   // on that PC itself: like the app window
  if(post&&path==='/api/putar'){   // the finished video plays in this browser, sent from that PC in parts
   try{const b=JSON.parse(opt.body||'{}');window.open('/static/putar.html#'+encodeURIComponent(JSON.stringify({pc:pc,path:b.path||''})),'_blank','noopener')}catch(e){}
   return jawab({ok:true})}
  if(post&&path==='/api/unggah'&&opt.body&&typeof opt.body.slice==='function'&&typeof opt.body.size==='number')return unggah(url,opt.body);   // a file goes to that PC in 8 MB parts
  if(post&&LOKAL.includes(path))return jawab({ok:false,error:'Ini hanya bisa dilakukan langsung di PC editor itu.'},400);
  return kirim(url,opt)};
 function kirim(url,opt){
  const h=new Headers(opt.headers||{});h.delete('X-OLTI-Token');h.set('X-OLTI','1');
  return asli(base+url,Object.assign({},opt,{headers:h,credentials:'same-origin'})).then(r=>{
   if(r.status===401)try{window.top.postMessage({olti:'keluar'},location.origin)}catch(e){}
   return r})}
 // tell the website frame which page is shown (it remembers it per PC)
 window.addEventListener('hashchange',()=>{try{window.top.postMessage({olti:'halaman',pc:pc,hash:location.hash},location.origin)}catch(e){}});
})();
