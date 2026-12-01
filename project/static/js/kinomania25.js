document.addEventListener('DOMContentLoaded',()=>{
 const hero=document.querySelector('.km17-hero');if(!hero)return;
 const title=document.getElementById('km25-hero-title'),description=document.getElementById('km25-hero-description');
 const buy=document.getElementById('km25-hero-buy');
 document.querySelectorAll('.km25-feature-film').forEach(button=>button.addEventListener('click',()=>{
   const d=button.dataset;title.textContent=d.title||'Film';description.textContent=d.description||'Poznaj film i sprawdź dostępne seanse.';
   if(buy)buy.href=d.booking||buy.href;
   const trailer=document.getElementById('km25-hero-trailer');
   const detail=document.getElementById('km25-hero-detail');
   if(trailer){trailer.dataset.trailer=/^[A-Za-z0-9_-]{11}$/.test(d.trailer||'')?d.trailer:'';trailer.hidden=!trailer.dataset.trailer;}
   if(detail){detail.href=d.detail||detail.href;detail.hidden=!!trailer?.dataset.trailer;}
   const extraDetail=document.getElementById('km26-hero-detail');if(extraDetail)extraDetail.href=d.detail||extraDetail.href;
   if(d.backdrop){const safe=d.backdrop.replace(/[\"'()\\]/g,'');hero.style.setProperty('--poster',`url("${safe}")`);}
   window.dispatchEvent(new CustomEvent('km25:filmchange',{detail:{key:d.trailer||''}}));
   document.querySelectorAll('.km25-feature-film').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
   hero.scrollIntoView({behavior:'smooth',block:'start'});
 }));
});
