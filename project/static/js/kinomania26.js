/* KinoMania 26 — accessible hero film navigation, no timer or forced autoplay. */
document.addEventListener('DOMContentLoaded',()=>{
 const cards=[...document.querySelectorAll('.km25-feature-film')];
 const counter=document.getElementById('km26-counter');
 const prev=document.getElementById('km26-prev'),next=document.getElementById('km26-next');
 if(!cards.length){if(prev)prev.disabled=true;if(next)next.disabled=true;return;}
 let selected=-1;
 const update=()=>{if(counter)counter.textContent=String(Math.max(1,selected+1)).padStart(2,'0')+' / '+String(cards.length).padStart(2,'0');};
 const choose=(index)=>{selected=(index+cards.length)%cards.length;cards[selected].click();update();};
 cards.forEach((button,index)=>button.addEventListener('click',()=>{selected=index;update();}));
 prev?.addEventListener('click',()=>choose(selected<0?cards.length-1:selected-1));
 next?.addEventListener('click',()=>choose(selected+1));
 document.querySelector('.km26-showcase-controls')?.addEventListener('keydown',event=>{
  if(event.key==='ArrowLeft'||event.key==='ArrowRight'){event.preventDefault();choose(selected+(event.key==='ArrowLeft'?-1:1));}
 });
 update();
});
