"""Generate the SEO-friendly static home page (index.html), sitemap.xml and robots.txt
from curriculum/curriculum.json.

Usage:
    python3 scripts/build.py           # write files
    python3 scripts/build.py --check   # exit 1 if the files are out of date (used by CI)
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://espinovah.github.io/zero-french/"
REPO_URL = "https://github.com/espiNovah/zero-french"

TITLE = "Zéro French: Free Curriculum to Pass the TCF Canada"
DESCRIPTION = (
    "Learn French for free, from zero to TCF Canada success. "
    "Grammar, vocabulary, listening and speaking practice, with a real-world project every few lessons."
)
H1 = "Learn French, from zero to TCF Canada"
# The home page headline is French, with the English H1 under it and a respelling
# in the same style as the lessons (stressed syllable in capitals).
H1_FR = "De zéro au <em>TCF Canada</em>"
H1_SAY = "duh zay-ROH oh tay-say-EFF kah-nah-DAH"
LEAD = (
    "Zéro French is a free, open-source curriculum for passing the TCF Canada. "
    "Written lessons, the best free resources on the internet, and a practice project "
    "every few lessons to build real fluency."
)
# Same text for the page, with one phrase in guillemets. LEAD stays plain for JSON-LD.
LEAD_HTML = html.escape(LEAD).replace(
    "a practice project every few lessons",
    '<span class="guillemets">a practice project every few lessons</span>', 1)

# Level badge and optional NCLC marker for each path id. Unknown ids fall back to a number.
LEVELS = {
    "a1-basics": ("A1", None),
    "a2-survival-french": ("A2", None),
    "b1-independent": ("B1", None),
    "b2-advanced": ("B2", ("NCLC 7 target", "tag--goal")),
    "tcf-prep": ("TCF", ("The exam", "")),
    "b2-safety": ("B2+", ("NCLC 8–9", "")),
}

# "Where should I start?": what a learner might say about themselves, and the path it points to.
PLACEMENT = [
    ("I'm starting from zero, or I can't introduce myself yet.", "a1-basics"),
    ("I can introduce myself, but I can't talk about the past or deal with a landlord.", "a2-survival-french"),
    ("I get by day to day, but I can't defend an opinion or use the subjunctive.", "b1-independent"),
    ("I can give my opinion, but long arguments and fast radio debates lose me.", "b2-advanced"),
    ("I'm at B2 and my exam date is booked.", "tcf-prep"),
]

SKILLS = [("Listening", "compréhension orale", 699), ("Reading", "compréhension écrite", 699),
          ("Writing", "expression écrite", 20), ("Speaking", "expression orale", 20)]

FAQ = [
    ("Is Zéro French really free?",
     "Yes. Every lesson is free, and every linked resource is free to use. The only optional cost is a few dollars for premium practice tools, but free alternatives exist for everything."),
    ("Do I need any French experience to start?",
     "No. The A1 Basics path starts from zero: the French alphabet, pronunciation, greetings and basic sentence structure. If you already have some French, use the placement guide to find your level."),
    ("How long does it take to finish?",
     "The full curriculum covers roughly 600 hours of study, about 10 to 14 months at 10 to 15 hours a week. Your pace will depend on your starting level and the NCLC score you need."),
    ("What is the TCF Canada?",
     "The Test de connaissance du français pour le Canada is an official French proficiency test accepted by IRCC for Canadian immigration (Express Entry, PNP, citizenship). It tests listening, reading, writing and speaking."),
    ("How is Zéro French different from a course or an app?",
     "It follows the method of The Odin Project: one ordered path, written lessons that link the best free material instead of recording new lectures, and a practice project every few lessons that builds real-world skills."),
]

WHO = [
    ("Express Entry applicants", "Need NCLC 7+ in French to maximise CRS points for permanent residency."),
    ("PNP candidates", "Many Provincial Nominee Programs award extra points or require a minimum French level."),
    ("Citizenship applicants", "Need to demonstrate adequate French (or English) proficiency for Canadian citizenship."),
    ("Complete beginners", "The A1 path starts from zero — no prior French knowledge required."),
]

e = html.escape


def lesson_count(path):
    lessons = [l for s in path["sections"] for l in s["lessons"]]
    return len(lessons), sum(1 for l in lessons if l.get("project"))


def nclc7_minimums():
    """Read the NCLC 7 minimum scores from the TCF guide so the home page can't drift from it."""
    text = (ROOT / "curriculum" / "tcf.md").read_text(encoding="utf-8")
    found = dict(re.findall(r"^- (Listening|Reading|Writing|Speaking): \*\*(\d+)\*\*", text, re.M))
    if len(found) != 4 or "**50 points**" not in text:
        sys.exit("build.py: could not read the NCLC 7 minimums or the 50-point bonus from curriculum/tcf.md")
    return found


def json_ld(manifest):
    provider = {"@type": "Organization", "name": "Zéro French", "url": SITE_URL, "sameAs": [REPO_URL]}
    graph = [
        {"@type": "WebSite", "@id": SITE_URL + "#website", "url": SITE_URL, "name": "Zéro French",
         "description": DESCRIPTION, "inLanguage": "en"},
        {"@type": "Course", "@id": SITE_URL + "#course", "name": "Zéro French", "url": SITE_URL,
         "description": LEAD, "provider": provider, "isAccessibleForFree": True,
         "inLanguage": "en", "educationalLevel": "Beginner",
         "teaches": ["French grammar", "French vocabulary", "TCF Canada preparation",
                     "Listening comprehension", "Reading comprehension",
                     "Written expression", "Oral expression", "Québec French"],
         "hasPart": [{"@type": "Course", "name": p["title"], "description": p["description"],
                      "provider": provider, "isAccessibleForFree": True} for p in manifest["paths"]]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
    ]
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)


def render_index(manifest):
    paths = {p["id"]: p for p in manifest["paths"]}
    path_items = []
    for i, p in enumerate(manifest["paths"], start=1):
        total, projects = lesson_count(p)
        level, marker = LEVELS.get(p["id"], (f"{i:02d}", None))
        tag = ' <span class="tag optional">Elective</span>' if p.get("optional") else ""
        if marker:
            tag += f' <span class="tag {marker[1]}">{e(marker[0])}</span>'.replace('tag ">', 'tag">')
        path_items.append(f"""        <li><a class="path-card" href="#/paths/{p['id']}" data-path="{p['id']}">
          <span class="level" aria-hidden="true">{e(level)}</span>
          <div><h3>{e(p['title'])}{tag}</h3><p>{e(p['description'])}</p></div>
          <div class="meta"><span>{total} lessons · {projects} projects</span><div class="progress"><i></i></div></div>
        </a></li>""")
    placement = []
    for says, pid in PLACEMENT:
        if pid not in paths:
            sys.exit(f"build.py: PLACEMENT points to unknown path {pid!r}")
        placement.append(f"""        <li><a href="#/paths/{pid}">
          <span class="says"><span class="guillemets">{e(says)}</span></span>
          <span class="go">{e(paths[pid]['title'])} <i aria-hidden="true">→</i></span>
        </a></li>""")
    mins = nclc7_minimums()
    skills = "\n".join(
        f'          <li><strong>{mins[en]}<small>/ {top}</small></strong><span>{en}</span><span lang="fr">{fr}</span></li>'
        for en, fr, top in SKILLS)
    who = "\n".join(f'        <li><h3>{e(t)}</h3><p>{e(d)}</p></li>' for t, d in WHO)
    faq = "\n".join(f'        <details class="faq-item"><summary><h3>{e(q)}</h3></summary><p>{e(a)}</p></details>' for q, a in FAQ)
    first = manifest["paths"][0]
    total_lessons = sum(lesson_count(p)[0] for p in manifest["paths"])
    total_projects = sum(lesson_count(p)[1] for p in manifest["paths"])

    return f"""<!doctype html>
<!-- Generated by scripts/build.py from curriculum/curriculum.json. Edit the script, not this file. -->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(TITLE)}</title>
  <meta name="description" content="{e(DESCRIPTION)}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{SITE_URL}">
  <meta name="theme-color" content="#3056D3">
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Zéro French">
  <meta property="og:title" content="{e(TITLE)}">
  <meta property="og:description" content="{e(DESCRIPTION)}">
  <meta property="og:url" content="{SITE_URL}">
  <meta property="og:locale" content="en_US">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{e(TITLE)}">
  <meta name="twitter:description" content="{e(DESCRIPTION)}">
  <script type="application/ld+json">
{json_ld(manifest)}
  </script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&family=JetBrains+Mono:wght@400;700&family=Public+Sans:ital,wght@0,400..800;1,400..800&display=swap">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css" id="hljs-light">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css" id="hljs-dark">
  <link rel="stylesheet" href="assets/css/style.css">
  <script>
    // Theme: a saved choice wins, otherwise follow the system. Runs before paint to avoid a flash.
    (function () {{
      var KEY = "zerofrench-theme", mq = matchMedia("(prefers-color-scheme: dark)");
      function saved() {{ try {{ return localStorage.getItem(KEY); }} catch (e) {{ return null; }} }}
      function apply(t) {{
        document.documentElement.dataset.theme = t;
        document.getElementById("hljs-light").disabled = t === "dark";
        document.getElementById("hljs-dark").disabled = t !== "dark";
        var b = document.querySelector(".theme-toggle");
        if (b) b.setAttribute("aria-label", t === "dark" ? "Switch to light mode" : "Switch to dark mode");
      }}
      apply(saved() || (mq.matches ? "dark" : "light"));
      mq.addEventListener("change", function (ev) {{ if (!saved()) apply(ev.matches ? "dark" : "light"); }});
      document.addEventListener("DOMContentLoaded", function () {{
        document.getElementById("year").textContent = " " + new Date().getFullYear();
        // Back to top: scroll this page, don't change the route.
        document.querySelector(".to-top").addEventListener("click", function () {{
          var smooth = !matchMedia("(prefers-reduced-motion: reduce)").matches;
          window.scrollTo({{ top: 0, behavior: smooth ? "smooth" : "auto" }});
          document.getElementById("main").focus({{ preventScroll: true }});
        }});
        var b = document.querySelector(".theme-toggle");
        apply(document.documentElement.dataset.theme);
        b.addEventListener("click", function () {{
          var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
          try {{ localStorage.setItem(KEY, next); }} catch (e) {{}}
          apply(next);
        }});
      }});
    }})();
  </script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="topbar">
    <div class="container topbar-inner">
      <a class="brand" href="#/">Zéro French</a>
      <nav class="topnav" aria-label="Main">
        <a href="#/about" data-nav="about">About</a>
        <a href="#/tcf" data-nav="tcf">TCF Guide</a>
        <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
        <button class="theme-toggle" type="button" aria-label="Switch to dark mode">
          <svg class="icon-moon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>
          <svg class="icon-sun" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></g></svg>
        </button>
      </nav>
    </div>
  </header>

  <main id="main" class="container" tabindex="-1">
    <div id="home">
      <section class="hero">
        <div class="eyebrow"><span lang="fr">Gratuit · Libre</span> · Free &amp; open source</div>
        <h1><span class="fr" lang="fr">{H1_FR}</span><span class="en">{e(H1)}</span></h1>
        <p class="say"><span class="say-label">Say it</span><span>{e(H1_SAY)}</span></p>
        <p class="lead">{LEAD_HTML}</p>
        <div class="actions">
          <a class="btn" href="#/paths/{first['id']}">Start with {e(first['title'])} →</a>
          <a class="btn secondary" href="#/tcf">Read the TCF guide</a>
        </div>
      </section>

      <section class="target" aria-labelledby="target-title">
        <div class="target-head">
          <div class="eyebrow">Your target</div>
          <h2 id="target-title"><em>NCLC 7</em> in all four skills</h2>
        </div>
        <ul class="skills" aria-label="Minimum TCF Canada scores for NCLC 7">
{skills}
        </ul>
        <p class="target-foot">Minimum TCF Canada scores. NCLC 7 is the threshold for the Express Entry French bonus: <strong>up to 50 CRS points</strong>. <a href="#/tcf">How scoring works</a></p>
      </section>

      <section class="home-block" aria-labelledby="paths-title">
        <div class="section-head">
          <h2 class="section-title" id="paths-title">The path, level by level</h2>
          <span class="section-meta">{len(manifest['paths'])} levels · {total_lessons} lessons · {total_projects} practice projects</span>
        </div>
        <ol class="paths ladder">
{chr(10).join(path_items)}
        </ol>
      </section>

      <section class="home-block" aria-labelledby="start-title">
        <h2 class="section-title" id="start-title">Where should I start?</h2>
        <ul class="placement">
{chr(10).join(placement)}
        </ul>
      </section>

      <section class="home-block" aria-labelledby="who-title">
        <h2 class="section-title" id="who-title">Who it's for</h2>
        <ul class="who">
{who}
        </ul>
      </section>

      <section class="home-block" aria-labelledby="faq-title">
        <h2 class="section-title" id="faq-title">Frequently asked questions</h2>
        <div class="faq">
{faq}
        </div>
      </section>

      <section class="band" aria-labelledby="cta-title">
        <h2 id="cta-title" lang="fr">On commence\u202f?</h2>
        <p class="band-en">Shall we start?</p>
        <p>No sign-up and no fees. Open the first lesson and say your first French sentence this week.</p>
        <div class="actions">
          <a class="btn" href="#/paths/{first['id']}">Start with {e(first['title'])} →</a>
          <a class="btn secondary" href="{REPO_URL}" target="_blank" rel="noopener">GitHub ↗</a>
        </div>
      </section>
    </div>
  </main>

  <footer class="footer">
    <div class="container footer-inner">
      <p>©<span id="year"></span> Zéro French · Free &amp; open source · Inspired by <a href="https://www.theodinproject.com/" target="_blank" rel="noopener">The Odin Project</a> (not affiliated) · <a href="{REPO_URL}/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener">Contribute on GitHub</a></p>
      <button class="to-top" type="button">Back to top ↑</button>
    </div>
  </footer>

  <script src="https://cdnjs.cloudflare.com/ajax/libs/marked/12.0.2/marked.min.js" defer></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/dompurify/3.1.6/purify.min.js" defer></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js" defer></script>
  <script src="assets/js/app.js" defer></script>
</body>
</html>
"""


def render_sitemap():
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{SITE_URL}</loc><changefreq>weekly</changefreq><priority>1.0</priority></url>
</urlset>
"""


def render_robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n"


def main():
    manifest = json.loads((ROOT / "curriculum" / "curriculum.json").read_text(encoding="utf-8"))
    outputs = {
        ROOT / "index.html": render_index(manifest),
        ROOT / "sitemap.xml": render_sitemap(),
        ROOT / "robots.txt": render_robots(),
    }
    if "--check" in sys.argv:
        stale = [p.name for p, text in outputs.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        if stale:
            print("Out of date (run python3 scripts/build.py):", ", ".join(stale))
            sys.exit(1)
        print("Generated files are up to date.")
        return
    for p, text in outputs.items():
        p.write_text(text, encoding="utf-8")
        print("wrote", p.relative_to(ROOT))


if __name__ == "__main__":
    main()
