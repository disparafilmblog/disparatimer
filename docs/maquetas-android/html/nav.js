(function(){
const sel=document.currentScript.dataset.sel;
const items=[['timer','history_2',240],['pasos','view_week',510],['revelado','water_voc',780]];
let h='';
for(const [k,ic,x] of items){
  const on=k===sel;
  h+=`<div class="nav" style="left:${x}px;width:246px;background:${on?'#f00':'#4d0000'}"><img src="icons/${ic}.svg" style="width:96px;height:96px;filter:${on?'brightness(0)':'brightness(0) saturate(100%) invert(13%) sepia(99%) saturate(7482%) hue-rotate(0deg) brightness(101%) contrast(118%)'}"></div>`;
}
h+=`<img src="icons/settings_fill.svg" style="position:absolute;left:1126px;top:2437px;width:83px;height:83px;filter:brightness(0) saturate(100%) invert(13%) sepia(99%) saturate(7482%) hue-rotate(0deg) brightness(101%) contrast(118%)">`;
document.getElementById('nav').innerHTML=h;
})();
