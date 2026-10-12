// Runs first inside a PC's own OLTI app page (/pc/<editor>/): its calls go to that PC through the website, links open
// in this browser, actions that need someone in front of that PC say so, and the website's language/theme are used.
(function(){
 const pc=document.currentScript.dataset.pc, base='/pc/'+pc;
 try{const l=localStorage.getItem('oltiweb_bahasa');if(l)localStorage.setItem('olti_bahasa',l);
  const t=localStorage.getItem('oltiweb_tema');if(t)localStorage.setItem('olti_tema',t==='light'?'terang':'gelap')}catch(e){}
 const LOKAL=['/api/open','/api/capcut','/api/typecast','/api/hubungkan','/api/shortcut','/api/unggah','/api/agent','/api/pertama'];
 const jawab=(obj,status)=>Promise.resolve(new Response(JSON.stringify(obj),{status:status||200,headers:{'Content-Type':'application/json'}}));
 const asli=window.fetch.bind(window);
 window.fetch=function(url,opt){
  opt=opt||{};
  if(typeof url!=='string'||!url.startsWith('/api/'))return asli(url,opt);
  const path=url.split('?')[0],post=(opt.method||'GET').toUpperCase()==='POST';
  if(post&&path==='/api/buka-link'){   // a link opens here, in this browser, not on that PC
   try{const b=JSON.parse(opt.body||'{}');if(/^https?:\/\//i.test(b.url||''))window.open(b.url,'_blank','noopener')}catch(e){}
   return jawab({ok:true,browser:'browser ini'})}
  if(post&&path==='/api/putar'){   // the finished video plays in this browser, sent from that PC in parts
   try{const b=JSON.parse(opt.body||'{}');window.open('/static/putar.html#'+encodeURIComponent(JSON.stringify({pc:pc,path:b.path||''})),'_blank','noopener')}catch(e){}
   return jawab({ok:true})}
  if(post&&LOKAL.includes(path))return jawab({ok:false,error:'Ini hanya bisa dilakukan langsung di PC editor itu.'},400);
  const h=new Headers(opt.headers||{});h.delete('X-OLTI-Token');h.set('X-OLTI','1');
  return asli(base+url,Object.assign({},opt,{headers:h,credentials:'same-origin'})).then(r=>{
   if(r.status===401)try{window.top.postMessage({olti:'keluar'},location.origin)}catch(e){}
   return r})};
 // tell the website frame which page is shown (it remembers it per PC)
 window.addEventListener('hashchange',()=>{try{window.top.postMessage({olti:'halaman',pc:pc,hash:location.hash},location.origin)}catch(e){}});
})();
