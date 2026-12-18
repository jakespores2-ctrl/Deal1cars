(function(){
var CSS=".oad{display:flex;align-items:flex-end;position:relative;margin:22px 0 8px;padding:20px 22px;min-height:200px;border-radius:16px;text-decoration:none;color:#fff;overflow:hidden;box-sizing:border-box;background:linear-gradient(90deg,rgba(10,12,16,.92) 0%,rgba(10,12,16,.72) 38%,rgba(10,12,16,0) 70%),url(/oedro-truck.jpg) right 35%/62% auto no-repeat #14181d}\n.oad .olab{position:absolute;top:8px;right:12px;font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:rgba(255,255,255,.85);text-shadow:0 1px 2px rgba(0,0,0,.7)}\n.oad .otxt{display:flex;flex-direction:column;align-items:flex-start;gap:4px;max-width:46%}\n.oad .oh{font-size:26px;font-weight:800;line-height:1.1;text-transform:uppercase;letter-spacing:.01em}\n.oad .os{font-size:13.5px;color:rgba(255,255,255,.88)}\n.oad .ob{margin-top:8px;background:#e8452c;color:#fff;font-weight:700;font-size:14px;padding:9px 18px;border-radius:8px}\n.oad:hover .ob{background:#c93820}\n@media(max-width:640px){.oad{min-height:150px;padding:16px 14px;background:linear-gradient(0deg,rgba(10,12,16,.92) 0%,rgba(10,12,16,.55) 55%,rgba(10,12,16,0) 100%),url(/oedro-truck.jpg) center/cover #14181d}.oad .otxt{max-width:100%}.oad .oh{font-size:21px}.oad .os{display:none}.oad .ob{margin-top:6px;padding:8px 14px;font-size:13px}}",HTML="<a class=\"oad\" href=\"https://www.awin1.com/cread.php?awinmid=28349&amp;awinaffid=3188683\" target=\"_blank\" rel=\"sponsored nofollow noopener noreferrer\" aria-label=\"Advertisement: Oedro aftermarket auto parts\"><span class=\"olab\">Advertisement</span><span class=\"otxt\"><span class=\"oh\">Build your truck your way</span><span class=\"os\">Aftermarket parts and accessories at Oedro</span><span class=\"ob\">Shop Oedro &#8599;</span></span></a>";
function go(){
 if(document.querySelector('.oad'))return;
 var st=document.createElement('style');st.textContent=CSS;document.head.appendChild(st);
 var slots=document.querySelectorAll('.ad');
 if(slots.length){slots.forEach(function(s){s.outerHTML=HTML;});return;}
 var d=document.createElement('div');d.innerHTML=HTML;var f=document.querySelector('footer');
 if(f&&f.parentNode)f.parentNode.insertBefore(d.firstChild,f);else(document.querySelector('.wrap')||document.body).appendChild(d.firstChild);
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();
})();
