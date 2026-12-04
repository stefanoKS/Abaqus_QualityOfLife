// Regenerate the Windows icon from the same artwork as the header and browser tab.
const fs = require('node:fs')
const path = require('node:path')
const { chromium } = require('../../apps/web/node_modules/playwright')

async function buildIcon() {
  const svg = fs.readFileSync(path.resolve(__dirname, '../../apps/web/assets/Abaqus-Lite.svg'), 'utf8')
  const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
  const browser = await chromium.launch({
    executablePath: process.env.SEAL_BROWSER || (fs.existsSync(edge) ? edge : undefined),
  })
  try {
    const page = await browser.newPage()
    const sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    const directory = Buffer.alloc(6 + 16 * sizes.length)
    directory.writeUInt16LE(1, 2) // ICONDIR type 1
    directory.writeUInt16LE(sizes.length, 4)
    let offset = directory.length
    const images = []
    for (const [index, size] of sizes.entries()) {
      await page.setViewportSize({ width: size, height: size })
      await page.setContent('<style>*{margin:0}svg{display:block;width:100vw;height:100vh}</style>' + svg)
      const png = await page.screenshot({ omitBackground: true })
      const entry = 6 + index * 16
      directory[entry] = directory[entry + 1] = size % 256 // ICO encodes 256 pixels as zero.
      directory.writeUInt16LE(1, entry + 4)
      directory.writeUInt16LE(32, entry + 6)
      directory.writeUInt32LE(png.length, entry + 8)
      directory.writeUInt32LE(offset, entry + 12)
      images.push(png)
      offset += png.length
    }
    fs.writeFileSync(path.join(__dirname, 'Abaqus-Lite.ico'), Buffer.concat([directory, ...images]))
  } finally {
    await browser.close()
  }
}

buildIcon().catch(error => {
  console.error(error)
  process.exitCode = 1
})
