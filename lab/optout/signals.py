"""AI opt-out signal detection, shared by Phase A (Common Crawl captures) and Phase B (live scan).

Pure functions, no network. Robots matching follows RFC 9309: a crawler obeys the group whose user-agent
line matches its product token (case-insensitive), else the `*` group; groups naming the same agent merge;
the longest matching rule wins and Allow wins a tie.
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
BOTS = json.load(open(os.path.join(HERE, "..", "..", "shared", "bots.json"), encoding="utf-8"))
TRAINING = [b["name"] for b in BOTS if b["kind"] == "training"]
ANSWER = [b["name"] for b in BOTS if b["kind"] == "answer"]
SEARCH = ["Googlebot", "bingbot"]
PROBE = "/pa-optout-probe/page.html"  # an ordinary deep path: blocked here and at / means a full block


def parse_robots(text):
    """-> list of (agents set lowercased, rules [(allow bool, path)]), plus content-signal lines."""
    groups, signals = [], []
    agents, rules, in_rules = set(), [], False
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, val = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key in ("user-agent", "useragent", "user agent"):
            if in_rules:
                groups.append((agents, rules))
                agents, rules, in_rules = set(), [], False
            agents.add(val.split("/", 1)[0].strip().lower())  # "GPTBot/1.1" -> "gptbot"
        elif key in ("allow", "disallow"):
            in_rules = True
            if agents:
                rules.append((key == "allow", val))
        elif key == "content-signal":
            signals.append(val.lower())
    if agents:
        groups.append((agents, rules))
    return groups, signals


def _rx(path):
    end = path.endswith("$")
    body = re.escape(path[:-1] if end else path).replace(r"\*", ".*")
    return re.compile(body + ("$" if end else ""))


def allowed(rules, path):
    best, verdict = -1, True
    for allow, p in rules:
        if not p:  # empty Disallow allows everything
            continue
        if _rx(p).match(path) and (len(p) > best or (len(p) == best and allow)):
            best, verdict = len(p), allow
    return verdict


def rules_for(groups, token):
    """Rules that apply to `token`, and whether they came from a group naming it (True) or from `*` (False)."""
    t = token.lower()
    named = [r for a, rs in groups if t in a for r in rs]
    if any(t in a for a, _ in groups):
        return named, True
    return [r for a, rs in groups if "*" in a for r in rs], False


def robots_signals(text):
    """Every robots-level signal for one robots.txt body."""
    groups, cs = parse_robots(text)
    out = {"allowlist": False, "bots_full": [], "bots_full_with_star": [], "bots_partial": [], "answer_full": [], "star_full": False, "content_signal_ai_train_no": False,
           "content_signal_any": bool(cs), "named_training": []}
    star = [r for a, rs in groups if "*" in a for r in rs]
    out["star_full"] = bool(star) and not allowed(star, "/") and not allowed(star, PROBE)
    for name in TRAINING + ANSWER:
        rules, named = rules_for(groups, name)
        if not named:
            continue
        full = not allowed(rules, "/") and not allowed(rules, PROBE)
        if name in TRAINING:
            out["named_training"].append(name)
            if full and all("*" in a for a, _ in groups if name.lower() in a):
                out["bots_full_with_star"].append(name)  # same group as `*`: a whole-site block, not an AI choice
            elif full:
                out["bots_full"].append(name)
            else:
                # partial: the bot's own group shuts something the * group leaves open (a deliberate extra limit)
                own = [r for a, rs in groups if name.lower() in a and "*" not in a for r in rs]
                if any(not al and p and allowed(star, p.rstrip("$").replace("*", "x") or "/") for al, p in own):
                    out["bots_partial"].append(name)
        elif full:
            out["answer_full"].append(name)
    # allowlist file: everything not named is shut out (`*` full block) while a search engine is let in by
    # name. Unnamed AI training bots are blocked, search is not: an AI opt-out by default, not a hidden site.
    search_ok = []
    for se in SEARCH:
        rules, named = rules_for(groups, se)
        if named and allowed(rules, "/"):
            search_ok.append(se)
    out["allowlist"] = out["star_full"] and bool(search_ok)
    out["content_signal_ai_train_no"] = any(re.search(r"ai-train\s*=\s*no", s) for s in cs)
    return out


# Platform-generated robots.txt templates. A match means the rule came from a platform setting or a CDN
# feature, not from a line the site owner typed. Extended empirically in phase_a.py (templates seen on many hosts).
TEMPLATE_MARKERS = [
    ("cloudflare-managed", r"BEGIN Cloudflare Managed content|# As a condition of accessing this website, you agree to abide by the following\s*\n#\s*content signals"),
    ("squarespace", r"^# Squarespace Robots Txt"),
    ("wordpress.com", r"wordpress\.com|# This file was generated on .* by WordPress\.com|/wp-admin/\s*\n.*\n?Sitemap: https://[^/]+\.wordpress\.com"),
    ("yoast", r"# START YOAST BLOCK"),
    ("pixpa", r"^# Pixpa AI Robots Txt"),
    ("smugmug", r"apply to be allowlisted for crawling SmugMug"),
]


def template_of(text):
    for name, rx in TEMPLATE_MARKERS:
        if re.search(rx, text, re.I | re.M):
            return name
    return None


def normalize_robots(text, host=""):
    """Shape of a robots.txt with host names, sitemap URLs and comments removed (for template clustering)."""
    t = text.replace("\r\n", "\n").lower()
    t = re.sub(r"(?m)^\s*sitemap:.*$", "", t)
    t = re.sub(r"(?m)#.*$", "", t)
    if host:
        t = t.replace(host.lower(), "HOST")
    t = re.sub(r"https?://[^\s]+", "URL", t)
    return "\n".join(l.strip() for l in t.split("\n") if l.strip())


META_RX = re.compile(r"<meta\b[^>]*>", re.I)


def _attr(tag, name):
    m = re.search(name + r"""\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", tag, re.I)
    return (m.group(1) or m.group(2) or m.group(3) or "") if m else None


def html_signals(html, headers=None):
    """noai / noimageai (meta robots or X-Robots-Tag) and TDMRep tdm-reservation (meta or header)."""
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    head = html[:300000]
    metas = []
    for tag in META_RX.findall(head):
        n = (_attr(tag, "name") or _attr(tag, "http-equiv") or "").lower()
        metas.append((n, (_attr(tag, "content") or "").lower()))
    robots_meta = " ".join(c for n, c in metas if n in ("robots", "googlebot", "x-robots-tag") or n in (b.lower() for b in TRAINING))
    xrt = headers.get("x-robots-tag", "").lower()
    tdm_meta = any(n == "tdm-reservation" and c.strip() == "1" for n, c in metas)
    tdm_hdr = headers.get("tdm-reservation", "").strip() == "1"
    return {
        "meta_noai": bool(re.search(r"\bnoai\b", robots_meta)),
        "meta_noimageai": bool(re.search(r"\bnoimageai\b", robots_meta)),
        "xrt_noai": bool(re.search(r"\bnoai\b|\bnoimageai\b", xrt)),
        "tdm_meta": tdm_meta,
        "tdm_header": tdm_hdr,
        "meta_noindex": bool(re.search(r"\bnoindex\b|\bnone\b", robots_meta)),
    }


def ai_txt_optout(body):
    """Spawning ai.txt: counts only a real text file with at least one non-empty Disallow."""
    if not body.strip() or re.match(r"\s*<(!doctype|html)", body, re.I):
        return False
    return bool(re.search(r"(?im)^\s*disallow\s*:\s*\S", body))


def tdmrep_optout(body):
    """/.well-known/tdmrep.json: any entry with tdm-reservation 1."""
    try:
        j = json.loads(body)
    except (ValueError, TypeError):
        return False
    items = j if isinstance(j, list) else [j]
    return any(isinstance(r, dict) and str(r.get("tdm-reservation")) == "1" for r in items)
