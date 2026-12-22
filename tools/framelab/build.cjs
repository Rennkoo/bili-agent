const fs = require('node:fs');
process.chdir(__dirname);
const template = fs.readFileSync('template.html','utf8');
const engine = fs.readFileSync('engine.js','utf8');
fs.writeFileSync('FrameLab.html',template.replace('/*ENGINE*/',()=>engine));
