import puppeteer from 'puppeteer-core'
import fs from 'fs'
// Phase-2 report -> PDF, same approach as frontend-preview/impdf.mjs (md -> HTML -> Chrome print).
// Differences: reads PHASE2_REPORT.md, and ```mermaid blocks are replaced by the rendered diagram.png.
const ROOT = '/home/omar/Coding/real-projects/data-science-project/reports/builders/phase2'
const md = fs.readFileSync(`${ROOT}/PHASE2_REPORT.md`, 'utf8')
// minimal md->html for our own subset (heading/tables/lists/images/hr/bold/code block)
let h = md
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const lines = md.split('\n'); let html = []; let inCode = false; let skipFence = false; let codeKind = ''; let table = []
const flushTable = () => { if (table.length) {
  let rows = table.map(r => r.replace(/^\||\|$/g, '').split('|').map(c => inline(c.trim())))
  rows = rows.filter(r => !(r.length && /^[-\s:]+$/.test(r.join(''))))
  let t = '<table>' + rows.map((r, i) => '<tr>' + r.map(c => (i ? '<td>' : '<th>') + c + '</td>').join('') + '</tr>').join('') + '</table>'
  html.push(t); table = [] } }
const inline = s => esc(s)
  .replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2"/>')
  .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '$1')
  .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
  .replace(/_([^_]+)_/g, '<i>$1</i>')
  .replace(/`([^`]+)`/g, '<code>$1</code>')
let nnum = 0
for (const raw of lines) {
  const l = raw.trimEnd()
  if (!(/^\s*[-*]\s/.test(l)) && !(/^\d+\.\s/.test(l.trim()))) nnum = 0
  if (l.trim().startsWith('```')) {
    flushTable()
    if (skipFence) { skipFence = false; continue }
    if (inCode) { html.push('</pre>'); inCode = false; continue }
    codeKind = l.trim().replace(/^```/, '').trim()
    if (codeKind === 'mermaid') { html.push(`<p class="diagram"><img src="diagram.png"/></p>`); skipFence = true; continue } // pre-rendered
    inCode = true
    html.push('<pre>')
    continue
  }
  if (skipFence) continue
  if (inCode) { html.push(esc(l) + '\n'); continue }
  if (l.startsWith('|')) { table.push(l); continue }
  flushTable()
  if (/^<div|<\/div>|^<p |^<\/p>|^<br/.test(l)) { html.push(l); continue }
  if (l === '---') { html.push('<hr/>'); continue }
  if (l.startsWith('# ')) html.push('<h1>' + inline(l.slice(2)) + '</h1>')
  else if (l.startsWith('## ')) html.push('<h2>' + inline(l.slice(3)) + '</h2>')
  else if (l.startsWith('### ')) html.push('<h3>' + inline(l.slice(4)) + '</h3>')
  else if (/^\d+\.\s/.test(l.trim())) { nnum++; html.push('<li class="n"><span class="nn">' + nnum + '.</span>' + inline(l.trim().replace(/^\d+\.\s/, '')) + '</li>') }
  else if (l.trim().startsWith('- ') || l.trim().startsWith('* ')) html.push('<li>' + inline(l.trim().slice(2)) + '</li>')
  else if (l.trim() === '') html.push('<p style="height:4px"></p>')
  else html.push('<p>' + inline(l) + '</p>')
}
flushTable()
const doc = `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page { size: A4; margin: 16mm 14mm; }
body { font-family: 'Liberation Sans', Arial, sans-serif; font-size: 10.5pt; text-rendering: optimizeLegibility; -webkit-font-smoothing: antialiased; color:#20242a; line-height:1.52; }
.cover { text-align:center; page-break-after: always; padding-top: 34mm; }
.cover-kicker { font-family: 'Liberation Mono', monospace; font-size: 9pt; letter-spacing: 2px; text-transform: uppercase; color: #EC7332; margin-bottom: 10mm; }
.cover h1 { font-size: 21pt; line-height: 1.3; margin: 4mm 22mm 8mm; border-bottom: 2.2px solid #EC7332; display: inline-block; padding-bottom: 5mm; }
.cover-team { margin-top: 12mm; font-size: 10.5pt; line-height: 1.75; color: #333; }
.cover-meta { margin-top: 8mm; color: #777; font-size: 9.5pt; }
.cover h1 { font-size: 18pt; margin: 6mm 0; }
.cover table { width: 70%; margin: 5mm auto; }
h1 { font-size: 15pt; margin: 9mm 0 3mm; } h2 { font-size: 12.5pt; margin: 7mm 0 2.5mm; border-bottom: 1.4px solid #EC7332; padding-bottom: 2px; page-break-after: avoid; }
h3 { font-size: 11pt; margin: 5mm 0 2mm; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 3.5mm 0 4.5mm; font-size: 9.3pt; }
th, td { border: 0.6px solid #999; padding: 4px 6px; text-align: left; vertical-align: top; }
th { background: #f2ede9; }
tr { page-break-inside: avoid; }
img { max-width: 100%; display: block; margin: 3mm auto 1mm; border: 1px solid #bbb; }
p.diagram { text-align: center; page-break-inside: avoid; } p.diagram img { max-width: 92%; border: none; }
li { margin: 1.2mm 0 1.2mm 5mm; display: list-item; list-style: disc; }
li.n { list-style: none; margin-left: 4mm; } .nn { display:inline-block; width: 6mm; font-weight: 600 }
pre { background:#f6f3ef; border:1px solid #ddd; padding:6px; font-size: 8.5pt; }
code { background:#f4efe9; padding: 0 3px; }
hr { border: none; border-top: 1px solid #ccc; margin: 5mm 0; }
p { margin: 1.6mm 0; } .cover p { margin: 2mm 0; }
</style></head><body>${html.join('\n').replace(/src="diagram.png"/g, 'src="file://' + ROOT + '/diagram.png"')}</body></html>`
fs.writeFileSync(`${ROOT}/PHASE2_REPORT.html`, doc)
const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new', args: ['--no-sandbox'] })
const p = await b.newPage()
await p.goto(`file://${ROOT}/PHASE2_REPORT.html`, { waitUntil: 'networkidle0' })
await p.emulateMediaType('print')
await p.pdf({ scale: 1, path: `${ROOT}/PHASE2_REPORT.pdf`, format: 'A4', printBackground: true, margin: { top: '14mm', bottom: '14mm', left: '13mm', right: '13mm' } })
await b.close()
console.log('PDF written')
