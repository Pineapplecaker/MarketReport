"""Build the MarketReport static website from dated Markdown files."""
from pathlib import Path
from datetime import date
import html
import json
import re
import shutil

import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
MARKETS = [
    ("TAIEX", "台灣加權"), ("DJI", "道瓊工業"),
    ("SPX", "標普 500"), ("IXIC", "那斯達克"), ("SOX", "費城半導體"),
]
NUM = re.compile(r"^([0-9][\d,]*(?:\.\d+)?)")
PCT = re.compile(r"([+＋−－-]?\s*\d+(?:\.\d+)?)\s*[%％]")
DAY = re.compile(r"(?<!\d)(?:(\d{4})[-/])?(\d{1,2})[-/](\d{1,2})(?!\d)")


def clean(s):
    return s.replace("**", "").replace("__", "").strip()


def key_for(label):
    s = re.sub(r"\s+", "", clean(label)).lower()
    if re.match(r"^(台股(?:加權)?|台灣加權|加權指數|加權收盤)(?:[\d/年月日點（(盤中收盤上午午後夜]*|)$", s):
        return "TAIEX"
    if re.match(r"^(台股(?:加權)?|加權指數|加權收盤)(?:$|[（(]|\d{1,2}/\d{1,2}|盤中|收盤)", s):
        return "TAIEX"
    if re.match(r"^(道瓊(?:工業(?:指數)?)?|djia?)(?:$|[（(]|\d)", s):
        return "DJI"
    if re.match(r"^(s&p500|標普500|標準普爾500)(?:$|[（(]|\d)", s):
        return "SPX"
    if re.match(r"^(那斯達克(?:綜合指數)?|納斯達克(?:綜合指數)?|nasdaq)(?:$|[（(]|\d)", s):
        return "IXIC"
    if re.match(r"^(費半|費城半導體(?:指數)?|sox)(?:$|[（(]|\d)", s):
        return "SOX"
    return None


def markdown_tables(raw):
    lines = raw.splitlines()
    i = 0
    while i + 1 < len(lines):
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|\s*:?-{2,}", lines[i+1]):
            def split(line):
                return [clean(x) for x in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            header = split(lines[i])
            i += 2
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(split(lines[i]))
                i += 1
            yield header, rows
        else:
            i += 1


def date_from(s, report_date):
    m = DAY.search(s)
    if not m:
        return None
    yr = int(m[1] or report_date[:4])
    try:
        d = date(yr, int(m[2]), int(m[3]))
        if not m[1] and d.isoformat() > report_date:
            d = d.replace(year=yr-1)
        return d.isoformat() if d.isoformat() <= report_date else None
    except ValueError:
        return None


def extract_market(raw, report_date):
    """Extract only explicitly labeled index rows; never calculate or infer a missing quote."""
    found, closing = {}, {}
    for headers, rows in markdown_tables(raw):
        if not headers or not any(k in headers[0] for k in ("市場", "指標", "指數")):
            continue
        # Do not accidentally parse opinion, industry, or weekly-only tables.
        if not any(any(k in h for k in ("收盤", "盤後", "點位", "數值", "漲跌")) for h in headers[1:]):
            continue
        time_col = next((i for i,h in enumerate(headers) if i and any(k in h for k in ("日期", "時點", "時間"))), None)
        value_col = next((i for i,h in enumerate(headers) if i and any(k in h for k in ("收盤", "盤後", "點位", "數值")) and "週漲跌" not in h), None)
        change_col = next((i for i,h in enumerate(headers) if i and "漲跌" in h and "週" not in h and i != value_col), None)
        if value_col is None:
            continue
        header_time = headers[value_col]
        last_time = ""
        for idx, row in enumerate(rows):
            if len(row) <= value_col:
                continue
            label = row[0]
            key = key_for(label)
            if not key:
                continue
            vm = NUM.match(row[value_col])
            if not vm:
                continue
            val = vm[1]
            tim = row[time_col] if time_col is not None and len(row)>time_col else ""
            if tim == "同上":
                tim = last_time
            elif tim:
                last_time = tim
            if not tim:
                tim = header_time if DAY.search(header_time) else ""
            if not tim and key == "TAIEX" and "加權收盤" in label:
                tim = report_date+" 收盤"
            if not tim and DAY.search(label):
                tim = label
            if not tim and "前一交易日" in header_time:
                tim = "前一交易日收盤"
            if not tim:
                tim = "報表所列行情"
            chgtext = row[change_col] if change_col is not None and len(row)>change_col else row[value_col][vm.end():]
            if key == "TAIEX" and label.startswith("加權收盤") and not PCT.search(chgtext):
                for following in rows[idx+1:idx+4]:
                    if following and following[0] == "漲跌幅" and len(following)>1:
                        chgtext = following[1]
                        break
            pct = PCT.search(chgtext)
            change = ""
            amount = None
            if pct:
                try:
                    amount = float(pct[1].replace("＋","+").replace("−","-").replace("－","-").replace(" ",""))
                    change = f"{amount:+.2f}%"
                except ValueError:
                    pass
            elif change_col is not None and re.fullmatch(r"[+＋−－-]?\s*[\d,.]+\s*點", chgtext):
                change = chgtext
            # A range is not a single quote. Don't promote ambiguous ranges.
            if re.match(r"\s*[～~–—-]\s*\d", row[value_col][vm.end():]) or (pct and re.search(r"[～~–—]", chgtext)):
                continue
            direction = "up" if (amount is not None and amount>0) or change.startswith(("+","＋")) else "down" if (amount is not None and amount<0) or change.startswith(("-","−","－")) else "flat"
            stamp = tim
            if key == "TAIEX" and re.search(r"\d{1,2}:\d{2}", tim) and "盤中" not in tim:
                stamp += " 盤中"
            elif key == "TAIEX" and "收盤" in label and "收盤" not in tim:
                stamp += " 收盤"
            is_close = key=="TAIEX" and ("收盤" in label or "收盤" in tim or "盤後" in header_time) and not re.search(r"盤中|上午|\d{1,2}:\d{2}",label+" "+tim)
            dt = date_from(tim+" "+label,report_date)
            if is_close and dt:
                closing[dt] = float(val.replace(",",""))
            # Prefer a same-day close over an earlier intraday row; otherwise first labeled quote.
            quote = dict(key=key,name=dict(MARKETS)[key],value=val,change=change,amount=amount,direction=direction,stamp=stamp,close=is_close,asof=dt)
            if key not in found or (key=="TAIEX" and is_close and dt==report_date and not found[key]["close"]):
                found[key] = quote
    return [found[k] for k,_ in MARKETS if k in found], closing


def plain(s):
    s=re.sub(r"\[([^\]]+)\]\([^)]*\)",r"\1",s)
    return re.sub(r"[*_\x60]", "", s).strip()


def snippet(raw):
    sections = re.split(r"^##\s+", raw, flags=re.M)
    candidates = []
    for i, section in enumerate(sections[1:]):
        heading, _, body = section.partition("\n")
        if i>2 or not re.search(r"摘要|市場|盤勢|盤況|台美",heading):
            continue
        for line in body.splitlines():
            line=plain(line)
            if len(line)>=35 and not line.startswith(("|","-","#", "來源","資料來源","公開來源","盤中觀察")):
                candidates.append(line)
        if candidates:
            break
    return (candidates[0][:145]+("…" if len(candidates[0])>145 else "")) if candidates else ""


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST/"reports").mkdir(parents=True)
    shutil.copytree(ROOT/"assets", DIST/"assets")
    env = Environment(loader=FileSystemLoader(ROOT/"templates"),autoescape=select_autoescape(["html"]))
    items = []
    closes = {}
    for p in sorted((ROOT/"reports").glob("*.md"), reverse=True):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",p.stem):
            continue
        raw = p.read_text(encoding="utf-8")
        if not raw.strip():
            raise ValueError(f"Empty report: {p.name}")
        title = next((s[2:].strip() for s in raw.splitlines() if s.startswith("# ")),p.stem)
        markets, historical = extract_market(raw,p.stem)
        for day,value in historical.items():
            closes.setdefault(day,value)
        md = re.sub(r"\A\s*# [^\n]+\n?", "", raw, count=1)
        # Raw HTML is not part of the report format; preserve it only as text.
        safe=md.replace("<","&lt;").replace(">","&gt;")
        safe=re.sub(r"\]\(\s*(?:javascript|data|vbscript):[^)]*\)","](#)",safe,flags=re.I)
        renderer=markdown.Markdown(extensions=["tables","fenced_code","sane_lists","toc"],extension_configs={"toc":{"toc_depth":"2-3","slugify":lambda value,separator: re.sub(r"[^\w\-]+",separator,value,flags=re.U).strip(separator).lower()}})
        body=renderer.convert(safe)
        sections=[dict(id=x["id"],name=html.unescape(x["name"])) for x in renderer.toc_tokens]
        note = next((line.strip("- ").strip() for line in md.splitlines()[:12] if line.strip() and not line.startswith("#") and ("資料截止" in line or "資料截至" in line or "台灣時間" in line or "台灣日期" in line)), "")
        item=dict(date=p.stem,title=title,url=f"reports/{p.stem}.html",text=raw,summary=snippet(raw),markets=markets,sections=sections,note=plain(note)[:240],limited=bool(re.search(r"有限版本|部分來源不足|未完整讀取|未完整掃描",raw)),body=body)
        items.append(item)
        shutil.copyfile(p,DIST/"reports"/p.name)
    if not items:
        raise ValueError("No dated reports")
    for idx,item in enumerate(items):
        newer=items[idx-1] if idx else None
        older=items[idx+1] if idx+1<len(items) else None
        (DIST/item["url"]).write_text(env.get_template("report.html").render(item=item,base="../",newer=newer,older=older),encoding="utf-8")
    trend=[dict(date=d,value=closes[d]) for d in sorted(closes)[-12:]]
    for name in ("index.html","archive.html"):
        (DIST/name).write_text(env.get_template("index.html").render(items=items,base="./",archive=name=="archive.html",trend=trend),encoding="utf-8")
    (DIST/"search-index.json").write_text(json.dumps([{k:item[k] for k in ("date","title","url","text")} for item in items],ensure_ascii=False),encoding="utf-8")
    for item in items:
        assert (DIST/item["url"]).stat().st_size>0
    print(f"Built {len(items)} reports; {len(trend)} dated Taiwan close observations")


if __name__ == "__main__":
    build()
