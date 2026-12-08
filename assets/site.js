/* CM Gestión — scripts communs (menu, croquis animé, carrousel, titres, onglets tarifs) */
(function(){
  /* Menu mobile */
  var mb=document.querySelector('.menu-btn'), mn=document.getElementById('mobile-nav');
  if(mb&&mn) mb.addEventListener('click',function(){mn.hidden=!mn.hidden;mb.setAttribute('aria-expanded',String(!mn.hidden));});

  /* Croquis animé (code d'origine, voir sketch.js) */
  var pv=document.getElementById('cm-villa-preview');
  if(pv&&window.cmHeroMarkup){pv.innerHTML=cmHeroMarkup(pv.getAttribute('data-service-scene'));try{cmInitHero(pv);}catch(e){console.error(e);}}

  /* Titres de section : glissement à l'entrée dans l'écran */
  if('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches){
    var io=new IntersectionObserver(function(en){en.forEach(function(x){if(x.isIntersecting){x.target.classList.add('is-in');io.unobserve(x.target);}})},{threshold:.15});
    document.querySelectorAll('main section:not(.hero):not(.page-hero) h2:not([data-static-title])').forEach(function(e){
      if(e.getBoundingClientRect().top<innerHeight) return;
      e.classList.add('title-enter');io.observe(e);
    });
  }

  /* Tarifs : ouvrir l'onglet demandé par l'adresse (#achat, #exploitation, #sinistre-reception) */
  function openTab(){var k=location.hash.slice(1),i=document.getElementById('tarif-'+k);if(i){i.checked=true;}}
  if(document.getElementById('tarif-achat')){openTab();window.addEventListener('hashchange',openTab);}

  /* Carrousel des six familles */
  var track=document.getElementById('audit-family-track');
  if(track){
    var btnPause=document.querySelector('[data-carousel=pause]'), prev=document.querySelector('[data-carousel=prev]'), next=document.querySelector('[data-carousel=next]');
    Array.prototype.slice.call(track.children).forEach(function(c){var d=c.cloneNode(true);d.setAttribute('tabindex','-1');d.setAttribute('aria-hidden','true');track.appendChild(d);});
    var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches, userPaused=reduce, hover=false, inView=false, timer=null, originals=track.children.length/2;
    var step=function(){var a=track.querySelector('a');return a? a.getBoundingClientRect().width+parseFloat(getComputedStyle(track).columnGap||22):300;};
    var loopWidth=function(){return step()*originals;};
    var wrap=function(){var w=loopWidth(); if(w && track.scrollLeft>=w-2) track.scrollLeft-=w;};
    var go=function(dir){ if(dir<0 && track.scrollLeft<step()/2){track.scrollLeft+=loopWidth();} track.scrollBy({left:dir*step(),behavior:reduce?'auto':'smooth'}); };
    var st=null; track.addEventListener('scroll',function(){clearTimeout(st);st=setTimeout(wrap,140);},{passive:true});
    if('IntersectionObserver' in window){new IntersectionObserver(function(e){inView=e[0].isIntersecting},{threshold:.3}).observe(track);} else inView=true;
    var tick=function(){ if(!userPaused && !hover && !document.hidden && inView) go(1); };
    var start=function(){clearInterval(timer); timer=setInterval(tick,3800);};
    start();
    var syncBtn=function(){var L=document.documentElement.lang,lb={fr:['Relancer le carrousel','Mettre en pause le carrousel'],en:['Resume the carousel','Pause the carousel'],es:['Reanudar el carrusel','Pausar el carrusel']}[L]||['Relancer le carrousel','Mettre en pause le carrousel'];btnPause.setAttribute('aria-label',userPaused?lb[0]:lb[1]);btnPause.querySelector('.i-pause').hidden=userPaused;btnPause.querySelector('.i-play').hidden=!userPaused;};
    syncBtn();
    btnPause.addEventListener('click',function(){userPaused=!userPaused;syncBtn();});
    prev.addEventListener('click',function(){go(-1);start();});
    next.addEventListener('click',function(){go(1);start();});
    track.addEventListener('mouseenter',function(){hover=true});
    track.addEventListener('mouseleave',function(){hover=false});
    track.addEventListener('focusin',function(){hover=true});
    track.addEventListener('focusout',function(){hover=false});
    var tt=null;
    track.addEventListener('touchstart',function(){hover=true;clearTimeout(tt)},{passive:true});
    track.addEventListener('touchend',function(){tt=setTimeout(function(){hover=false},4000)},{passive:true});
    track.addEventListener('keydown',function(e){if(e.key==='ArrowRight'){e.preventDefault();go(1);start();}if(e.key==='ArrowLeft'){e.preventDefault();go(-1);start();}});
    if(matchMedia('(hover:hover) and (pointer:fine)').matches){
      var down=false,sx=0,sl=0,moved=false;
      track.addEventListener('pointerdown',function(e){if(e.button!==0)return;down=true;moved=false;sx=e.clientX;sl=track.scrollLeft;});
      window.addEventListener('pointermove',function(e){if(!down)return;var dx=e.clientX-sx;if(Math.abs(dx)>4){moved=true;track.classList.add('is-dragging');}track.scrollLeft=sl-dx;});
      window.addEventListener('pointerup',function(){if(!down)return;down=false;track.classList.remove('is-dragging');if(moved){var s=step();track.scrollTo({left:Math.round(track.scrollLeft/s)*s,behavior:'smooth'});}});
      track.addEventListener('click',function(e){if(moved){e.preventDefault();e.stopPropagation();moved=false;}},true);
    }
  }
})();

(function(){var c=document.querySelector('.about__closing');if(!c||!('IntersectionObserver' in window))return;c.setAttribute('data-wait','');var io=new IntersectionObserver(function(e){if(e[0].isIntersecting){c.removeAttribute('data-wait');io.disconnect();}},{threshold:.4});io.observe(c);})();
