/* Muted background playback. YouTube restrictions can prevent autoplay. */
(()=>{
  const bg=document.querySelector('.km19-video-background');
  if(!bg)return;
  const key=(bg.dataset.videoKey||'').trim();
  if(!/^[a-zA-Z0-9_-]{11}$/.test(key))return;
  if(window.matchMedia('(max-width: 767px), (prefers-reduced-motion: reduce)').matches)return;
  const mount=bg.querySelector('.km19-video-mount');
  if(!mount)return;
  const url=new URL('https://www.youtube.com/embed/'+encodeURIComponent(key));
  const params={autoplay:'1',mute:'1',playsinline:'1',controls:'0',rel:'0',modestbranding:'1',disablekb:'1',fs:'0',enablejsapi:'1',origin:location.origin};
  Object.entries(params).forEach(([k,v])=>url.searchParams.set(k,v));
  const iframe=document.createElement('iframe');
  iframe.title='Wyciszony zwiastun w tle';
  iframe.tabIndex=-1;
  iframe.setAttribute('aria-hidden','true');
  iframe.allow='autoplay; encrypted-media; picture-in-picture';
  iframe.referrerPolicy='strict-origin-when-cross-origin';
  iframe.src=url.toString();
  mount.appendChild(iframe);
  let active=false;
  const messageHandler=(event)=>{
    if(event.origin!=='https://www.youtube.com'&&event.origin!=='https://www.youtube-nocookie.com')return;
    if(event.source!==iframe.contentWindow)return;
    let data;try{data=typeof event.data==='string'?JSON.parse(event.data):event.data}catch{return}
    if(!data||data.event!=='onStateChange')return;
    if(data.info===1){active=true;bg.classList.add('km19-playing')}
    if(data.info===0||data.info===5||data.info===-1){if(active&&data.info===0){bg.classList.remove('km19-playing');iframe.remove();active=false}}
  };
  window.addEventListener('message',messageHandler);
  iframe.addEventListener('load',()=>{
    try{iframe.contentWindow.postMessage(JSON.stringify({event:'listening',id:1,channel:'widget'}),'https://www.youtube.com')}catch(e){}
  });
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden)bg.classList.remove('km19-playing');
    else if(active)bg.classList.add('km19-playing');
  });
})();
