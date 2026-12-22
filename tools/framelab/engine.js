// Shared by the offline editor and the Node canvas regression tests.
function compose(surface, image, opt, createCanvas){
 const w=surface.width=1600,h=surface.height=opt.ratio==='wide'?900:1200;
 const ctx=surface.getContext('2d'), iw=image.width, ih=image.height;
 const k=Math.max(w/iw,h/ih)*opt.zoom;
 ctx.fillStyle='#092838';ctx.fillRect(0,0,w,h);
 ctx.drawImage(image,(w-iw*k)*opt.pan/100,(h-ih*k)*.5,iw*k,ih*k);
 const thumb=createCanvas(80,60),tc=thumb.getContext('2d');
 tc.drawImage(surface,0,0,80,60);
 const d=tc.getImageData(0,0,80,60).data;
 function energy(left){
   let sum=0;
   const lum=n=>.2126*d[n]+.7152*d[n+1]+.0722*d[n+2];
   for(let y=12;y<50;y++)for(let x=left;x<left+32;x++){
     const n=(y*80+x)*4;
     sum+=Math.abs(lum(n)-lum(n-4))+Math.abs(lum(n)-lum(n-320));
   }
   return Math.round(sum/(38*32));
 }
 const L=energy(5),R=energy(43),side=opt.side==='auto'?(L<=R?'left':'right'):opt.side;
 const left=side==='left',x=left?92:w-92,accent=opt.color;
 const gradient=ctx.createLinearGradient(left?0:w,0,left?w:0,0);
 gradient.addColorStop(0,'rgba(6,18,34,.95)');gradient.addColorStop(.32,'rgba(6,18,34,.78)');
 gradient.addColorStop(.65,'rgba(6,18,34,.09)');gradient.addColorStop(1,'rgba(6,18,34,0)');
 ctx.fillStyle=gradient;ctx.fillRect(0,0,w,h);
 ctx.textAlign=left?'left':'right';ctx.textBaseline='middle';
 const font=(s,weight=900)=>{ctx.font=weight+' '+s+'px "Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif'};
 const title=opt.title.trim()||'未命名作品';
 let size=140,lines=[];
 function split(){
   let line='',parts=[];
   for(const ch of title){
     if(ch==='\n'||ctx.measureText(line+ch).width>730){
       if(line)parts.push(line);
       line=ch==='\n'?'':ch;
     }else line+=ch;
   }
   if(line)parts.push(line);
   return parts;
 }
 do {font(size);lines=split();if(lines.length<=3||size<=52)break;size-=4}while(true);
 if(lines.length>3)throw new Error('标题超过三行，请删减文字或换行。');
 const mid=h*.54,top=mid-(lines.length-1)*size*.6;
 ctx.shadowColor='rgba(0,0,0,.28)';ctx.shadowBlur=9;
 lines.forEach((line,i)=>{ctx.fillStyle=i===lines.length-1&&lines.length>1?accent:'#fff';
   ctx.fillText(line,x,top+i*size*1.2,730)});
 const ly=top-size*.95-29;
 ctx.shadowBlur=0;ctx.fillStyle=accent;ctx.fillRect(left?x:x-64,ly-3,64,6);
 ctx.fillStyle='#fff';font(35,700);ctx.fillText(opt.label.trim()||'创作手记',x+(left?88:-88),ly-3,580);
 return {side,L,R,size,lines:lines.length};
}

// Only consume public title fields. Never evaluate the imported data as HTML.
function titleChoices(data) {
  const summary = data?.summary ?? data;
  const options = [];
  const seen = new Set();
  function add(prefix, value) {
    if (typeof value !== 'string') return;
    const text = value.replace(/\s+/g, ' ').trim();
    if (!text || seen.has(text)) return;
    seen.add(text);
    const chars = Array.from(text);
    options.push({name: prefix + ' · ' + chars.slice(0, 30).join(''),
      title: chars.slice(0, 32).join(''), clipped: chars.length > 32});
  }
  add('视频', data?.metadata?.title);
  add('摘要', summary?.video_title);
  if (Array.isArray(summary?.chapters)) {
    for (const ch of summary.chapters.slice(0, 100)) add('章节', ch?.title);
  }
  if (Array.isArray(summary?.knowledge_points)) {
    for (const pt of summary.knowledge_points.slice(0, 100)) add('知识点', pt?.term);
  }
  if (!options.length) throw new Error('没有找到标题，请使用 BiliAgent 导出的分析 JSON。');
  return options;
}

// Original, deterministic sample. No image downloads or user assets required.
function sampleCover(canvas) {
  const w = canvas.width = 1800, h = canvas.height = 1100;
  const g = canvas.getContext('2d');
  const sky = g.createLinearGradient(0, 0, 0, h);
  ['#091943','#264984','#4699ad','#f8c587','#db7352'].forEach((col,i)=>sky.addColorStop(i/4,col));
  g.fillStyle=sky;g.fillRect(0,0,w,h);
  let seed = 47;
  const rnd=()=> (seed=seed*16807%2147483647)/2147483647;
  function disc(x,y,r,color) {
    g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fill();
  }
  for(let i=0;i<540;i++)disc(w*rnd(),h*.52*rnd(),.45+1.5*rnd(),'#ffefdcb0');
  for(let i=4;i>0;i--)disc(1350,355,159+i*42,'#ffd39c0c');
  disc(1350,355,155,'#ffdfa7');
  for(let i=0;i<4;i++){
    g.fillStyle=['#4d7795','#34587a','#1e405f','#0c243c'][i];
    g.beginPath();g.moveTo(0,h);
    for(let x=0;x<=w;x+=10){
      const y=660+i*113+Math.sin(x/170+i*2)*74+Math.sin(x/61+i)*29+rnd()*18
        -180*Math.max(0,1-Math.abs(x-1390)/450);
      g.lineTo(x,y);
    }
    g.lineTo(w,h);g.closePath();g.fill();
  }
  g.fillStyle='#0b2238';g.fillRect(1220,636,262,151);disc(1351,632,131,'#0b2238');
  g.fillRect(1198,634,304,16);
  g.save();g.translate(1351,595);g.rotate(-.68);
  g.fillRect(-30,-23,224,46);g.fillRect(172,-32,32,64);g.restore();
  for(let i=0;i<7;i++){g.fillStyle=i%3?'#f5bc75':'#679099';g.fillRect(1244+i*32,679,15,25)}
  for(let i=0;i<92;i++)disc(890+rnd()*850,848+rnd()*212,rnd()*2.2,'#ffd18a');
  return canvas;
}
if(typeof module!=='undefined')module.exports={compose,titleChoices,sampleCover};
