/* KinoMania 18: trailer modal with explicit referrer and reliable YouTube fallback. */
(()=>{
  const dialog=document.getElementById('km-trailer-dialog');
  const container=document.getElementById('km-trailer-frame');
  if(!dialog||!container)return;
  function close(){if(dialog.open)dialog.close();container.replaceChildren();}
  document.addEventListener('click',event=>{
    const trigger=event.target.closest('[data-trailer]');
    if(trigger){
      const key=(trigger.dataset.trailer||'').trim();
      if(!/^[A-Za-z0-9_-]{11}$/.test(key))return;
      container.replaceChildren();
      const notice=document.createElement('p');
      notice.className='km18-trailer-help';
      notice.textContent='Jeśli YouTube blokuje odtwarzanie w oknie, otwórz zwiastun bezpośrednio w YouTube.';
      const link=document.createElement('a');
      link.className='km18-youtube-link';
      link.href='https://www.youtube.com/watch?v='+encodeURIComponent(key);
      link.target='_blank';link.rel='noopener noreferrer';
      link.textContent='Otwórz zwiastun na YouTube ↗';
      const frame=document.createElement('iframe');
      const url=new URL('https://www.youtube.com/embed/'+encodeURIComponent(key));
      url.searchParams.set('autoplay','1');url.searchParams.set('rel','0');url.searchParams.set('playsinline','1');
      if(location.protocol==='http:'||location.protocol==='https:')url.searchParams.set('origin',location.origin);
      frame.src=url.toString();frame.title='Zwiastun filmu';frame.allow='accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; web-share';
      frame.referrerPolicy='strict-origin-when-cross-origin';frame.allowFullscreen=true;
      const player=document.createElement('div');player.className='km18-player';player.append(frame);
      container.append(player,notice,link);
      if(!dialog.open)dialog.showModal();
      return;
    }
    if(event.target.id==='km-trailer-close')close();
  });
  dialog.addEventListener('close',()=>container.replaceChildren());
  dialog.addEventListener('click',event=>{if(event.target===dialog)close()});
})();
