(() => {
  const cards=[...document.querySelectorAll('.voice-option-card')];
  const status=document.getElementById('previewStatus');
  const form=document.querySelector('form[action="/start"]');
  let player, generation=0;
  function quiet() {
    generation++;
    if(player) {player.pause(); URL.revokeObjectURL(player.src); player=null;}
    cards.forEach(c=>c.querySelector('button').textContent='▶ Preview');
    status.textContent='';
  }
  cards.forEach(card=>{
    const input=card.querySelector('input'), btn=card.querySelector('button');
    card.onclick=async e=>{
      if(e.target===btn && btn.textContent==='■ Stop') {quiet();return;}
      quiet();
      input.checked=true;
      cards.forEach(c=>c.classList.toggle('selected',c===card));
      if(e.target!==btn) return;
      const serial=generation;
      btn.textContent='■ Stop';
      const fd=new FormData(form);
      fd.set('kind','sample');
      try {
        status.textContent='Loading voice…';
        const r=await fetch('/api/speech',{method:'POST',body:fd});
        if(!r.ok) throw Error();
        const audio=await r.blob();
        if(generation!==serial) return;
        player=new Audio(URL.createObjectURL(audio));
        player.onended=()=>{if(generation===serial) quiet();};
        status.textContent='';
        await player.play();
      } catch {
        if(generation===serial){quiet();status.textContent='Preview unavailable. You can still select a voice.';}
      }
    };
    input.onchange=()=>cards.forEach(c=>c.classList.toggle('selected',c.querySelector('input').checked));
  });
  window.addEventListener('pagehide',quiet);
})();
