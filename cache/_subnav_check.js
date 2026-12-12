
(function(){
  function apply(bar,key){
    var panel=bar.closest('.nxt-panel')||document.body;
    bar.querySelectorAll('button[data-sub]').forEach(function(b){
      b.classList.toggle('on',b.getAttribute('data-sub')===key);});
    panel.querySelectorAll('.nx-pane').forEach(function(p){
      p.classList.toggle('on',p.getAttribute('data-sub')===key);});
  }
  function boot(){
    document.querySelectorAll('.nx-sub').forEach(function(bar){
      if(bar.dataset.nxBound) return;              /* 兩個 panel = 兩段 script，只綁一次 */
      bar.dataset.nxBound='1';
      bar.addEventListener('click',function(e){
        var b=e.target.closest?e.target.closest('button[data-sub]'):null;
        if(!b) return;
        apply(bar,b.getAttribute('data-sub'));
        var panel=bar.closest('.nxt-panel');
        if(panel){
          var y=panel.getBoundingClientRect().top+window.scrollY-8;
          window.scrollTo({top:(y<0?0:y),behavior:'smooth'});
        }
      });
      var cur=bar.querySelector('button[data-sub].on')||bar.querySelector('button[data-sub]');
      if(cur) apply(bar,cur.getAttribute('data-sub'));
    });
  }
  /* ★ inline script 喺 bar 之前執行 → 一定要等 DOMContentLoaded，否則綁唔到後面的 bar */
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',boot);
  else boot();
})();
