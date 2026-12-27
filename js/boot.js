// 先以真實位元組數顯示載入進度，再啟動遊戲
const bar=document.querySelector('#bar i'),tip=document.querySelector('#tip');
const files=[['assets/fauna.js',4.86e6],['assets/humans.js',5.79e6],['assets/models.js',7.17e6],['assets/terrain.js',1.63e6]],tot=files.reduce((a,f)=>a+f[1],0);let got=0;
try{await Promise.all(files.map(async([f])=>{const r=await fetch(new URL('../'+f,import.meta.url));const rd=r.body.getReader();for(;;){const{done,value}=await rd.read();if(done)break;got+=value.length;const p=Math.min(1,got/tot);bar.style.width=4+p*66+'%';tip.textContent=`研墨中，${(got/1e6).toFixed(1)} MB`}}))}catch(e){}
tip.textContent='鋪開山水';
import('./main.js').catch(e=>{console.error(e);tip.textContent='載入沒有完成，請重新整理頁面再試一次。';});
