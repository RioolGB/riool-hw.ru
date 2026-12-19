(function(){
  var u=new URL(location.href), explicit=u.searchParams.get('lang'), key='riool-language';
  function read(){try{var c=document.cookie.split('; ').find(function(v){return v.indexOf(key+'=')===0});return (c&&c.split('=')[1])||localStorage.getItem(key)}catch(e){return null}}
  function save(v){try{localStorage.setItem(key,v)}catch(e){};try{var domain=/(^|\.)riool-hw\.ru$/.test(location.hostname)?'; Domain=.riool-hw.ru; Secure':'';document.cookie=key+'='+v+'; Path=/; Max-Age=31536000; SameSite=Lax'+domain}catch(e){}}
  var current=document.documentElement.lang;
  var preferred=read();
  var requested=(explicit==='ru'||explicit==='en')?explicit:null;
  if(requested) save(requested);
  var chosen=requested||(current==='en'?'en':(preferred||(/^ru(?:-|$)/i.test(navigator.language||'')?'ru':'en')));
  if(chosen!=='en'&&chosen!=='ru') chosen=current;
  u.searchParams.delete('lang');
  if(chosen!==current){
    var target=document.currentScript.dataset[chosen+'Path'];
    if(target){var dest=new URL(target,location.href);dest.search=u.search;dest.hash=u.hash;window.rioolLanguageRedirecting=true;location.replace(dest.href);return;}
  } else if(requested) history.replaceState(null,'',u.href);
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('[data-language]');
    if(a){var dest=new URL(a.href);dest.search=location.search;dest.searchParams.set('lang',a.dataset.language);dest.hash=location.hash;a.href=dest.href;save(a.dataset.language);}
  },true);
})();
