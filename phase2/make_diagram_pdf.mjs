// Renders phase2/diagram.pdf: ONE page whose size == the diagram's natural pixel size.
// Reads diagram.svg (mermaid output), wraps it in an HTML page with an exact-size @page,
// prints with Chrome. No scaling, no margins — the diagram fills the page edge to edge.
import puppeteer from 'puppeteer-core'
import fs from 'fs'

const svg = fs.readFileSync('diagram.svg', 'utf8')
const m = svg.match(/viewBox="([\d.-]+) ([\d.-]+) ([\d.]+) ([\d.]+)"/)
const [, , , w, h] = m.map(Number)
const pad = 24
const W = Math.ceil(w + pad * 2)
const H = Math.ceil(h + pad * 2)

const html = `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page { size: ${W}px ${H}px; margin: 0; }
html, body { margin: 0; padding: ${pad}px; background: white; overflow: hidden; height: ${H}px; font-size: 0; }
img { width: ${w}px; height: ${h}px; display: block; }
</style></head><body><img src="diagram.svg"></body></html>`
fs.writeFileSync('diagram_page.html', html)

const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new', args: ['--no-sandbox'] })
const p = await b.newPage()
await p.goto('file://' + process.cwd() + '/diagram_page.html', { waitUntil: 'networkidle0' })
await p.pdf({ path: 'diagram.pdf', width: `${W}px`, height: `${H}px`, printBackground: true, margin: { top: 0, bottom: 0, left: 0, right: 0 }, pageRanges: '1' })
await b.close()
console.log(`diagram.pdf written: ${W}x${H}px, single page`)
