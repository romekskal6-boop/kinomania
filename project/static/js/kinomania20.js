/* KinoMania 20 — background YouTube IFrame API, muted autoplay with poster fallback. */
(()=>{
  const bg=document.querySelector('.km20-video-background');
  if(!bg)return;
  let key=(bg.dataset.videoKey||'').trim();
  if(window.matchMedia('(max-width: 767px), (prefers-reduced-motion: reduce)').matches)return;
  const mount=bg.querySelector('.km20-video-mount');
  if(!mount)return;
  let player=null,started=false,finished=false;
  const cleanup=()=>{bg.classList.remove('km20-playing');finished=true;try{player?.destroy()}catch(e){};player=null;mount.replaceChildren();};
  const create=()=>{
    if(finished||!window.YT?.Player||!/^[A-Za-z0-9_-]{11}$/.test(key))return;
    player=new YT.Player(mount,{
      videoId:key,
      width:'1920',height:'1080',
      playerVars:{autoplay:1,mute:1,controls:0,playsinline:1,rel:0,disablekb:1,fs:0,iv_load_policy:3,origin:location.origin},
      events:{
        onReady:e=>{try{e.target.mute();e.target.playVideo()}catch(err){}},
        onStateChange:e=>{
          if(e.data===YT.PlayerState.PLAYING){started=true;bg.classList.add('km20-playing')}
          if(e.data===YT.PlayerState.ENDED)cleanup();
          if(e.data===YT.PlayerState.PAUSED)bg.classList.remove('km20-playing');
        },
        onError:()=>cleanup()
      }
    });
  };
  // The poster remains visible if playback is blocked or the API cannot load.
  const prior=window.onYouTubeIframeAPIReady;
  window.onYouTubeIframeAPIReady=()=>{if(typeof prior==='function')prior();create()};
  if(window.YT?.Player)create();
  else if(!document.querySelector('script[data-km20-yt-api]')){
    const script=document.createElement('script');script.src='https://www.youtube.com/iframe_api';script.async=true;script.dataset.km20YtApi='1';document.head.appendChild(script);
  }
  window.addEventListener('km25:filmchange',event=>{
    const next=(event.detail?.key||'').trim();
    cleanup();key=next;started=false;finished=false;
    if(/^[A-Za-z0-9_-]{11}$/.test(key))create();
  });
  document.addEventListener('visibilitychange',()=>{
    if(!player||finished)return;
    try{if(document.hidden){player.pauseVideo();bg.classList.remove('km20-playing')}
    else{player.mute();player.playVideo()}}catch(e){}
  });
  // Do not leave an invisible iframe running indefinitely when autoplay is denied.
  setTimeout(()=>{if(!started&&player){try{player.pauseVideo()}catch(e){}}},12000);
})();
