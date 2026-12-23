(function(){
var CSS=".oad{display:flex;align-items:flex-end;position:relative;margin:22px 0 8px;padding:20px 22px;min-height:200px;border-radius:16px;text-decoration:none;color:#fff;overflow:hidden;box-sizing:border-box;background:linear-gradient(90deg,rgba(10,12,16,.92) 0%,rgba(10,12,16,.72) 38%,rgba(10,12,16,0) 70%),url(/oedro-truck.jpg) right 35%/62% auto no-repeat #14181d}\n.oad .olab{position:absolute;top:8px;right:12px;font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:rgba(255,255,255,.85);text-shadow:0 1px 2px rgba(0,0,0,.7)}\n.oad .otxt{display:flex;flex-direction:column;align-items:flex-start;gap:4px;max-width:46%}\n.oad .oh{font-size:26px;font-weight:800;line-height:1.1;text-transform:uppercase;letter-spacing:.01em}\n.oad .os{font-size:13.5px;color:rgba(255,255,255,.88)}\n.oad .ob{margin-top:8px;background:#e8452c;color:#fff;font-weight:700;font-size:14px;padding:9px 18px;border-radius:8px}\n.oad:hover .ob{background:#c93820}\n@media(max-width:640px){.oad{min-height:150px;padding:16px 14px;background:linear-gradient(0deg,rgba(10,12,16,.92) 0%,rgba(10,12,16,.55) 55%,rgba(10,12,16,0) 100%),url(/oedro-truck.jpg) center/cover #14181d}.oad .otxt{max-width:100%}.oad .oh{font-size:21px}.oad .os{display:none}.oad .ob{margin-top:6px;padding:8px 14px;font-size:13px}}",HTML="<a class=\"oad\" href=\"https://www.awin1.com/cread.php?awinmid=28349&amp;awinaffid=3188683\" target=\"_blank\" rel=\"sponsored nofollow noopener noreferrer\" aria-label=\"Advertisement: Oedro aftermarket auto parts\"><span class=\"olab\">Advertisement</span><span class=\"otxt\"><span class=\"oh\">Build your truck your way</span><span class=\"os\">Aftermarket parts and accessories at Oedro</span><span class=\"ob\">Shop Oedro &#8599;</span></span></a>";
var LINKS=[["Browse","/","All auctions"],["Browse","/browse/tools-and-parts.html","Tools &amp; parts"],["Browse","/browse/government-surplus-cars-and-trucks.html","Cars &amp; trucks"],["Browse","/browse/boats-at-auction.html","Boats"],["Browse","/browse/outboard-motors-at-auction.html","Outboard motors"],["Browse","/browse/aircraft-at-auction.html","Aircraft"],["Browse","/browse/trailers-at-auction.html","Trailers"],["Browse","/more-auction-sites.html","More auction sites"],["Browse","/about.html","About Deal1Cars"],["Guides","/guides/how-to-buy-at-a-gsa-auction.html","How a GSA auction works"],["Guides","/guides/what-as-is-means-at-auction.html","What as-is means"],["Guides","/guides/how-to-buy-government-surplus-vehicle.html","Buying surplus vehicles"],["Guides","/guides/inspect-a-government-surplus-truck.html","Inspect a surplus truck"],["Guides","/guides/how-to-buy-a-boat-at-auction.html","Buying a boat"],["Guides","/guides/move-a-boat-you-won-at-auction.html","Moving a boat"],["Guides","/guides/outboard-motor-buying-checklist.html","Outboard checklist"],["Guides","/guides/auction-fees-and-hidden-costs.html","Auction fees"],["Tools","/auto-loan-calculator.html","Auto loan calculator"],["Tools","/tax-return.html","Tax estimate"],["Tools","/scientific-calculator.html","Scientific calculator"]];
function sitelinks(){
 if(document.querySelector('.d1links'))return;
 var here=location.pathname,groups={},order=[];
 LINKS.forEach(function(l){if(l[1]===here)return;if(!groups[l[0]]){groups[l[0]]=[];order.push(l[0]);}groups[l[0]].push('<a href="'+l[1]+'">'+l[2]+'</a>');});
 var st=document.createElement('style');st.textContent='.d1links{max-width:1100px;margin:22px auto;padding:0 16px;font:14px/1.6 system-ui,sans-serif}.d1links h2{font-size:16px;margin:0 0 8px}.d1links p{margin:0 0 8px}.d1links a{display:inline-block;margin:2px 6px 2px 0;padding:6px 12px;border:1px solid rgba(128,140,150,.35);border-radius:999px;text-decoration:none;color:inherit}.d1links a:hover{border-color:#3dd6c0}';
 document.head.appendChild(st);
 var s=document.createElement('section');s.className='d1links';s.setAttribute('aria-label','More from Deal1Cars');
 s.innerHTML='<h2>More from Deal1Cars</h2>'+order.map(function(g){return '<p><b>'+g+':</b> '+groups[g].join('')+'</p>';}).join('');
 var f=document.querySelector('footer');
 if(f&&f.parentNode)f.parentNode.insertBefore(s,f);else document.body.appendChild(s);
}
function hmlink(){
 var f=document.querySelector('footer');
 if(!f)return;
 [['/guides/haulmark-trailers.html','Haulmark Trailer Guide'],['/guides/tohatsu-fuel-line-connector-set.html','Tohatsu Fuel Connector Guide']].forEach(function(l){
  if(f.querySelector('a[href="'+l[0]+'"]'))return;
  var a=document.createElement('a');a.href=l[0];a.textContent=l[1];
  f.appendChild(document.createTextNode(' \u00b7 '));f.appendChild(a);
 });
}
function go(){
 hmlink();
 sitelinks();
 if(document.querySelector('.oad'))return;
 var st=document.createElement('style');st.textContent=CSS;document.head.appendChild(st);
 var slots=document.querySelectorAll('.ad');
 if(slots.length){slots.forEach(function(s){s.outerHTML=HTML;});return;}
 var d=document.createElement('div');d.innerHTML=HTML;var f=document.querySelector('footer');
 if(f&&f.parentNode)f.parentNode.insertBefore(d.firstChild,f);else(document.querySelector('.wrap')||document.body).appendChild(d.firstChild);
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();
})();
