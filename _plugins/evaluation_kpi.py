#!/usr/bin/env python3
"""KPI aggregation; standard library only. Input/output: JSON over stdin/stdout."""
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import unquote, urlsplit

TYPES = ("international_conference", "journal", "other")
STATUSES = ("published", "presented", "accepted", "submitted", "preprint", "withdrawn")
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s<>]+", re.I)


def normalized(s):
    return unicodedata.normalize("NFKC", str(s or "")).casefold().strip()


def key(s):
    return "".join(c for c in normalized(s) if c.isalnum())


def ym(s):
    m = re.fullmatch(r"(\d{4})-(\d{1,2})(?:-\d{2})?", str(s or ""))
    if not m or not 1900 <= int(m[1]) <= 2200 or not 1 <= int(m[2]) <= 12:
        raise ValueError(f"Invalid year/month: {s!r}")
    if len(str(s)) == 10:
        date.fromisoformat(str(s))
    return int(m[1]) * 12 + int(m[2]) - 1


def fiscal(y, m):
    return y if m >= 4 else y - 1


def date_key(d):
    return d.year * 12 + d.month - 1


def record_month(r):
    if r.get("kpi_date"):
        k = ym(r["kpi_date"])
        return k // 12, k % 12 + 1
    y, m = int(r["year"]), int(r["month"])
    if not 1900 <= y <= 2200 or not 1 <= m <= 12:
        raise ValueError("Invalid year/month")
    return y, m


def safe_url(s):
    if not isinstance(s, str):
        return ""
    try:
        u = urlsplit(s.strip())
        if u.scheme.lower() in ("http", "https") and u.hostname and not u.username and not u.password:
            return s.strip()
    except ValueError:
        pass
    return ""


def links(r):
    vals = r.get("links")
    if not isinstance(vals, list):
        return []
    return [x for x in vals if isinstance(x, dict) and safe_url(x.get("url"))]


def doi(r):
    candidates = [r.get("doi")]
    for x in links(r):
        u = x["url"]
        if urlsplit(u).hostname in ("doi.org", "dx.doi.org") or normalized(x.get("label")) == "doi":
            candidates.append(u)
    for candidate in candidates:
        if not isinstance(candidate, str):
            continue
        m = DOI_RE.search(unquote(candidate))
        if m:
            # URL parameters are not part of a DOI URL.
            return m.group(0).split("?", 1)[0].split("#", 1)[0].rstrip(".,;").lower()
    return ""


def paper_url(r, d):
    if d:
        return "https://doi.org/" + d
    return next((safe_url(x["url"]) for x in links(r)), "")


def compile_faculty(config):
    out, aliases = [], {}
    seen = set()
    for f in config.get("faculty", []):
        ident = str(f["id"])
        if not ident or ident in seen:
            raise ValueError(f"Duplicate faculty ID: {ident}")
        seen.add(ident)
        start = ym(f["start"])
        end = ym(f["end"]) if f.get("end") else 10**9
        if end < start:
            raise ValueError(f"End precedes start: {ident}")
        names = {key(f["name"])} | {key(x) for x in f.get("aliases", [])}
        if "" in names:
            raise ValueError(f"Empty alias: {ident}")
        for alias in names:
            if alias in aliases and aliases[alias] != ident:
                raise ValueError(f"Ambiguous faculty alias: {alias}")
            aliases[alias] = ident
        out.append((ident, f["name"], start, end, names))
    if not out:
        raise ValueError("No dedicated-faculty roster")
    return out


def classify(r, patterns):
    if r.get("kpi_type") is not None:
        return r["kpi_type"] if r["kpi_type"] in TYPES else "unknown"
    v = str(r.get("proceedings_title") or "")
    matched = [kind for kind in TYPES if any(re.search(p, v, re.I) for p in patterns.get(kind, []))]
    return matched[0] if len(matched) == 1 else "unknown"


def status(r):
    explicit = r.get("kpi_status")
    if explicit is not None:
        return explicit if explicit in STATUSES else "unknown"
    v = normalized(r.get("proceedings_title"))
    if re.search(r"\b(?:withdrawn|retracted)\b|撤回", v):
        return "withdrawn"
    if re.search(r"\b(?:submitted|under review)\b|投稿中", v):
        return "submitted"
    if re.search(r"\bpreprint\b|プレプリント", v):
        return "preprint"
    if re.search(r"\baccepted\b|採択済|採録済", v):
        return "accepted"
    if re.search(r"\b(?:to appear|forthcoming)\b|掲載予定", v):
        return "unknown"  # acceptance not established merely by forthcoming
    return "published"



def aggregate_events(records, years, today):
    """Count official numbered center events from the existing events collection."""
    seen = set()
    buckets = {y: {"meeting": [], "seminar": []} for y in years}
    audit = []
    for r in sorted(records, key=lambda x: str(x.get("path", ""))):
        path = str(r.get("path") or "")
        title = str(r.get("title") or "").strip()
        t = normalized(title)
        explicit = r.get("kpi_event_type")
        if explicit is not None:
            if explicit not in ("meeting", "seminar", "other"):
                audit.append({"path": path, "reason": "unknown_event_type"})
                continue
            kind = explicit
        elif re.search(r"\d{4}年度\s*第\s*\d+回ハンズオンセミナー", t):
            kind = "seminar"
        elif re.search(r"次世代言語科学研究センター.*第\s*\d+回研究会", t):
            kind = "meeting"
        else:
            kind = "other"
        if kind == "other" or r.get("hidden") is True or r.get("published") is False:
            continue
        state = normalized(r.get("kpi_event_status"))
        if state and state not in ("held", "scheduled", "cancelled", "canceled", "postponed"):
            audit.append({"path":path,"reason":"unknown_event_status"})
            continue
        if state in ("cancelled", "canceled", "postponed", "scheduled") or re.search(r"中止|延期|cancelled|canceled|postponed", t):
            continue
        try:
            event_date = date.fromisoformat(str(r.get("event_date") or ""))
        except ValueError:
            audit.append({"path":path,"reason":"invalid_event_date"})
            continue
        fy = fiscal(event_date.year, event_date.month)
        if event_date > today or fy not in buckets or event_date < date(2024, 8, 1):
            continue
        if not title:
            audit.append({"path":path,"reason":"missing_event_title"})
            continue
        ident = str(r.get("kpi_event_id") or "").strip()
        identity = (kind, ident) if ident else (kind, event_date.isoformat(), key(title))
        if identity in seen:
            audit.append({"path":path,"reason":"duplicate_event"})
            continue
        url = str(r.get("url") or "")
        # Jekyll provides a site-relative permalink. Never render an external event URL.
        if not url.startswith("/events/") or url.startswith("//"):
            audit.append({"path":path,"reason":"invalid_event_url"})
            continue
        seen.add(identity)
        buckets[fy][kind].append({
            "title": title,
            "excerpt": str(r.get("excerpt") or ""),
            "date": event_date.isoformat(),
            "url": url,
            "path": path,
        })
    for y in years:
        for items in buckets[y].values():
            items.sort(key=lambda e: (e["date"], e["title"]))
    return buckets, audit

def aggregate(payload):
    today = date.fromisoformat(payload["as_of"])
    now, current_fy = date_key(today), fiscal(today.year, today.month)
    faculty = compile_faculty(payload["faculty"])
    patterns = payload["venues"]
    for kind in TYPES:
        for v in patterns.get(kind, []):
            re.compile(v, re.I)  # fail loudly for invalid configuration
    first_fy = int(payload.get("first_fy", 2024))
    if current_fy < first_fy:
        raise ValueError("As-of date precedes center establishment")
    records = payload["records"]
    stats = {y: {"fy": y, "registered": 0, "conference": 0, "journal": 0, "accepted": 0,
                 "total": 0, "needs_review": 0, "future_accepted": 0, "entries": []}
             for y in range(first_fy, current_fy + 1)}
    audit, eligible = [], []

    def rejected(path, reason, fy=None, title="", review=False):
        audit.append({"path": path, "fy": fy, "title": title, "reason": reason})
        if review and fy in stats:
            stats[fy]["needs_review"] += 1

    for r in records:
        path, title = str(r.get("path") or ""), str(r.get("title") or "").strip()
        try:
            y, m = record_month(r)
        except (KeyError, ValueError, TypeError):
            rejected(path, "invalid_date", title=title, review=True)
            continue
        fy, month = fiscal(y, m), y * 12 + m - 1
        if fy not in stats:
            rejected(path, "outside_reporting_period", fy, title)
            continue
        st = stats[fy]
        st["registered"] += 1
        if r.get("hidden") is True or r.get("published") is False:
            rejected(path, "not_public", fy, title)
            continue
        if not title:
            rejected(path, "missing_title", fy, title, True)
            continue
        a = r.get("authors")
        if not isinstance(a, list) or not a or any(not isinstance(n, str) for n in a):
            rejected(path, "invalid_authors", fy, title, True)
            continue
        author_keys = {key(n) for n in a}
        matched_any = [f for f in faculty if author_keys & f[4]]
        active = [f for f in matched_any if f[2] <= month <= f[3] and f[2] <= now]
        # For anticipated conference publications, the author must already be appointed
        # as of the build's date, not only by the future conference date.
        if not active:
            rejected(path, "outside_faculty_appointment" if matched_any else "no_dedicated_faculty", fy, title)
            continue
        kind = classify(r, patterns)
        if kind == "unknown":
            rejected(path, "unknown_type", fy, title, True)
            continue
        if kind == "other":
            rejected(path, "other_type", fy, title)
            continue
        state = status(r)
        if state == "unknown":
            rejected(path, "unknown_status", fy, title, True)
            continue
        if state in ("submitted", "preprint", "withdrawn"):
            rejected(path, state, fy, title)
            continue
        if state == "accepted" and kind != "international_conference":
            rejected(path, "journal_not_published", fy, title)
            continue
        if kind == "journal" and state != "published":
            rejected(path, "journal_not_published", fy, title)
            continue
        if month > now and state != "accepted":
            rejected(path, "future_not_accepted", fy, title)
            continue
        d = doi(r)
        ident = str(r.get("kpi_id") or "").strip()
        eligible.append({
            "path": path, "title": title, "venue": str(r.get("proceedings_title") or ""),
            "authors": a, "year": y, "month": m, "fy": fy,
            "month_key": month, "kind": kind, "state": state, "doi": d,
            "url": paper_url(r, d), "title_key": key(title), "explicit_id": ident,
        })

    # Union-find on DOI, normalized title, and optional explicit kpi_id.
    # Authors sharing a title are not automatically assumed to be different works.
    # Distinct explicit kpi_id values prevent title-only merging; DOI identity always prevails.
    parent = list(range(len(eligible)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(i, j):
        u, v = root(i), root(j)
        if u != v:
            parent[v] = u

    indices = defaultdict(list)
    for i, e in enumerate(eligible):
        for typ, val in (("doi", e["doi"]), ("id", e["explicit_id"]), ("title", e["title_key"])):
            if val:
                indices[(typ, val)].append(i)
    for (typ, _), idxs in indices.items():
        for i in idxs[1:]:
            if typ == "title":
                # If explicit IDs conflict, keep distinct works (unless DOI or ID matches).
                explicit = {eligible[j]["explicit_id"] for j in idxs if eligible[j]["explicit_id"]}
                if len(explicit) > 1:
                    continue
            join(idxs[0], i)
    groups = defaultdict(list)
    for i in range(len(eligible)):
        groups[root(i)].append(eligible[i])
    for group in groups.values():
        fyear = min(e["fy"] for e in group)
        # Use the earliest credited fiscal year. Prefer published/presented
        # information over accepted in that fiscal year.
        chosen = min(group, key=lambda e: (e["fy"], e["state"] == "accepted", e["month_key"], -len(e["authors"]), not bool(e["doi"]), e["path"]))
        if len({e["kind"] for e in group}) > 1:
            for e in group:
                rejected(e["path"], "conflicting_duplicate_types", e["fy"], e["title"], True)
            continue
        assert fyear == chosen["fy"]
        st = stats[fyear]
        for e in group:
            if e is not chosen:
                rejected(e["path"], "duplicate", e["fy"], e["title"])
        if chosen["kind"] == "international_conference":
            st["conference"] += 1
            st["accepted"] += int(chosen["state"] == "accepted")
            st["future_accepted"] += int(chosen["state"] == "accepted" and chosen["month_key"] > now)
        else:
            st["journal"] += 1
        st["total"] += 1
        st["entries"].append({k: v for k, v in chosen.items() if k not in ("title_key", "explicit_id", "month_key")})

    events, event_audit = aggregate_events(payload.get("events", []), stats, today)
    years = [stats[y] for y in sorted(stats, reverse=True)]
    for st in years:
        st["meetings"] = events[st["fy"]]["meeting"]
        st["seminars"] = events[st["fy"]]["seminar"]
        st["meeting_count"] = len(st["meetings"])
        st["seminar_count"] = len(st["seminars"])
    for st in years:
        st["entries"].sort(key=lambda e: (-e["year"], -e["month"], e["title"]))

        assert st["total"] == st["conference"] + st["journal"]
    cumulative = {k: sum(s[k] for s in years) for k in
                  ("registered", "conference", "journal", "accepted", "future_accepted", "total", "needs_review", "meeting_count", "seminar_count")}
    return {"as_of": today.isoformat(), "years": years, "cumulative": cumulative,
            "event_audit": event_audit, "audit": audit, "audit_summary": dict(Counter(a["reason"] for a in audit)),
            "records_total": len(records),
            "review_total": sum(1 for row in audit if row["reason"] in {"unknown_type", "unknown_status", "invalid_date", "invalid_authors", "missing_title", "conflicting_duplicate_types"})}


if __name__ == "__main__":
    try:
        json.dump(aggregate(json.load(sys.stdin)), sys.stdout, ensure_ascii=False)
    except Exception as exc:
        print("Activity KPI aggregation failed: " + str(exc), file=sys.stderr)
        raise
