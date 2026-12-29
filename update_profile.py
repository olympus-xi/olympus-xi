"""Regenerate profile cards for the olympus-xi README.

A neofetch-style SVG card, one file per color scheme, plus stacked cards
for narrow screens. Stdlib only.

Stats are read live from the GitHub API:
  repos, stars, contributed repos, followers, commits, lines of code.
"""
import html
import json
import os
import urllib.request
from datetime import datetime, timezone

USER = "olympus-xi"
NAME = "Saharat Yokthuan"
JOINED_YEAR = 2026  # account created 2026-12-02
W = 64  # info column width in characters
HERE = os.path.dirname(os.path.abspath(__file__))

STACK = ["TypeScript", "JavaScript", "Python", "HTML", "CSS", "SQL"]
PROJECTS = [
    ("cash-manager", "github.com/olympus-xi/cash-manager"),
    ("Portfolio", "github.com/olympus-xi/saharat-portfolio"),
    ("shiftmate", "olympus-xi.github.io/shiftmate/"),
    ("budgetctrl", "olympus-xi.github.io/budgetctrl/"),
    ("python-lessons", "saharatyokthuan.github.io/python-lessons/"),
    ("All-in-one", "olympus-xi.github.io/all-in-one/"),
]
CONTACTS = [
    ("X", "@itsme_saharat"),
    ("Telegram", "@saharatyok"),
    ("TikTok", "@saharat_cc"),
    ("LINE", "line.me/ti/p/EXpe9RS-fJ"),
    ("Email", "saharatyokthuan@gmail.com"),
]

# ASCII portrait of assets/avatar.png (46 x 34 chars), darkest pixels = densest chars.
ART = r"""
                 ';~[)||({_!^
              lfO#B$$$$$$$@&amc{:
           <tzzfxYutrtfnX0bMB$@%*C?
        `{vx?"     :X      I1Jo%&%%m?
       }n}     ^?|?~z'!~  `"  <X#%M8%U"
     ;t?  -uOk*#8$$&hU?p` }{    IvW8oBh<
    >(^;XM$$$$$$$BB@JJXmd (p      im%p8M/
   !_ )8$$@BBBB@$$$$&nQ\kw~M\       z#m8%<
  "l cB@B@@@$$$$8aa#Mw/@k$#m$} ,     LZk%d<
  "^p$$@$@$$Wbv+Ii <XhC&%X0ba$\I:    "OL8&*"
   r$B@$@$8OLh` mx]l )%$v|&%&#Q-:_`   1XMM8!
  )WB@$@$#0k%\lQBp0L `Q$8k*$$B0J`,"   ,/*W&CI
  }h@@@$hz$$*YMMp#0' lq%$Wq{v@$$k/     >*&MB>
  Q$@@@%!d#v1Or^ -L  ,:,]O$( /&8W$j    IWW&a,
 (@@$B$n }`  Z?       I^^ U| ~1dhOl    ]%MM8z
 :o$@$&"      !] +_<~  '+uCd_)x:"      XBMM8_
 }$@B$X      ,!/[<wu(['  ~-_+ ):      ,#WM8q;
 UB@@$[    l0pw]! (c `':       _Q  ^[ rBMWW%}
 ,8$@$!    t%ahM) 1$L?::"  J+ "jJ1u#0!&WWM%c
 +$@$@~     1q&@Wn}0h8WO; `Jhwakvk$8xb8MW&p]
 ;0@@@r^   ^^ zUM$8kdW%Y  YC0Mz:|WwYa8MWWW*[
  i$B$0{   '<:+Chp#kfL%#1';+jU ^pYLM&MWW#@(
  "&$$kO:    ":)&wZujoocpv> !;_uw*%WWWWW$Q',
   >*@%bO     ^ -BJkBwW|0*kbb#%%8&MWMM&Mj i,
    ~$$#8J       )hi0p)Yto8&&WM#MMMM&Ba? [i
     /%$M$O,      O} ZLuXX&MM&88%BB8kx^:t>
      ~*$%$#(     [-  0+vqa8%adpZUf<  1r;
       "C$$$$b)^  '   i; ni~{~     ^|X}
         ]p$$$$*J)!`     x^     :{vX1
           ?QW$$$$$#dQYuuvuU0zuJUf>
             ,{XqM$$$$$$$$$$&mfl
                 ^!_{(\|)[<:
"""

TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""


def gh(url, payload=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "olympus-xi-profile"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode() if payload else None,
        headers=headers,
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or "{}")


def graphql(query, variables=None):
    resp = gh("https://api.github.com/graphql", {"query": query, "variables": variables or {}})
    if resp.get("errors"):
        raise RuntimeError(resp["errors"])
    return resp["data"]


def fetch_stats():
    yr_aliases = "\n".join(
        f'y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{y + 1}-01-01T00:00:00Z")'
        " { totalCommitContributions restrictedContributionsCount }"
        for y in range(JOINED_YEAR, datetime.now(timezone.utc).year + 1)
    )
    contrib = graphql(f'query {{ user(login: "{USER}") {{ {yr_aliases} }} }}')["user"]
    commits = sum(
        v["totalCommitContributions"] + v["restrictedContributionsCount"]
        for v in contrib.values()
    )
    u = graphql(f"""
    query {{
      user(login: "{USER}") {{
        followers {{ totalCount }}
        repositories(first: 100, ownerAffiliations: OWNER) {{
          totalCount
          nodes {{ name stargazerCount isFork }}
        }}
        repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST, REPOSITORY],
                                  includeUserRepositories: false) {{
          totalCount
        }}
      }}
    }}""")["user"]
    stats = {
        "followers": u["followers"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "contributed": u["repositoriesContributedTo"]["totalCount"],
        "stars": sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
        "commits": commits,
    }
    stats.update(loc([n["name"] for n in u["repositories"]["nodes"] if not n["isFork"]]))
    return stats


LOC_QUERY = """
query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef { target { ... on Commit {
      history(first: 100, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes { additions deletions }
      }
    } } }
  }
}"""


def loc(repo_names):
    add = rem = 0
    for name in repo_names:
        cursor = None
        while True:
            ref = graphql(LOC_QUERY, {"owner": USER, "name": name, "cursor": cursor})["repository"]["defaultBranchRef"]
            if ref is None:
                break
            h = ref["target"]["history"]
            add += sum(n["additions"] for n in h["nodes"])
            rem += sum(n["deletions"] for n in h["nodes"])
            if not h["pageInfo"]["hasNextPage"]:
                break
            cursor = h["pageInfo"]["endCursor"]
    return {"loc_add": add, "loc_del": rem, "loc": add - rem}


PALETTES = {
    "dark": {"bg": "#0d1117", "border": "#30363d", "art": "#8b949e", "h": "#58a6ff",
             "k": "#ffa657", "v": "#c9d1d9", "d": "#484f58", "g": "#3fb950", "r": "#f85149"},
    "light": {"bg": "#ffffff", "border": "#d0d7de", "art": "#57606a", "h": "#0969da",
              "k": "#953800", "v": "#24292f", "d": "#afb8c1", "g": "#1a7f37", "r": "#cf222e"},
}


def kv(key, val, width=W):
    dots = "." * max(width - len(key) - len(str(val)) - 3, 1)
    return [(f"{key}: ", "k"), (dots + " ", "d"), (str(val), "v")]


def cont(key, val, width=W):
    pad = " " * len(key)
    dots = "." * max(width - len(key) - len(str(val)) - 3, 1)
    return [(pad + "  ", "k"), (dots + " ", "d"), (str(val), "v")]


def kv2(k1, v1, k2, v2, width=W):
    left_w = 34
    left = kv(k1, v1, left_w)
    return left + [(" | ", "d")] + kv(k2, v2, width - left_w - 3)


def rule(title="", width=W):
    label = f"\u2500 {title} " if title else ""
    return [(label, "h"), ("\u2500" * max(width - len(label), 1), "d")]


def info_lines(s, width=W):
    n = lambda x: f"{x:,}"
    lines = [
        [(f"{USER.lower()}@github ", "h"), ("\u2500" * max(width - len(USER) - 8, 1), "d")],
        [],
        kv("Name", NAME, width),
    ]
    first, second = ", ".join(STACK[:3]) + ",", ", ".join(STACK[3:])
    lines += [kv("Stack", first, width), cont("Stack", second, width), []]
    lines += [rule("Projects", width)]
    for key, val in PROJECTS:
        lines.append(kv(key, val, width))
    lines.append([])
    lines += [rule("Contact", width)]
    lines += [kv(k, v, width) for k, v in CONTACTS]
    lines.append([])
    lines += [
        rule("GitHub Stats", width),
        kv2("Repos", f"{s['repos']} {{Contributed: {s['contributed']}}}", "Stars", n(s["stars"]), width),
        kv2("Commits", n(s["commits"]), "Followers", n(s["followers"]), width),
        [("Lines of Code: ", "k"), (n(s["loc"]), "v"), (" ( ", "d"),
         (n(s["loc_add"]) + "++", "g"), (", ", "d"), (n(s["loc_del"]) + "--", "r"), (" )", "d")],
    ]
    return lines


def render_desktop(mode, stats):
    p = PALETTES[mode]
    art = ART.strip("\n").split("\n")
    info = info_lines(stats)
    art_bottom = 40 + (len(art) - 1) * 15
    info_bottom = 45 + (len(info) - 1) * 21
    height = max(art_bottom, info_bottom) + 30
    width = 940
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        'font-family="Consolas, Menlo, monospace" font-size="13px">',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" fill="{p["bg"]}" stroke="{p["border"]}"/>',
    ]
    art_offset = max(0, (info_bottom - art_bottom) // 2)
    for i, line in enumerate(art):
        out.append(
            f'<text x="22" y="{40 + art_offset + i * 15}" fill="{p["art"]}" xml:space="preserve">{html.escape(line)}</text>'
        )
    for i, segs in enumerate(info):
        if not segs:
            continue
        spans = "".join(f'<tspan fill="{p[c]}">{html.escape(t)}</tspan>' for t, c in segs)
        out.append(f'<text x="390" y="{45 + i * 21}" xml:space="preserve">{spans}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def mobile_lines(s):
    """Shorter rows so a phone-width card does not clip the profile text."""
    n = lambda x: f"{x:,}"
    lines = [
        [(f"{USER.lower()}@github", "h")],
        [],
        [("Name: ", "k"), (NAME, "v")],
        [("Stack: ", "k"), ("TypeScript, JavaScript,", "v")],
        [("       ", "k"), ("Python, HTML, CSS, SQL", "v")],
        [],
        rule("Projects", 42),
    ]
    for key, _val in PROJECTS:
        lines.append([(key, "v")])
    lines.append([])
    lines += [rule("Contact", 42)]
    for key, val in CONTACTS:
        lines.append([(f"{key}: ", "k"), (val, "v")])
    lines.append([])
    lines += [
        rule("GitHub Stats", 42),
        [("Repos: ", "k"), (str(s["repos"]), "v"), ("  Stars: ", "k"), (n(s["stars"]), "v")],
        [("Commits: ", "k"), (n(s["commits"]), "v"), ("  Followers: ", "k"), (n(s["followers"]), "v")],
        [("Lines of Code: ", "k"), (n(s["loc"]), "v")],
        [(n(s["loc_add"]) + "++", "g"), (", ", "d"), (n(s["loc_del"]) + "--", "r")],
    ]
    return lines


def render_mobile(mode, stats):
    """Single column so the card stays readable when the README is viewed on a phone."""
    p = PALETTES[mode]
    art = ART.strip("\n").split("\n")
    info = mobile_lines(stats)
    width = 420
    y = 28
    parts = []
    for line in art:
        parts.append(f'<text x="18" y="{y}" fill="{p["art"]}" xml:space="preserve">{html.escape(line)}</text>')
        y += 13
    y += 16
    for segs in info:
        if not segs:
            y += 10
            continue
        spans = "".join(f'<tspan fill="{p[c]}">{html.escape(t)}</tspan>' for t, c in segs)
        parts.append(f'<text x="16" y="{y}" xml:space="preserve">{spans}</text>')
        y += 18
    height = y + 16
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        'font-family="Consolas, Menlo, monospace" font-size="12px">',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" fill="{p["bg"]}" stroke="{p["border"]}"/>',
        *parts,
        "</svg>",
    ]
    return "\n".join(out) + "\n"


def selfcheck():
    assert len("".join(t for t, _ in kv("Name", NAME))) <= W
    assert len("".join(t for t, _ in cont("Stack", "HTML, CSS, SQL"))) <= W
    assert len("".join(t for t, _ in kv2("Repos", "25 {Contributed: 0}", "Stars", "4"))) <= W
    assert len("".join(t for t, _ in rule("GitHub Stats"))) == W
    for key, val in PROJECTS:
        line = "".join(t for t, _ in kv(key, val))
        assert len(line) <= W, (key, val, len(line), line)
    for key, val in CONTACTS:
        line = "".join(t for t, _ in kv(key, val))
        assert len(line) <= W, (key, val, len(line))
    for line in ART.strip("\n").split("\n"):
        assert len(line) <= 47, line
    for segs in mobile_lines({"repos": 25, "contributed": 0, "stars": 4, "commits": 100, "followers": 3, "loc": 1000, "loc_add": 1200, "loc_del": 200}):
        text = "".join(t for t, _ in segs)
        assert len(text) <= 46, text


if __name__ == "__main__":
    selfcheck()
    stats = fetch_stats()
    print("stats:", json.dumps(stats))
    for mode in PALETTES:
        with open(os.path.join(HERE, f"{mode}_mode.svg"), "w", encoding="utf-8") as f:
            f.write(render_desktop(mode, stats))
        with open(os.path.join(HERE, f"{mode}_mode_mobile.svg"), "w", encoding="utf-8") as f:
            f.write(render_mobile(mode, stats))
    print("wrote dark_mode.svg, light_mode.svg, dark_mode_mobile.svg, light_mode_mobile.svg")
