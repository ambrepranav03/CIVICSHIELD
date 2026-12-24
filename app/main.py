from __future__ import annotations
import json, os, re, sqlite3, threading, time, uuid, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote
import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / 'civicshield.db'
DATA_DIR = ROOT / 'reports'; DATA_DIR.mkdir(exist_ok=True)
app = FastAPI(title='CivicShield Intelligence Platform', version='3.1.0')
app.mount('/static', StaticFiles(directory=ROOT / 'static'), name='static')
HEADERS = {'User-Agent': 'CivicShield-Research/2.0 (public-interest research; contact: local-user)'}
AGENTS = [
 ('discovery','Open-Source Discovery','Find public news and openly indexed media.'),
 ('verification','Source Verification','Inspect source identity, dates, links and corroboration.'),
 ('media','Visual Evidence Review','Retrieve public media metadata and inspect accessible thumbnails.'),
 ('forensics','Media Forensics','Review available visual indicators; never claim certainty from heuristics.'),
 ('correlation','Event Correlation','Group related reports by terms, time and place.'),
 ('geo','Geospatial Context','Extract named places and present geographic context without person tracking.'),
 ('misinfo','Context & Contradiction Review','Flag conflicting or unsupported claims for human review.'),
 ('history','Historical Context','Compare with the local CivicShield archive.'),
 ('auditor','Independent Evidence Auditor','Audit citations, evidence gaps and confidence limitations.')]

class InvestigationRequest(BaseModel):
    query: str = Field(min_length=3, max_length=300)
    location: str = Field(default='', max_length=120)
    sources: list[str] = Field(default_factory=lambda: ['gdelt','google_news','wikimedia'])

_lock = threading.RLock()
_jobs: dict[str, dict[str, Any]] = {}

def now(): return datetime.now(timezone.utc).isoformat()
def db():
    con=sqlite3.connect(DB); con.row_factory=sqlite3.Row
    con.execute('CREATE TABLE IF NOT EXISTS investigations (id TEXT PRIMARY KEY, query TEXT, location TEXT, created TEXT, status TEXT, result TEXT)')
    con.commit(); return con

def safe_text(s: str) -> str: return re.sub(r'\s+',' ',s or '').strip()
def request_json(url, params=None, timeout=14):
    r=requests.get(url, params=params, headers=HEADERS, timeout=timeout); r.raise_for_status(); return r.json()
def collect_gdelt(query: str):
    url='https://api.gdeltproject.org/api/v2/doc/doc'
    data=request_json(url, {'query':query,'mode':'ArtList','format':'json','maxrecords':30,'sort':'DateDesc'}, timeout=18)
    out=[]
    for x in data.get('articles',[]):
        out.append({'title':safe_text(x.get('title')),'url':x.get('url',''),'source':x.get('domain','GDELT'),'date':x.get('seendate',''),'snippet':'','kind':'news','provider':'GDELT'})
    return out

def collect_google_news(query: str):
    url='https://news.google.com/rss/search?q='+quote(query)+'&hl=en-IN&gl=IN&ceid=IN:en'
    r=requests.get(url,headers=HEADERS,timeout=18); r.raise_for_status()
    root=ET.fromstring(r.content); out=[]
    for item in root.findall('.//item')[:25]:
        title=safe_text(item.findtext('title','')); link=item.findtext('link',''); pub=item.findtext('pubDate','')
        source=item.find('source'); domain=safe_text(source.text if source is not None else 'Google News RSS')
        out.append({'title':title,'url':link,'source':domain,'date':pub,'snippet':'','kind':'news','provider':'Google News RSS'})
    return out

def collect_wikimedia(query: str):
    data=request_json('https://commons.wikimedia.org/w/api.php', {'action':'query','format':'json','generator':'search','gsrsearch':query,'gsrnamespace':6,'gsrlimit':12,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':700}, timeout=18)
    out=[]
    for page in data.get('query',{}).get('pages',{}).values():
        info=(page.get('imageinfo') or [{}])[0]; meta=info.get('extmetadata',{})
        out.append({'title':safe_text(page.get('title')),'url':info.get('descriptionurl',''),'source':'Wikimedia Commons','date':'','snippet':safe_text(meta.get('ImageDescription',{}).get('value',''))[:400], 'kind':'image','provider':'Wikimedia Commons','thumbnail':info.get('thumburl') or info.get('url','')})
    return out

def ollama_status():
    try:
        d=request_json('http://127.0.0.1:11434/api/tags',timeout=2)
        return {'available':True,'models':[m.get('name') for m in d.get('models',[])], 'endpoint':'http://127.0.0.1:11434'}
    except Exception: return {'available':False,'models':[],'endpoint':'http://127.0.0.1:11434'}

def local_model(prompt: str):
    status=ollama_status()
    if not status['available'] or not status['models']: return None, 'Ollama unavailable or no model installed'
    model=status['models'][0]
    try:
        r=requests.post('http://127.0.0.1:11434/api/generate', json={'model':model,'prompt':prompt,'stream':False}, headers=HEADERS, timeout=45)
        r.raise_for_status(); d=r.json()
        return safe_text(d.get('response','')), 'Ollama local model: '+model
    except Exception as e: return None, 'Local model call failed: '+str(e)[:180]

def set_agent(job, key, status, message='', data=None):
    with _lock:
        a=job['agents'][key]; a.update({'status':status,'message':message,'updated':now()})
        if data is not None: a['data']=data
        job['updated']=now()

def worker(job_id: str):
    with _lock: job=_jobs[job_id]
    query=job['query']; location=job['location']; fullq=(query+' '+location).strip()
    evidence=[]; errors=[]
    def run_source(name, fn):
        set_agent(job,'discovery','running','Querying '+name+'…')
        try:
            items=fn(fullq); evidence.extend(items); set_agent(job,'discovery','running',f'{name}: {len(items)} records retrieved')
        except Exception as e: errors.append(name+': '+str(e)[:220]); set_agent(job,'discovery','running',name+' unavailable: '+str(e)[:120])
    run_source('GDELT',collect_gdelt) if 'gdelt' in job['sources'] else None
    run_source('Google News RSS',collect_google_news) if 'google_news' in job['sources'] else None
    run_source('Wikimedia Commons',collect_wikimedia) if 'wikimedia' in job['sources'] else None
    # Deduplicate by URL, preserve provider evidence.
    seen=set(); unique=[]
    for x in evidence:
        k=x.get('url') or x.get('title')
        if k and k not in seen: seen.add(k); unique.append(x)
    evidence=unique
    set_agent(job,'discovery','complete',f'{len(evidence)} unique public records collected',{'count':len(evidence)})
    for key,label,fn in [
      ('verification','Source verification',lambda: {'valid_links':sum(bool(re.match(r'^https?://',x.get('url',''))) for x in evidence),'sources':sorted(set(x.get('source','') for x in evidence)),'note':'Link presence and provider metadata checked; this is not a guarantee of publisher truth.'}),
      ('media','Visual evidence review',lambda: media_intelligence(evidence)),
      ('forensics','Media forensics',lambda: {'status':'metadata_only','note':'No deepfake verdict is generated. Install a compatible local vision model separately for deeper review; metadata and thumbnails alone cannot establish authenticity.'}),
      ('correlation','Event correlation',lambda: correlate(evidence)),
      ('geo','Geospatial context',lambda: {'location_query':location or 'Not specified','named_place_mentions':sorted(set(re.findall(r'\\b[A-Z][a-z]+(?:\\s+[A-Z][a-z]+){0,2}\\b', ' '.join(x.get('title','') for x in evidence))))[:30],'coordinates':[],'map_status':'not_geocoded','note':'Text mentions only; no coordinates or event locations are asserted without geocoding and validation.'}),
      ('misinfo','Context review',lambda: {'warning':'Automated collection cannot establish misinformation. Review contradictory claims and original sources manually.','duplicate_titles':duplicates(evidence)}),
      ('history','Historical context',lambda: historical(query)),
      ('auditor','Independent evidence audit',lambda: audit(evidence,errors))]:
        set_agent(job,key,'running',label+' in progress…')
        try: data=fn(); set_agent(job,key,'complete','Review complete',data)
        except Exception as e: errors.append(key+': '+str(e)); set_agent(job,key,'error',str(e)[:180])
    # Optional local LLM used for summary only; never required to complete.
    set_agent(job,'auditor','running','Auditing evidence and drafting conclusion…')
    summary,model_note=local_model('You are a cautious public-interest research assistant. Summarize only these sourced headlines. Separate facts from uncertainty. Do not infer criminality or predict violence. Query: '+query+'. Evidence: '+json.dumps([{'title':x['title'],'source':x['source'],'url':x['url']} for x in evidence[:20]],ensure_ascii=False)[:9000])
    report=build_report(job,evidence,errors,summary,model_note)
    with _lock:
        job['evidence']=evidence; job['errors']=errors; job['report']=report; job['status']='complete'; job['completed']=now(); job['updated']=now()
    con=db(); con.execute('INSERT OR REPLACE INTO investigations VALUES(?,?,?,?,?,?)',(job_id,query,location,job['created'],'complete',json.dumps(report))); con.commit(); con.close()


def media_intelligence(items):
    media=[x for x in items if x.get('kind') in ('image','video')]
    enriched=[{'title':x.get('title',''),'source':x.get('source',''),'provider':x.get('provider',''),
      'source_url':x.get('url',''),'thumbnail':x.get('thumbnail',''),
      'description':safe_text(x.get('snippet',''))[:500],'media_type':x.get('kind','unknown'),
      'date':x.get('date','') or 'Not supplied by provider','inspection_status':'metadata_review_only',
      'authenticity':'not_assessed','notes':'No pixel-level manipulation detector or video-frame model ran.'} for x in media]
    return {'items':enriched,'count':len(enriched),'image_count':sum(x.get('kind')=='image' for x in media),
      'video_count':sum(x.get('kind')=='video' for x in media),
      'analysis_scope':'Public provider metadata and available thumbnails only.',
      'note':'Metadata review is not image/video forensic analysis. No deepfake verdict is produced.'}

def evidence_relationships(items):
    nodes=[]; edges=[]; token_sets=[]
    for i,x in enumerate(items):
        nodes.append({'id':str(i),'title':x.get('title','Untitled')[:180],'source':x.get('source','Unknown'),
                      'url':x.get('url',''),'kind':x.get('kind','record')})
        token_sets.append(set(re.findall(r'[a-z0-9]{5,}',(x.get('title','')+' '+x.get('snippet','')).lower())))
    for i in range(len(items)):
        for j in range(i+1,min(len(items),i+15)):
            common=token_sets[i] & token_sets[j]
            if len(common)>=2:
                edges.append({'source':str(i),'target':str(j),'shared_terms':sorted(common)[:8],
                  'relationship':'headline_or_description_overlap',
                  'caveat':'Candidate link only; not proof of same event or independent corroboration.'})
    domains={}
    for x in items:
        domain=(x.get('source') or 'Unknown').strip()
        domains[domain]=domains.get(domain,0)+1
    return {'nodes':nodes,'edges':edges,'source_counts':domains,'independent_source_count':len(domains),
      'note':'Source labels are provider metadata; independence is not certified. Human review is required.'}

def duplicates(items):
    counts={}
    for x in items: counts[x.get('title','').lower()]=counts.get(x.get('title','').lower(),0)+1
    return [k for k,v in counts.items() if k and v>1]
def correlate(items):
    terms={}
    for x in items:
        for w in re.findall(r'[a-zA-Z]{5,}',x.get('title','').lower()): terms[w]=terms.get(w,0)+1
    return {'frequent_terms':sorted([{'term':k,'count':v} for k,v in terms.items() if v>1],key=lambda x:-x['count'])[:15], 'records_analysed':len(items),'note':'Term overlap is a discovery aid, not proof that reports describe the same event.'}
def historical(query):
    con=db()
    rows=con.execute('SELECT id,query,created,status FROM investigations WHERE lower(query) LIKE ? ORDER BY created DESC LIMIT 8',('%'+query.lower()[:40]+'%',)).fetchall()
    con.close(); return {'archive_matches':[dict(r) for r in rows],'note':'Only prior investigations stored on this installation are searched.'}
def audit(items,errors):
    return {'evidence_count':len(items),'records_with_urls':sum(bool(x.get('url')) for x in items),'collection_errors':errors,'limitations':['Provider search coverage is incomplete.','A link does not prove a claim.','Media metadata is not a forensic authenticity verdict.','No individual profiling or threat prediction is performed.']}
def build_report(job,items,errors,summary,model_note):
    news=[x for x in items if x.get('kind')=='news']; media=[x for x in items if x.get('kind')=='image']
    conclusion=('Publicly indexed material was retrieved for this query.' if items else 'No records were retrieved from the selected sources. This does not establish that no relevant events exist.')
    if errors: conclusion+=' Some collection sources were unavailable; findings are incomplete.'
    return {'id':job['id'],'query':job['query'],'location':job['location'],'created':job['created'],'completed':now(),'conclusion':conclusion,'executive_summary':summary or 'No local language model was available. This report contains source discovery and structured checks, not an LLM-generated assessment.','model_note':model_note,'counts':{'total':len(items),'news':len(news),'media':len(media)},'key_findings':[{'title':x['title'],'source':x['source'],'url':x['url'],'date':x.get('date',''),'kind':x['kind']} for x in items[:30]],'collection_errors':errors,'confidence':'Limited — depends on public source coverage and independent human verification.','limitations':['Search results are not exhaustive.','Source credibility is not automatically certified.','Media authenticity is not determined by metadata or visual heuristics.','No violence, crime, or individual-risk prediction is made.'],'agent_findings':{k:v.get('data') for k,v in job['agents'].items()},'evidence_graph':evidence_relationships(items),'timeline':sorted([{'date':x.get('date',''),'title':x.get('title',''),'source':x.get('source',''),'url':x.get('url','')} for x in items if x.get('date')],key=lambda x:x['date']),'source_distribution':dict(__import__('collections').Counter(x.get('source','Unknown') for x in items)),'report_schema':'3.1'}

@app.get('/',response_class=HTMLResponse)
def home(): return (ROOT/'static/index.html').read_text(encoding='utf-8')
@app.get('/api/health')
def health(): return {'status':'ok','time':now(),'ollama':ollama_status(),'version':'3.1.0'}
@app.get('/api/agents')
def agents(): return [{'id':a,'name':b,'description':c} for a,b,c in AGENTS]
@app.get('/api/feed')
def public_feed(limit: int = 50):
    limit=max(1,min(int(limit),100))
    with _lock:
        jobs=list(_jobs.values())
    rows=[]
    for job in sorted(jobs,key=lambda x:x.get('created',''),reverse=True):
        for item in job.get('evidence',[]):
            rows.append({**item,'investigation_id':job.get('id'),'investigation_query':job.get('query'),
                         'collected_at':job.get('updated')})
    return {'items':rows[:limit],'count':min(len(rows),limit),
            'mode':'latest completed/in-progress investigation records',
            'note':'This endpoint does not run a background polling scheduler. Start investigations to refresh public-source results.'}

@app.post('/api/investigate')
def investigate(req: InvestigationRequest):
    jid=str(uuid.uuid4())[:8]
    job={'id':jid,'query':safe_text(req.query),'location':safe_text(req.location),'sources':req.sources,'created':now(),'updated':now(),'status':'running','agents':{k:{'name':n,'description':d,'status':'queued','message':'Waiting','updated':now(),'data':None} for k,n,d in AGENTS},'evidence':[],'errors':[],'report':None}
    with _lock: _jobs[jid]=job
    threading.Thread(target=worker,args=(jid,),daemon=True).start()
    return {'id':jid,'status':'running'}
@app.get('/api/investigation/{jid}')
def get_investigation(jid: str):
    with _lock:
        if jid not in _jobs: raise HTTPException(404,'Investigation not found')
        j=_jobs[jid]
        return {'id':j['id'],'query':j['query'],'location':j['location'],'status':j['status'],'created':j['created'],'updated':j['updated'],'agents':j['agents'],'evidence':j['evidence'],'errors':j['errors'],'report':j['report']}
@app.get('/api/report/{jid}.pdf')
def pdf_report(jid: str):
    with _lock:
        j=_jobs.get(jid)
        if not j or not j.get('report'): raise HTTPException(404,'Report not ready')
        report=j['report']
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        path=DATA_DIR/(jid+'.pdf'); doc=SimpleDocTemplate(str(path),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=16*mm,bottomMargin=16*mm)
        styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name='SmallGrey',parent=styles['BodyText'],textColor=colors.HexColor('#526174'),fontSize=8,leading=11))
        story=[Paragraph('CIVICSHIELD | INVESTIGATION REPORT',styles['Title']),Paragraph('Public-source research • Evidence-led • Human review required',styles['SmallGrey']),Spacer(1,8*mm)]
        for title,value in [('Investigation',report['query']),('Location context',report['location'] or 'Not specified'),('Created',report['created']),('Conclusion',report['conclusion']),('Executive summary',report['executive_summary']),('Confidence',report['confidence'])]:
            story += [Paragraph(title,styles['Heading2']),Paragraph(str(value).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'),styles['BodyText']),Spacer(1,3*mm)]
        story.append(Paragraph('Evidence register',styles['Heading2']))
        rows=[[Paragraph('#',styles['BodyText']),Paragraph('Type',styles['BodyText']),Paragraph('Title / source',styles['BodyText']),Paragraph('Source link',styles['BodyText'])]]
        for i,x in enumerate(report['key_findings'],1):
            title=(str(x['title'])+' — '+str(x['source'])).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
            url=str(x.get('url',''))
            link=Paragraph(f'<link href="{url}" color="#087f79">Open source</link>' if url.startswith('https://') or url.startswith('http://') else 'Unavailable',styles['SmallGrey'])
            rows.append([str(i),x['kind'],Paragraph(title,styles['SmallGrey']),link])
        t=Table(rows,colWidths=[9*mm,19*mm,111*mm,38*mm],repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#102638')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#b8c6d1')),('VALIGN',(0,0),(-1,-1),'TOP'),('FONTSIZE',(0,0),(-1,-1),8),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f1f5f8')])]))
        story += [t,Spacer(1,5*mm)]
        # Compact source-mix chart; values are counts from the retrieved evidence set.
        from reportlab.graphics.shapes import Drawing, String
        from reportlab.graphics.charts.barcharts import VerticalBarChart
        chart=Drawing(470,150)
        chart.add(String(0,136,'EVIDENCE MIX',fontName='Helvetica-Bold',fontSize=10,fillColor=colors.HexColor('#183447')))
        bc=VerticalBarChart(); bc.x=48; bc.y=28; bc.height=95; bc.width=360
        bc.data=[[report['counts']['news'],report['counts']['media'],max(0,report['counts']['total']-report['counts']['news']-report['counts']['media'])]]
        bc.categoryAxis.categoryNames=['News','Media','Other']; bc.categoryAxis.labels.fontSize=8
        bc.valueAxis.valueMin=0; bc.valueAxis.valueMax=max(1,report['counts']['total']); bc.valueAxis.valueStep=max(1,round(max(1,report['counts']['total'])/4))
        bc.bars[0].fillColor=colors.HexColor('#087f79'); bc.valueAxis.labels.fontSize=8
        chart.add(bc); story += [chart,Spacer(1,4*mm)]
        story.append(Paragraph('Agent findings & evidence relationships',styles['Heading2']))
        graph=report.get('evidence_graph',{})
        story.append(Paragraph('Relationship candidates: '+str(len(graph.get('edges',[])))+'; distinct source labels: '+str(graph.get('independent_source_count',0))+'. These are discovery clues only, not proof of event identity or source independence.',styles['BodyText']))
        story.append(Paragraph('Event timeline',styles['Heading2']))
        for event in report.get('timeline',[])[:25]:
            story.append(Paragraph((str(event.get('date',''))+' — '+str(event.get('title',''))+' ('+str(event.get('source',''))+')').replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'),styles['SmallGrey']))
        story += [Spacer(1,5*mm),Paragraph('Limitations & review notes',styles['Heading2'])]
        for x in report['limitations']+['This report is a decision-support aid, not an official finding. Verify original sources before acting.']: story.append(Paragraph('• '+x,styles['BodyText']))
        doc.build(story)
        return FileResponse(path,media_type='application/pdf',filename='CivicShield_'+jid+'_report.pdf')
    except ImportError: raise HTTPException(503,'PDF dependency unavailable. Run pip install -r requirements.txt')
