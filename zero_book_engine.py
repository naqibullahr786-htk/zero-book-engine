#!/usr/bin/env python3
# ZERO BOOK ENGINE - single-file, mobile-first starter
# Python standard library only. No requirements.txt or folder structure needed.
# Render deployment: Python runtime, build command: (leave empty or use `echo ready`),
# start command: `python zero_book_engine.py`.
# Required environment variable: ADMIN_PASSWORD (set a strong secret in host settings).
# AI: set OLLAMA_URL + OLLAMA_MODEL, OR LLM_API_URL (full OpenAI-compatible
# chat/completions URL) + LLM_MODEL and optional LLM_API_KEY.
# Free hosts may have ephemeral storage; use persistent storage before production.

import os
import re
import json
import html
import time
import uuid
import sqlite3
import secrets
import threading
import urllib.parse
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timezone

APP_NAME = "ZERO BOOK ENGINE"
VERSION = "1.0-single-file"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.getenv("ZBE_DB_PATH", os.path.join(BASE_DIR, "zero_book_engine.sqlite3"))
PORT = int(os.getenv("PORT", "8000"))
HOST = "0.0.0.0"
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
LLM_API_URL = os.getenv("LLM_API_URL", "").strip()
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "").strip()
OLLAMA_URL = os.getenv("OLLAMA_URL", "").strip().rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b").strip()
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "600"))
MAX_BODY = 2 * 1024 * 1024
DB_LOCK = threading.RLock()

LANGUAGES = {
    "ps": {"name": "پښتو", "dir": "rtl"},
    "fa": {"name": "دري", "dir": "rtl"},
    "en": {"name": "English", "dir": "ltr"},
}

HTML_PAGE = r'''<!doctype html>
<html lang="ps" dir="rtl">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#15233d"><title>ZERO BOOK ENGINE</title>
<style>
:root{font-family:system-ui,-apple-system,"Noto Sans Arabic",Arial,sans-serif;color:#18243a;background:#f2f5fa}
*{box-sizing:border-box}body{margin:0}.hero{background:#15233d;color:#fff;padding:22px 16px}.hero h1{font-size:23px;margin:0 0 7px}.hero p{margin:0;color:#d6dfef;font-size:13px;line-height:1.8}
main{max-width:900px;margin:auto;padding:14px}.card{background:#fff;border:1px solid #e1e7f0;border-radius:15px;padding:16px;margin:12px 0;box-shadow:0 3px 14px #15233d0a}
h2{font-size:17px;margin:0 0 12px}.muted{font-size:12px;color:#68768d;line-height:1.7}.warn{background:#fff7e5;border:1px solid #efdba4;border-radius:10px;padding:11px;font-size:12px;line-height:1.8}
label{display:block;font-size:13px;margin:10px 0 5px;color:#46536a}input,select,textarea{width:100%;padding:12px;border:1px solid #ccd5e2;border-radius:9px;font:inherit;background:#fff;color:#172238}button{border:0;border-radius:9px;background:#2457d6;color:#fff;padding:11px 15px;font:inherit;font-size:14px;font-weight:650;margin:8px 4px 0 0;cursor:pointer}button.alt{background:#e9eef9;color:#19366e}button.danger{background:#a93030}.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}.status{display:inline-block;padding:3px 9px;border-radius:20px;background:#eef2fa;font-size:11px}.item{padding:12px 0;border-top:1px solid #e8edf4;line-height:1.7}.item:first-child{border-top:0}.row{display:flex;align-items:center;justify-content:space-between;gap:8px}.source{font-size:13px}.source a{color:#2457d6;overflow-wrap:anywhere}.actions{display:flex;gap:6px;flex-wrap:wrap}.actions button{font-size:12px;padding:8px 10px}.hidden{display:none!important}#message{white-space:pre-wrap;color:#2457d6;font-size:13px;padding:8px}.meter{height:8px;background:#e8edf5;border-radius:20px;overflow:hidden}.meter>span{display:block;height:100%;background:#2864d8;width:0}.chapters h3{font-size:16px;margin:18px 0 6px}.chapters p{white-space:pre-wrap;line-height:1.95;font-size:14px}
@media(max-width:560px){.grid{grid-template-columns:1fr}.hero h1{font-size:20px}}
</style></head><body>
<header class="hero"><h1>ZERO BOOK ENGINE</h1><p>د پښتو، دري او انګلیسي کتابونو د څېړنې، لیکنې او کیفیت د منظورۍ مدیریت</p></header>
<main>
<div class="warn"><b>د پیل نسخه:</b> دا یو واحد Python فایل دی. د علمي معلوماتو پلټنه د OpenAlex او Crossref له لارې کوي. د کتاب د اتومات لیکنې لپاره باید د AI خدمت په چاپېریالي تنظیماتو کې ونښلول شي. د ۱۵۰–۲۰۰ مخونو شمېر تضمین نه دی؛ وروستی PDF د براوزر د Print → Save as PDF له لارې جوړېږي.</div>
<section class="card"><h2>۱ ـ د مدیر رمز او اتصال</h2><label>د مدیر رمز (د Render په Environment کې د ADMIN_PASSWORD په نوم ټاکل کېږي)</label><input id="adminKey" type="password" placeholder="Admin password"><p class="muted">رمز په دې براوزر کې ساتل کېږي. په عامه GitHub فایل کې رمز مه لیکئ.</p><div id="config" class="muted"></div></section>
<section class="card"><h2>۲ ـ د علمي سرچینو کشف</h2><label>د موضوع یا کلیمې نوم</label><input id="query" placeholder="مثلاً: د مصنوعي ځیرکتیا اغېزې">
<button onclick="discover()">سرچینې ولټوه</button><div id="sources"></div></section>
<section class="card"><h2>۳ ـ نوې کتاب پروژه</h2>
<label>د کتاب عنوان</label><input id="title" placeholder="د کتاب عنوان">
<label>د کتاب موضوع او موخه</label><textarea id="topic" rows="3" placeholder="د کتاب تفصیلي موضوع، موخه او د لوستونکو اړتیا ولیکئ"></textarea>
<div class="grid"><div><label>ژبه</label><select id="language"><option value="ps">پښتو</option><option value="fa">دري</option><option value="en">English</option></select></div><div><label>هدف مخونه</label><select id="pages"><option>150</option><option>175</option><option>200</option></select></div></div>
<label>لوستونکي</label><input id="audience" value="عمومي لوستونکي">
<button onclick="createProject()">کتاب پروژه جوړه کړه</button></section>
<section class="card"><div class="row"><h2>۴ ـ د کتابونو مدیریت</h2><button class="alt" onclick="loadProjects()">تازه کول</button></div><div id="projects" class="muted">کتابونه لا نه دي لوستل شوي.</div></section>
<section class="card"><h2>۵ ـ د آنلاین فعالولو تنظیمات</h2><div class="muted">په Render کې New Web Service → GitHub repository وټاکئ، Runtime = Python، Start Command = <b>python zero_book_engine.py</b>. د Environment برخه کې حتمي ADMIN_PASSWORD وټاکئ. د AI لپاره OLLAMA_URL او OLLAMA_MODEL، یا LLM_API_URL او LLM_MODEL (او د اړتیا پر مهال LLM_API_KEY) اضافه کړئ. رمزونه په GitHub فایل کې مه لیکئ.</div><p class="muted">د Render وړیا کوربه کې د SQLite فایل دایمي ساتل تضمین نه دي؛ د مهمو کتابونو لپاره دوامدار Storage/Database ته اړتیا ده.</p></section>
<section class="card"><h2>۶ ـ تخنیکي حالت</h2><div id="systemInfo" class="muted">د خدمت د حالت معلومولو لپاره...</div></section>
<div id="message"></div>
</main>
<script>
const $=id=>document.getElementById(id);let foundSources=[];let selectedProject=null;
$('adminKey').value=localStorage.getItem('zbe_admin_key')||'';$('adminKey').addEventListener('change',()=>localStorage.setItem('zbe_admin_key',$('adminKey').value));
function headers(){return {'Content-Type':'application/json','X-Admin-Key':$('adminKey').value}}
async function api(path,opts={}){const r=await fetch(path,{...opts,headers:{...headers(),...(opts.headers||{})}});let d={};try{d=await r.json()}catch(_){d={detail:await r.text()}}if(!r.ok)throw new Error(d.detail||d.error||('HTTP '+r.status));return d}
function say(t){$('message').textContent=t}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function check(){try{const d=await fetch('/health').then(r=>r.json());$('systemInfo').textContent=`نسخه: ${d.version} · Database: ${d.database} · AI: ${d.ai_configured?'تنظیم شوی':'لا نه دی نښلول شوی'}`;$('config').textContent=d.admin_configured?'د مدیر رمز فعال دی.':'د مدیر رمز نه دی ټاکل شوی؛ په کوربه کې ADMIN_PASSWORD وټاکئ.'}catch(e){$('systemInfo').textContent='د خدمت حالت ونه لوستل شو: '+e.message}}
async function discover(){const q=$('query').value.trim();if(q.length<2)return say('لږ تر لږه دوه توري ولیکئ.');$('sources').textContent='پلټنه روانه ده...';try{const d=await api('/api/discover?q='+encodeURIComponent(q)+'&limit=10');foundSources=d.results||[];$('sources').innerHTML=foundSources.map((s,i)=>`<div class="item source"><b>${esc(s.title)}</b><br><span class="muted">${esc((s.authors||[]).join(', '))} · ${esc(s.year||'نېټه نشته')} · ${esc(s.source)}</span><br>${s.doi?`<a href="${esc(s.doi)}" target="_blank" rel="noopener">DOI / سرچینه</a>`:''}<br><button class="alt" onclick="attachSource(${i})">ټاکلې پروژې ته اضافه کړه</button></div>`).join('')||'پایله ونه موندل شوه.';if(d.warnings?.length)say('خبرتیا: د یوې سرچینې API ځواب ورنه کړ.')}catch(e){$('sources').textContent='ستونزه: '+e.message}}
async function attachSource(i){if(!selectedProject)return say('لومړی کتاب پروژه جوړه یا له لېست څخه وټاکئ.');try{await api(`/api/projects/${selectedProject}/sources`,{method:'POST',body:JSON.stringify({source:foundSources[i]})});say('سرچینه پروژې ته اضافه شوه.')}catch(e){say(e.message)}}
async function createProject(){const data={title:$('title').value.trim(),topic:$('topic').value.trim(),language:$('language').value,target_pages:+$('pages').value,audience:$('audience').value.trim()};try{const p=await api('/api/projects',{method:'POST',body:JSON.stringify(data)});selectedProject=p.id;say('پروژه جوړه شوه: '+p.id);await loadProjects()}catch(e){say(e.message)}}
async function loadProjects(){try{const d=await api('/api/projects');$('projects').innerHTML=(d.projects||[]).map(p=>`<div class="item"><div class="row"><b>${esc(p.title)}</b><span class="status">${esc(p.status)}</span></div><div class="muted">${esc(p.language_name)} · هدف ${p.target_pages} مخونه · سرچینې: ${p.source_count} · ${p.progress||0}%</div><div class="meter"><span style="width:${Math.max(0,Math.min(100,p.progress||0))}%"></span></div><div class="actions"><button class="alt" onclick="selectProject('${p.id}')">دا پروژه ټاکل</button><button onclick="generate('${p.id}')">کتاب تولید کړه</button><button class="alt" onclick="viewProject('${p.id}')">کتنه</button><button class="alt" onclick="approve('${p.id}',true)">منظورول</button><button class="danger" onclick="approve('${p.id}',false)">اصلاح ته لېږل</button><button class="alt" onclick="printBook('${p.id}')">PDF / چاپ</button></div></div>`).join('')||'تر اوسه پروژه نشته.'}catch(e){$('projects').textContent='د پروژو لوستل ناکام شول: '+e.message}}
function selectProject(id){selectedProject=id;say('اوسنۍ ټاکل شوې پروژه: '+id)}
async function generate(id){selectedProject=id;if(!confirm('د کتاب د فصلونو او متنونو تولید پیل شي؟ AI خدمت باید مخکې تنظیم شوی وي.'))return;try{await api(`/api/projects/${id}/generate`,{method:'POST',body:'{}'});say('د کتاب تولید پیل شو. د حالت د لیدلو لپاره تازه کول ووهئ.');loadProjects()}catch(e){say(e.message)}}
async function viewProject(id){try{const d=await api(`/api/projects/${id}`);const w=window.open('','_blank');w.document.write(d.preview_html);w.document.close()}catch(e){say(e.message)}}
async function approve(id,ok){const note=prompt('د کیفیت د ارزونې یادښت (اختیاري):')||'';try{await api(`/api/projects/${id}/approval`,{method:'POST',body:JSON.stringify({approved:ok,note})});say(ok?'کتاب منظور شو.':'کتاب اصلاح ته ولېږل شو.');loadProjects()}catch(e){say(e.message)}}
function printBook(id){window.open(`/api/projects/${id}/print`,'_blank')}
check();loadProjects();setInterval(loadProjects,15000);
</script></body></html>'''


def db():
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with DB_LOCK:
        con = db()
        try:
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("""CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, topic TEXT NOT NULL,
                language TEXT NOT NULL, target_pages INTEGER NOT NULL, audience TEXT,
                status TEXT NOT NULL, approval TEXT NOT NULL, reviewer_note TEXT DEFAULT '',
                sources_json TEXT DEFAULT '[]', chapters_json TEXT DEFAULT '[]',
                progress INTEGER DEFAULT 0, error TEXT DEFAULT '',
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            )""")
            con.commit()
        finally:
            con.close()


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_project(pid):
    with DB_LOCK:
        con = db()
        try:
            row = con.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
            return dict(row) if row else None
        finally:
            con.close()


def update_project(pid, **fields):
    if not fields:
        return
    fields["updated_at"] = now_iso()
    cols = ",".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [pid]
    with DB_LOCK:
        con = db()
        try:
            con.execute(f"UPDATE projects SET {cols} WHERE id=?", values)
            con.commit()
        finally:
            con.close()


def public_project(p):
    return {
        "id": p["id"], "title": p["title"], "topic": p["topic"],
        "language": p["language"], "language_name": LANGUAGES.get(p["language"], {}).get("name", p["language"]),
        "target_pages": p["target_pages"], "audience": p.get("audience", ""),
        "status": p["status"], "approval": p["approval"],
        "source_count": len(json.loads(p.get("sources_json") or "[]")),
        "progress": p.get("progress", 0), "error": p.get("error", ""),
        "created_at": p["created_at"], "updated_at": p["updated_at"],
    }


def http_json(url, params=None, headers=None, timeout=25):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "ZERO-BOOK-ENGINE/1.0 (research metadata client)"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8", "replace"))


def discover_sources(query, limit=10):
    limit = max(1, min(int(limit), 20))
    results, warnings, seen = [], [], set()
    try:
        data = http_json("https://api.openalex.org/works", {
            "search": query, "per-page": limit,
            "select": "id,doi,title,publication_year,authorships,cited_by_count,primary_location"
        })
        for it in data.get("results", []):
            title = (it.get("title") or "").strip()
            if not title:
                continue
            key = re.sub(r"\W+", " ", title.lower()).strip()
            if key in seen:
                continue
            seen.add(key)
            authors = [a.get("author", {}).get("display_name", "") for a in it.get("authorships", [])[:6]]
            results.append({"title": title, "year": it.get("publication_year"), "authors": authors,
                            "doi": it.get("doi"), "source": "OpenAlex", "cited_by": it.get("cited_by_count"),
                            "url": it.get("doi") or it.get("id")})
    except Exception as exc:
        warnings.append("OpenAlex: " + str(exc)[:220])
    try:
        data = http_json("https://api.crossref.org/works", {"query": query, "rows": limit})
        for it in data.get("message", {}).get("items", []):
            title = ((it.get("title") or [""])[0] or "").strip()
            if not title:
                continue
            key = re.sub(r"\W+", " ", title.lower()).strip()
            if key in seen:
                continue
            seen.add(key)
            authors = [" ".join(filter(None, [a.get("given"), a.get("family")])) for a in it.get("author", [])[:6]]
            dateobj = it.get("published-print") or it.get("published-online") or it.get("created") or {}
            parts = (dateobj.get("date-parts") or [[None]])[0]
            doi_raw = it.get("DOI")
            doi = "https://doi.org/" + doi_raw if doi_raw else None
            results.append({"title": title, "year": parts[0] if parts else None, "authors": authors,
                            "doi": doi, "source": "Crossref", "cited_by": None,
                            "url": doi or it.get("URL")})
    except Exception as exc:
        warnings.append("Crossref: " + str(exc)[:220])
    return {"query": query, "results": results[:limit * 2], "warnings": warnings}


def llm_text(prompt, max_tokens=3000):
    if OLLAMA_URL:
        payload = {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False,
                   "options": {"num_predict": max_tokens, "temperature": 0.55}}
        req = urllib.request.Request(OLLAMA_URL + "/api/generate", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        return (data.get("response") or "").strip()
    if LLM_API_URL and LLM_MODEL:
        payload = {"model": LLM_MODEL, "messages": [{"role": "user", "content": prompt}],
                   "temperature": 0.55, "max_tokens": max_tokens}
        headers = {"Content-Type": "application/json"}
        if LLM_API_KEY:
            headers["Authorization"] = "Bearer " + LLM_API_KEY
        req = urllib.request.Request(LLM_API_URL, data=json.dumps(payload).encode(), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        choices = data.get("choices") or []
        if choices:
            msg = choices[0].get("message", {}).get("content", "")
            if isinstance(msg, list):
                msg = "\n".join(x.get("text", "") for x in msg if isinstance(x, dict))
            return str(msg).strip()
        raise RuntimeError("AI API ځواب کې choices ونه موندل شول.")
    raise RuntimeError("AI خدمت لا نه دی تنظیم شوی. OLLAMA_URL یا LLM_API_URL او LLM_MODEL تنظیم کړئ.")


def lang_instruction(code):
    return {"ps": "په روانه، معیاري او مسلکي پښتو ولیکه. متن ښي-څخه-کيڼ وي.",
            "fa": "به زبان دری معیار، روان و حرفه‌ای بنویس. متن راست‌به‌چپ باشد.",
            "en": "Write in clear, professional English."}.get(code, "Write clearly and professionally.")


def generate_project(pid):
    p = get_project(pid)
    if not p:
        return
    try:
        lang = lang_instruction(p["language"])
        pages = int(p["target_pages"])
        chapter_count = max(10, min(18, round(pages / 12)))
        sources = json.loads(p.get("sources_json") or "[]")
        source_text = "\n".join(
            f"- {s.get('title')} ({s.get('year') or 'date n/a'}), authors: {', '.join(s.get('authors') or [])}, DOI: {s.get('doi') or s.get('url') or 'not listed'}"
            for s in sources[:40]
        ) or "No research metadata has been attached. Do not invent citations; mark claims requiring verification."
        outline_prompt = f"""You are an academic book editor. {lang}
Create exactly {chapter_count} distinct chapter titles for a professional book.
Book title: {p['title']}
Topic and scope: {p['topic']}
Audience: {p.get('audience') or 'General readers'}
Target length: {pages} pages (a goal, not a guarantee).
Return ONLY a numbered list of chapter titles, one per line. No preface."""
        outline = llm_text(outline_prompt, max_tokens=1600)
        titles = []
        for line in outline.splitlines():
            clean = re.sub(r"^\s*(?:chapter\s*)?\d+\s*[.)、:-]*\s*", "", line, flags=re.I).strip(" -*#\t")
            if clean and len(clean) > 2:
                titles.append(clean)
        if len(titles) < 4:
            raise RuntimeError("AI د فصلونو روښانه طرحه تولید نه کړه؛ بیا هڅه وکړئ.")
        titles = titles[:chapter_count]
        chapters = [{"title": "مقدمه" if p["language"] == "ps" else ("مقدمه" if p["language"] == "fa" else "Introduction"), "text": ""}]
        update_project(pid, chapters_json=json.dumps(chapters, ensure_ascii=False), progress=2, status="generating")
        for idx, title in enumerate(titles, 1):
            current = get_project(pid)
            if not current or current["status"] != "generating":
                return
            prompt = f"""Act as a careful academic and professional book author. {lang}
Write a substantial, coherent chapter for the book below.
Book: {p['title']}
Overall topic and scope: {p['topic']}
Audience: {p.get('audience') or 'General readers'}
Chapter {idx} of {len(titles)}: {title}
Aim for detailed explanation, logical subheadings, practical examples, analysis, and a concise chapter conclusion.
Do not fabricate statistics, quotations, named studies, or citations. Use only the research metadata below when relevant, and make clear that metadata alone is not proof of a claim. Where evidence is insufficient, say that further verification is needed.
Research metadata available to this project:\n{source_text[:12000]}
Avoid repeating generic introductions. Write a full, useful chapter; plain text/Markdown only."""
            body = llm_text(prompt, max_tokens=int(os.getenv("CHAPTER_MAX_TOKENS", "3200")))
            if len(body) < 500:
                raise RuntimeError(f"فصل {idx} ډېر لنډ تولید شو؛ پروژه د اصلاح لپاره ودرول شوه.")
            chapters.append({"title": title, "text": body})
            pct = min(95, round(5 + 90 * idx / len(titles)))
            update_project(pid, chapters_json=json.dumps(chapters, ensure_ascii=False), progress=pct)
        final_chapter = "مراجع او د سرچینو یادښتونه" if p["language"] == "ps" else ("منابع و یادداشت منابع" if p["language"] == "fa" else "References and source notes")
        ref_text = "\n".join(f"- {s.get('title')} — {', '.join(s.get('authors') or [])} ({s.get('year') or 'n.d.'}). {s.get('doi') or s.get('url') or ''}" for s in sources)
        if not ref_text:
            ref_text = "No external metadata sources were attached. Add and verify references before publication."
        chapters.append({"title": final_chapter, "text": ref_text})
        update_project(pid, chapters_json=json.dumps(chapters, ensure_ascii=False), progress=100, status="review", error="")
    except Exception as exc:
        update_project(pid, status="failed", error=str(exc)[:1000])


def render_book(p, for_print=False):
    direction = LANGUAGES.get(p["language"], {}).get("dir", "ltr")
    chapters = json.loads(p.get("chapters_json") or "[]")
    title = html.escape(p["title"])
    chapter_html = []
    for i, ch in enumerate(chapters):
        body = html.escape(ch.get("text", ""))
        # Keep markdown-like plain paragraphs readable; do not interpret user/AI HTML.
        paras = "".join("<p>" + line + "</p>" for line in body.split("\n") if line.strip())
        chapter_html.append(f"<section class='chapter'><h2>{html.escape(ch.get('title',''))}</h2>{paras}</section>")
    status_note = "APPROVED FOR REVIEWED PUBLICATION" if p["approval"] == "approved" else "DRAFT — NOT APPROVED FOR PUBLICATION"
    return f'''<!doctype html><html lang="{p['language']}" dir="{direction}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>
body{{font-family:system-ui,"Noto Naskh Arabic",Arial,sans-serif;max-width:850px;margin:32px auto;padding:0 20px;color:#172238;line-height:2}}h1{{font-size:30px;text-align:center;margin:90px 0 15px}}.sub{{text-align:center;color:#58657a;margin-bottom:100px}}.notice{{border:1px solid #d8a63b;padding:10px;border-radius:8px;font-size:12px}}.chapter{{page-break-before:always;margin-top:30px}}h2{{font-size:23px;border-bottom:1px solid #ccd4df;padding-bottom:8px}}p{{font-size:15px;white-space:pre-wrap;text-align:justify}}@media print{{body{{margin:0 auto;max-width:none}}.no-print{{display:none}}.chapter{{break-before:page}}a{{color:inherit;text-decoration:none}}}}
</style></head><body><div class="no-print"><button onclick="window.print()">Print / Save as PDF</button></div><div class="notice">{status_note}. Human review of facts, references, language, and layout is required.</div><h1>{title}</h1><div class="sub">{html.escape(p['topic'])}<br>{html.escape(LANGUAGES.get(p['language'],{}).get('name',p['language']))} · Target: {p['target_pages']} pages</div>{''.join(chapter_html)}<div class="chapter"><h2>Quality review checklist</h2><p>Check factual accuracy, source validity, completeness, language quality, right-to-left shaping, page count, image/table requirements, and copyright permissions before publication.</p></div></body></html>'''


class Handler(BaseHTTPRequestHandler):
    server_version = "ZEROBOOK/1.0"

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args), flush=True)

    def send_bytes(self, status, data, content_type="application/json; charset=utf-8", headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def json(self, status, payload):
        self.send_bytes(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length > MAX_BODY:
            raise ValueError("Request body is too large")
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8"))

    def authorized(self):
        # Fail closed for state-changing endpoints until a password is configured.
        if not ADMIN_PASSWORD:
            self.json(503, {"detail": "لومړی په کوربه کې ADMIN_PASSWORD د Environment Variable په توګه وټاکئ."})
            return False
        supplied = self.headers.get("X-Admin-Key", "")
        if not secrets.compare_digest(supplied, ADMIN_PASSWORD):
            self.json(401, {"detail": "د مدیر رمز ناسم دی یا نه دی ورکړل شوی."})
            return False
        return True

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Admin-Key")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path == "/":
            return self.send_bytes(200, HTML_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        if path == "/health":
            return self.json(200, {"status": "ok", "version": VERSION, "database": "sqlite", "admin_configured": bool(ADMIN_PASSWORD), "ai_configured": bool(OLLAMA_URL or (LLM_API_URL and LLM_MODEL))})
        if path == "/api/discover":
            qs = urllib.parse.parse_qs(parsed.query)
            q = (qs.get("q") or [""])[0].strip()
            limit = (qs.get("limit") or ["10"])[0]
            if len(q) < 2:
                return self.json(400, {"detail": "Search query must contain at least 2 characters"})
            try:
                return self.json(200, discover_sources(q, limit))
            except Exception as exc:
                return self.json(502, {"detail": str(exc)})
        if path == "/api/projects":
            if not self.authorized(): return
            with DB_LOCK:
                con = db()
                try:
                    rows = [dict(r) for r in con.execute("SELECT * FROM projects ORDER BY created_at DESC")]
                finally:
                    con.close()
            return self.json(200, {"projects": [public_project(p) for p in rows]})
        if path.startswith("/api/projects/") and path.endswith("/print"):
            pid = path.split("/")[3]
            p = get_project(pid)
            if not p: return self.json(404, {"detail": "Project not found"})
            if p["approval"] != "approved": return self.json(403, {"detail": "کتاب باید له انساني ارزونې او منظورۍ تېر شي."})
            return self.send_bytes(200, render_book(p, True).encode("utf-8"), "text/html; charset=utf-8")
        if path.startswith("/api/projects/"):
            if not self.authorized(): return
            pid = path.split("/")[3]
            p = get_project(pid)
            if not p: return self.json(404, {"detail": "Project not found"})
            pview = public_project(p)
            pview["sources"] = json.loads(p.get("sources_json") or "[]")
            pview["chapters"] = json.loads(p.get("chapters_json") or "[]")
            pview["preview_html"] = render_book(p)
            return self.json(200, pview)
        return self.json(404, {"detail": "Not found"})

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if not self.authorized(): return
        try:
            data = self.read_json()
        except Exception as exc:
            return self.json(400, {"detail": "ناسم JSON: " + str(exc)})
        if path == "/api/projects":
            title = str(data.get("title", "")).strip()
            topic = str(data.get("topic", "")).strip()
            language = data.get("language", "ps")
            pages = int(data.get("target_pages", 150))
            audience = str(data.get("audience", "General readers"))[:300]
            if len(title) < 2 or len(topic) < 3: return self.json(400, {"detail": "عنوان او تفصیلي موضوع ولیکئ."})
            if language not in LANGUAGES: return self.json(400, {"detail": "Language must be ps, fa, or en"})
            if not 150 <= pages <= 200: return self.json(400, {"detail": "هدف باید له ۱۵۰ تر ۲۰۰ مخونو وي."})
            pid = uuid.uuid4().hex[:10]
            now = now_iso()
            with DB_LOCK:
                con = db()
                try:
                    con.execute("INSERT INTO projects (id,title,topic,language,target_pages,audience,status,approval,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                                (pid,title,topic,language,pages,audience,"draft","pending",now,now))
                    con.commit()
                finally: con.close()
            return self.json(201, {"id": pid, "title": title, "status": "draft"})
        match = re.fullmatch(r"/api/projects/([a-f0-9]+)/sources", path)
        if match:
            pid = match.group(1); p = get_project(pid)
            if not p: return self.json(404, {"detail": "Project not found"})
            src = data.get("source")
            if not isinstance(src, dict) or not src.get("title"): return self.json(400, {"detail": "Valid source object required"})
            sources = json.loads(p.get("sources_json") or "[]")
            if not any(x.get("title") == src.get("title") for x in sources): sources.append(src)
            update_project(pid, sources_json=json.dumps(sources[:100], ensure_ascii=False))
            return self.json(200, {"source_count": len(sources)})
        match = re.fullmatch(r"/api/projects/([a-f0-9]+)/generate", path)
        if match:
            pid = match.group(1); p = get_project(pid)
            if not p: return self.json(404, {"detail": "Project not found"})
            if p["status"] == "generating": return self.json(409, {"detail": "دا پروژه لا د تولید په حال کې ده."})
            if not (OLLAMA_URL or (LLM_API_URL and LLM_MODEL)):
                return self.json(503, {"detail": "AI خدمت نشته. د AI provider URL او model باید د Environment Variables له لارې تنظیم شي."})
            update_project(pid, status="generating", approval="pending", progress=1, error="", chapters_json="[]")
            threading.Thread(target=generate_project, args=(pid,), daemon=True).start()
            return self.json(202, {"status": "generating", "id": pid})
        match = re.fullmatch(r"/api/projects/([a-f0-9]+)/approval", path)
        if match:
            pid = match.group(1); p = get_project(pid)
            if not p: return self.json(404, {"detail": "Project not found"})
            approved = bool(data.get("approved"))
            if approved and p["status"] != "review": return self.json(409, {"detail": "کتاب باید لومړی د تولید له پړاو څخه بشپړ او د کتنې حالت ته ورسېږي."})
            update_project(pid, approval="approved" if approved else "changes_requested",
                           status="approved" if approved else "needs_revision",
                           reviewer_note=str(data.get("note", ""))[:2000])
            return self.json(200, {"id": pid, "approval": "approved" if approved else "changes_requested"})
        return self.json(404, {"detail": "Not found"})


def main():
    init_db()
    print(f"{APP_NAME} {VERSION} listening on {HOST}:{PORT}", flush=True)
    print("Set ADMIN_PASSWORD in the hosting environment before using admin actions.", flush=True)
    if not (OLLAMA_URL or (LLM_API_URL and LLM_MODEL)):
        print("AI provider not configured: research discovery and dashboard will work; book generation will be disabled.", flush=True)
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    server.serve_forever()

if __name__ == "__main__":
    main()
