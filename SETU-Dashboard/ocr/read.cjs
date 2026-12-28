const {createWorker}=require('tesseract.js'),fs=require('fs'),path=require('path');
(async()=>{
 const langs=({en:['eng','mar','hin'],mr:['mar','eng'],hi:['hin','eng'],auto:['eng','mar','hin']})[process.argv[2]];
 const w=await createWorker(langs.join('+'),1,{langPath:__dirname,cacheMethod:'none'}); await w.setParameters({tessedit_pageseg_mode:'6'});
 const result=await w.recognize(fs.readFileSync(0));
 process.stdout.write(result.data.text);await w.terminate();
})().catch(e=>{console.error(e);process.exit(1)})

