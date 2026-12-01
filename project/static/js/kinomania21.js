/* KinoMania 22: cover-scale YouTube iframe to the actual hero dimensions. */
(()=>{
 const bg=document.querySelector('.km20-video-background');
 const hero=bg?.closest('.km17-hero');
 if(!bg||!hero)return;
 let frame=0;
 const fit=()=>{
  const iframe=bg.querySelector('iframe');if(!iframe)return;
  const w=bg.clientWidth,h=bg.clientHeight;if(w<1||h<1)return;
  // 16:9 cover: scale by whichever dimension requires more space.
  // A small overscan compensates for subpixel edges without excessive cropping.
  const scale=Math.max(w/16,h/9)*1.025;
  iframe.style.setProperty('width',(16*scale)+'px','important');
  iframe.style.setProperty('height',(9*scale)+'px','important');
  iframe.style.setProperty('left','50%','important');
  iframe.style.setProperty('top','50%','important');
  iframe.style.setProperty('transform','translate(-50%,-50%)','important');
 };
 const schedule=()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(fit)};
 new MutationObserver(schedule).observe(bg,{childList:true,subtree:true});
 if('ResizeObserver' in window)new ResizeObserver(schedule).observe(hero);
 window.addEventListener('resize',schedule,{passive:true});
 schedule();
})();
