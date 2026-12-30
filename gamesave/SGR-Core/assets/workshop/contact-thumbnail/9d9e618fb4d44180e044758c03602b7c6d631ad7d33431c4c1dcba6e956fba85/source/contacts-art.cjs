// SGR 1.5.2 • contact-thumbnail • reuse supplied player-visible UI only.
// node tools/preview/contacts-art.cjs /path/to/IMG_1449.webp [chromium]
// Source stays with the player. Only rendered portrait windows enter the game.
const {chromium}=require('playwright'), fs=require('node:fs'), crypto=require('node:crypto')
const input=fs.readFileSync(process.argv[2])
if(crypto.createHash('sha256').update(input).digest('hex')!=='a0647ef06337be58d0d8bc378fe24a0d1fd541fee145b76715638a1342ee5910') throw Error('Review the supplied screen and its portrait windows first.')
const frames=[[79,184,120,160],[75,652,90,120],[75,867,90,120],[75,1084,90,120]]
async function render(){
 const browser=await chromium.launch({executablePath:process.argv[3]})
 try{
   const page=await browser.newPage({viewport:{width:710,height:1536}})
   await page.setContent('<style>body{margin:0}</style><img src="data:image/webp;base64,'+input.toString('base64')+'">')
   await page.locator('img').evaluate(i=>i.decode())
   for (const [i,[x,y,width,height]] of frames.entries()){
     await page.screenshot({path:'assets/contacts/'+i+'.png',clip:{x,y,width,height}})
   }
 }finally{await browser.close()}
}
render().catch(e=>{console.error(e);process.exitCode=1})
