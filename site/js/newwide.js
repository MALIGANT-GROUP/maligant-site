/* New this week: a landscape opener card stands as tall as the flyers beside it (16:9 at the flyer's height). */
(function(){
  function fit(){
    var row=document.getElementById("new"); if(!row) return;
    var p=row.querySelector(".card.port .thumb"); if(!p) return;
    var h=p.getBoundingClientRect().height; if(!h) return;
    row.querySelectorAll(".card.wk-wide").forEach(function(c){ c.style.width=Math.round(h*16/9)+"px"; });
  }
  var ro=window.ResizeObserver?new ResizeObserver(fit):null, seen=null;
  function hook(){
    var p=document.querySelector("#new .card.port .thumb"); if(!p) return false;
    if(p!==seen){ seen=p; if(ro){ ro.disconnect(); ro.observe(p); } }
    fit(); return true;
  }
  new MutationObserver(hook).observe(document.documentElement,{childList:true,subtree:true});
  window.addEventListener("resize",fit); hook();
})();
