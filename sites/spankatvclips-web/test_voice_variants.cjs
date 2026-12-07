const fs=require('fs'),vm=require('vm');
const s=fs.readFileSync(__dirname+'/dist/app.js','utf8');const fn=s.slice(s.indexOf('let awaitingClipDurationUntil='),s.indexOf('function manualCut'));
let got=[];const ctx={handleTimerCommand:()=>false,toast:()=>{},queueGameplay:n=>got.push(n),routeClip:n=>got.push(n),Date,seconds:null};vm.createContext(ctx);vm.runInContext(fn,ctx);
for(const text of ['GPT clip 60 segundos','clip GPT sessenta segundos','chat chepete um minuto','Clip Chat Rept 60 segundos','GPT clip 60 segunds','GPT clip 60 segund','GPT clip 60 segun','GPT clip 60 segundu','gepete 1 minutus']){ctx.command(text);if(got.at(-1)!==60)throw Error(text)}
ctx.command('GPT CLIP');const before=got.length;ctx.command('trinta segundos');if(got.length!==before+1||got.at(-1)!==30)throw Error('split command');
ctx.command('não GPT clip 60 segundos');if(got.at(-1)!==30)throw Error('negation');console.log('PASS: 9 variações, fala dividida e negação. Não é teste acústico real.');

ctx.command('Clip chat e p3, 20 segundos');if(got.at(-1)!==20)throw Error('actual transcript');const count=got.length;ctx.command('GPT clip 20');if(got.length!==count)throw Error('unit required');console.log('PASS: transcrição real = 20 segundos; número sem unidade não corta.');
