(function(){
 var n=1, cur=n-1;
 function pane(i){ return document.querySelector('.lm-pane[data-i="'+i+'"]'); }
 function applyFilter(i, z){
   var box=pane(i); if(!box) return;
   box.querySelectorAll('circle').forEach(function(c){
     c.style.opacity = (c.getAttribute('data-z')===z) ? 1 : 0.07;
   });
   box.querySelectorAll('text[data-lab]').forEach(function(t){
     t.style.opacity = (t.getAttribute('data-lab')===z) ? 1 : 0;
   });
 }
 function show(i){
   cur=Math.max(0,Math.min(n-1,i));
   document.querySelectorAll('.lm-pane').forEach(function(p){
     p.style.display=(+p.dataset.i===cur)?'block':'none';
   });
   document.getElementById('lmDate').textContent=document.querySelector('.lm-pane[data-i="'+cur+'"] .lm2-sub').textContent.split(' · ')[0];
   document.getElementById('lmPrev').disabled=(cur===0);
   document.getElementById('lmNext').disabled=(cur===n-1);
   var on=document.querySelector('.lm-chip.on');
   applyFilter(cur, on ? on.dataset.z : 'action');
 }
 document.querySelectorAll('.lm-chip').forEach(function(btn){
   btn.addEventListener('click',function(){
     document.querySelectorAll('.lm-chip').forEach(function(b){b.classList.remove('on');});
     btn.classList.add('on');
     applyFilter(cur, btn.dataset.z);
   });
 });
 document.getElementById('lmPrev').addEventListener('click',function(){show(cur-1);});
 document.getElementById('lmNext').addEventListener('click',function(){show(cur+1);});
 // 預設：Actionable
 document.querySelector('.lm-chip[data-z="action"]').classList.add('on');
 show(n-1);
})();