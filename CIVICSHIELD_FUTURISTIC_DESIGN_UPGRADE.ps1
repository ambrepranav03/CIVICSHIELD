$ErrorActionPreference = "Stop"
$project = (Get-Location).Path
$cssPath = Join-Path $project "static/style.css"
if (!(Test-Path $cssPath)) {
    throw "Cannot find static/style.css. Open PowerShell in the CivicShield project root."
}
$marker = "CIVICSHIELD FUTURISTIC VISUAL UPGRADE | CSS-ONLY"
$current = Get-Content -LiteralPath $cssPath -Raw
if ($current.Contains($marker)) {
    Write-Host "Futuristic visual upgrade is already installed. No changes made." -ForegroundColor Yellow
    exit 0
}
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = Join-Path $project ("backup_visual_" + $stamp)
New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
Copy-Item -LiteralPath $cssPath -Destination (Join-Path $backupDir "style.css") -Force
$cssUpgrade = @'

/* === CIVICSHIELD FUTURISTIC VISUAL UPGRADE | CSS-ONLY === */
:root{
  --bg:#050b16;
  --panel:rgba(8,20,36,.88);
  --panel2:#0b1b2e;
  --line:rgba(0,229,255,.18);
  --muted:#8299ad;
  --text:#e8f7ff;
  --cyan:#00e5ff;
  --blue:#00b8d9;
  --green:#16d6b0;
  --amber:#16d6b0;
  --mono:'DM Mono',Consolas,monospace;
  --sans:'Manrope',Segoe UI,sans-serif;
}
html{scroll-behavior:smooth}
body{
  background:
    radial-gradient(ellipse at 78% -15%,rgba(0,229,255,.13),transparent 42%),
    radial-gradient(ellipse at 8% 80%,rgba(22,214,176,.09),transparent 38%),
    #050b16;
}
body:before{
  content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.15;
  background-image:linear-gradient(rgba(0,229,255,.09) 1px,transparent 1px),linear-gradient(90deg,rgba(0,229,255,.09) 1px,transparent 1px);
  background-size:44px 44px;
  mask-image:linear-gradient(to bottom,black,transparent 88%);
  animation:grid-drift 28s linear infinite;
}
.ambient{opacity:.18;filter:blur(105px);animation:ambient-float 18s ease-in-out infinite alternate}
.ambient-a{background:#00b8d9}
.ambient-b{background:#16d6b0;animation-delay:-8s}
.scanline{opacity:.19;background:repeating-linear-gradient(0deg,transparent 0 4px,rgba(0,229,255,.055) 5px);animation:scan-drift 12s linear infinite}
.sidebar{background:rgba(3,10,21,.94);border-right-color:rgba(0,229,255,.2);box-shadow:12px 0 50px rgba(0,0,0,.22)}
.brand-mark{border-color:rgba(0,229,255,.75);box-shadow:0 0 26px rgba(0,229,255,.22),inset 0 0 18px rgba(0,229,255,.12);animation:brand-breathe 3.2s ease-in-out infinite}
.brand-mark i{animation:status-pulse 1.8s ease-in-out infinite}
.nav-item{transition:transform .25s ease,background .25s ease,border-color .25s ease,box-shadow .25s ease}
.nav-item:hover{transform:translateX(5px);border-color:rgba(0,229,255,.35);box-shadow:0 0 22px rgba(0,229,255,.08)}
.nav-item.active{background:linear-gradient(100deg,rgba(0,229,255,.16),rgba(22,214,176,.07) 75%);border-color:rgba(0,229,255,.38);box-shadow:inset 2px 0 var(--cyan),0 0 24px rgba(0,229,255,.08)}
.sidebar-foot{border-color:rgba(0,229,255,.2);background:linear-gradient(120deg,rgba(0,229,255,.07),rgba(22,214,176,.035))}
.status-orb,.system-state i.online{background:var(--green);box-shadow:0 0 14px var(--green);animation:status-pulse 1.8s ease-in-out infinite}
.topbar{background:rgba(3,10,21,.76);border-bottom-color:rgba(0,229,255,.17);box-shadow:0 8px 32px rgba(0,0,0,.16)}
.local-pill{color:var(--cyan);border-color:rgba(0,229,255,.38);background:rgba(0,229,255,.07);box-shadow:0 0 18px rgba(0,229,255,.07)}
.page.active{animation:page-materialize .55s cubic-bezier(.2,.8,.2,1) both}
.page-heading h1 em{color:var(--cyan);text-shadow:0 0 28px rgba(0,229,255,.22)}
.eyebrow{color:#8bcbd8}
.eyebrow-dot{box-shadow:0 0 12px var(--cyan);animation:status-pulse 2s ease-in-out infinite}
.panel,.metric-card,.agent-card,.feed-card,.media-card,.detail-panel,.conclusion-box{
  border-color:rgba(0,229,255,.17);
  background:linear-gradient(145deg,rgba(10,25,43,.94),rgba(6,16,30,.91));
  box-shadow:0 12px 36px rgba(0,0,0,.19),inset 0 1px rgba(255,255,255,.025);
  transition:transform .28s ease,border-color .28s ease,box-shadow .28s ease;
}
.panel:hover,.metric-card:hover,.agent-card:hover,.feed-card:hover,.media-card:hover{
  transform:translateY(-4px);
  border-color:rgba(0,229,255,.42);
  box-shadow:0 18px 46px rgba(0,0,0,.28),0 0 28px rgba(0,229,255,.07);
}
.metric-card{position:relative;overflow:hidden}
.metric-card:after{
  content:"";position:absolute;inset:0 auto 0 -45%;width:35%;pointer-events:none;
  background:linear-gradient(100deg,transparent,rgba(0,229,255,.08),transparent);
  transform:skewX(-18deg);animation:card-sweep 7s ease-in-out infinite;
}
.metric-card:nth-child(2):after{animation-delay:-1.7s}
.metric-card:nth-child(3):after{animation-delay:-3.4s}
.metric-card:nth-child(4):after{animation-delay:-5.1s}
.metric-card strong{color:#f1fcff;text-shadow:0 0 22px rgba(0,229,255,.12)}
.metric-line{background:rgba(0,229,255,.09);overflow:hidden}
.metric-line span{background:linear-gradient(90deg,var(--green),var(--cyan));box-shadow:0 0 12px rgba(0,229,255,.55)}
.primary-btn{
  position:relative;overflow:hidden;
  background:linear-gradient(105deg,#007f9b,#00b8c9 55%,#087f79);
  border:1px solid rgba(0,229,255,.55);
  box-shadow:0 8px 26px rgba(0,184,217,.18),inset 0 1px rgba(255,255,255,.18);
  transition:transform .22s ease,box-shadow .22s ease,filter .22s ease;
}
.primary-btn:before{
  content:"";position:absolute;top:-80%;left:-35%;width:25%;height:260%;
  transform:rotate(25deg);background:rgba(255,255,255,.22);filter:blur(5px);
  animation:button-glint 5.5s ease-in-out infinite;
}
.primary-btn:hover{transform:translateY(-2px);filter:brightness(1.12);box-shadow:0 12px 34px rgba(0,229,255,.24)}
.text-link{color:var(--cyan)}
.state-chip.ready,.state-chip.running{border-color:rgba(22,214,176,.4);color:var(--green);box-shadow:0 0 15px rgba(22,214,176,.07)}
.orbit-1{border-color:rgba(0,229,255,.55);animation:orbit-spin 18s linear infinite}
.orbit-2{border-color:rgba(22,214,176,.38);animation:orbit-spin 25s linear infinite reverse}
.orbit-3{border-color:rgba(0,229,255,.2);animation:orbit-spin 34s linear infinite}
.orbit-core{box-shadow:0 0 34px rgba(0,229,255,.16),inset 0 0 22px rgba(0,229,255,.1);animation:core-glow 4s ease-in-out infinite}
.sat{box-shadow:0 0 15px var(--cyan)}
.network-visual{border:1px solid rgba(0,229,255,.13);border-radius:14px;background:radial-gradient(circle at 50% 50%,rgba(0,229,255,.08),transparent 45%),rgba(3,12,24,.38)}
.network-visual .wires path{stroke:rgba(0,229,255,.38);stroke-dasharray:7 9;animation:wire-flow 18s linear infinite}
.network-visual .outer-wire{stroke:rgba(22,214,176,.32);animation-duration:24s}
.network-nodes circle{fill:#071b2b;stroke:var(--cyan);stroke-width:2;filter:drop-shadow(0 0 5px rgba(0,229,255,.8));animation:node-ping 3.2s ease-in-out infinite}
.network-nodes circle:nth-child(2n){animation-delay:-1.1s}
.network-nodes circle:nth-child(3n){animation-delay:-2.1s}
.hub{fill:#09273a;stroke:var(--cyan);filter:drop-shadow(0 0 12px rgba(0,229,255,.65))}
.hub-halo{fill:none;stroke:rgba(0,229,255,.28);stroke-dasharray:5 8;animation:orbit-spin 22s linear infinite}
.data-particle{fill:var(--green);filter:drop-shadow(0 0 5px var(--green))}
.chart{filter:drop-shadow(0 0 7px rgba(0,229,255,.08))}
.feed-card,.pulse-row,.evidence-row{transition:background .22s ease,border-color .22s ease,transform .22s ease}
.feed-card:hover,.pulse-row:hover,.evidence-row:hover{background:rgba(0,229,255,.045);border-color:rgba(0,229,255,.25);transform:translateX(3px)}
.pulse,.legend-dot.running{animation:status-pulse 1.7s ease-in-out infinite}
.map-grid{opacity:.7;animation:grid-breathe 7s ease-in-out infinite}
.map-rings{transform-origin:center;animation:map-radar 6s ease-out infinite}
.map-crosshair{filter:drop-shadow(0 0 5px rgba(0,229,255,.7))}
.footer{border-color:rgba(0,229,255,.12)}
button:focus-visible,input:focus-visible,textarea:focus-visible,select:focus-visible{
  outline:2px solid var(--cyan);outline-offset:3px;
}
@keyframes ambient-float{0%{transform:translate3d(-3%,0,0) scale(.94)}100%{transform:translate3d(9%,8%,0) scale(1.12)}}
@keyframes grid-drift{0%{background-position:0 0}100%{background-position:44px 44px}}
@keyframes scan-drift{0%{background-position:0 0}100%{background-position:0 120px}}
@keyframes brand-breathe{0%,100%{box-shadow:0 0 18px rgba(0,229,255,.16),inset 0 0 12px rgba(0,229,255,.08)}50%{box-shadow:0 0 32px rgba(0,229,255,.32),inset 0 0 20px rgba(0,229,255,.17)}}
@keyframes status-pulse{0%,100%{opacity:.72;filter:brightness(.9)}50%{opacity:1;filter:brightness(1.35)}}
@keyframes page-materialize{from{opacity:0;transform:translateY(12px);filter:blur(3px)}to{opacity:1;transform:translateY(0);filter:blur(0)}}
@keyframes card-sweep{0%,62%{left:-45%}82%,100%{left:125%}}
@keyframes button-glint{0%,58%{left:-35%}85%,100%{left:140%}}
@keyframes orbit-spin{to{transform:rotate(360deg)}}
@keyframes core-glow{0%,100%{filter:drop-shadow(0 0 7px rgba(0,229,255,.2))}50%{filter:drop-shadow(0 0 18px rgba(0,229,255,.55))}}
@keyframes wire-flow{to{stroke-dashoffset:-180}}
@keyframes node-ping{0%,100%{opacity:.72}50%{opacity:1;filter:drop-shadow(0 0 9px rgba(0,229,255,1))}}
@keyframes grid-breathe{0%,100%{opacity:.38}50%{opacity:.82}}
@keyframes map-radar{0%{transform:scale(.78);opacity:.8}100%{transform:scale(1.3);opacity:0}}
@media(max-width:900px){
  .content{padding:22px 18px}
  .topbar{padding:0 18px}
}
@media(prefers-reduced-motion:reduce){
  *,*::before,*::after{scroll-behavior:auto!important;animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}
}

'@
try {
    Add-Content -LiteralPath $cssPath -Value "`r`n$cssUpgrade" -Encoding UTF8
    $updated = Get-Content -LiteralPath $cssPath -Raw
    if (!$updated.Contains($marker)) { throw "Post-install verification failed: CSS marker missing." }
    if (($updated.ToCharArray() | Where-Object { $_ -eq '{' }).Count -ne ($updated.ToCharArray() | Where-Object { $_ -eq '}' }).Count) {
        throw "Post-install verification failed: unmatched CSS braces."
    }
    Write-Host "CivicShield visual upgrade installed successfully." -ForegroundColor Green
    Write-Host "Only static/style.css was changed. Backup: $backupDir" -ForegroundColor Cyan
    Write-Host "Backend, agents, database, APIs, HTML and JavaScript were not modified." -ForegroundColor Green
} catch {
    Copy-Item -LiteralPath (Join-Path $backupDir "style.css") -Destination $cssPath -Force
    throw
}
