// Render approved panels independently. Each exported dossier carries only observed faces.
const fs=require('node:fs'),{chromium}=require('playwright')
async function render(){
 const browser=await chromium.launch({executablePath:process.argv[2]})
 try {
  const page=await browser.newPage({viewport:{width:1122,height:1402}})
  await page.setContent('<style>body{margin:0}</style><img src="data:image/png;base64,'+fs.readFileSync('assets/concept/contact-network.png').toString('base64')+'">')
  await page.locator('img').evaluate(i=>i.decode())
  for(let i=0;i<20;i++){
    const x=4+Math.round(280.5*(i%4)),y=4+Math.round(280.4*Math.floor(i/4))
    await page.screenshot({path:'assets/contacts/'+(i+4)+'.png',clip:{x,y,width:272,height:272}})
  }
 } finally{await browser.close()}
}
render().catch(e=>{console.error(e);process.exitCode=1})
