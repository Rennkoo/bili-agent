const {createCanvas}=require('@napi-rs/canvas'),{compose,titleChoices,sampleCover}=require('./engine'),assert=require('node:assert/strict'),fs=require('node:fs');
process.chdir(__dirname);
(async()=>{
const image=sampleCover(createCanvas(1,1)),out=createCanvas(1,1);
const base={title:'山巅观星\n入门指南',label:'天文观察 · 野外手记',side:'auto',zoom:1,pan:50,color:'#e4f67c',ratio:'wide'};
for(const ratio of ['wide','classic'])for(const side of ['auto','left','right']){
 const r=compose(out,image,{...base,side,ratio},createCanvas);
 assert.equal(r.side,side==='auto'?(r.L<=r.R?'left':'right'):side);
 assert.equal(out.height,ratio==='wide'?900:1200);assert.equal(out.width,1600);
 console.log(ratio,side,r);
 if(ratio==='wide' && process.argv.includes('--render'))fs.writeFileSync(side+'.jpg',out.toBuffer('image/jpeg',89));
}
assert.throws(()=>compose(out,image,{...base,title:'一\n二\n三\n四'},createCanvas));
assert.equal(compose(out,image,{...base,title:''},createCanvas).lines,1);
assert.ok(compose(out,image,{...base,title:'设计'.repeat(16),zoom:2,pan:10},createCanvas).lines<=3);
const demo=require('./example.json');
assert.equal(titleChoices(demo).length,4);
assert.equal(titleChoices({metadata:{title:demo.video_title}, summary:demo}).length,4);
assert.equal(titleChoices({summary:demo})[1].title,'如何避开光污染');
assert.equal(titleChoices({summary:demo})[3].title,'暗适应');
assert.throws(()=>titleChoices({summary:{chapters:[null,42]}}));
assert.equal(titleChoices({video_title:'星'.repeat(40)})[0].title.length,32);
assert.equal(titleChoices({video_title:'星'.repeat(40)})[0].clipped,true);
assert.throws(()=>titleChoices(null));
console.log('9 canvas cases + 8 import checks passed');
})().catch(e=>{console.error(e);process.exitCode=1})
