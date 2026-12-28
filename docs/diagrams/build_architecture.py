#!/usr/bin/env python3
"""Draw the full architecture diagram as a self-contained SVG. Standard library only.

    python3 docs/diagrams/build_architecture.py     # writes docs/diagrams/architecture.svg

Edit this file, not the SVG. `architecture.png` is the same picture for slides and documents:
open the SVG in a browser and export it at 2x after a change.
"""
from html import escape
from pathlib import Path

W, H = 1800, 1330
INK, MUTED, LINE = "#16202C", "#566270", "#46525F"
COMPUTE, DATA, STORE, FLOW, AI, SEC, OPS = (
    "#ED7100", "#C925D1", "#5E8A0E", "#E7157B", "#01907A", "#DD344C", "#6B4FD8")
out: list[str] = []


def text(x, y, s, size=13, weight=400, fill=INK, anchor="start"):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
               f'text-anchor="{anchor}">{escape(s)}</text>')


def box(x, y, w, h, fill="#fff", stroke="#C9D1DA", r=8, dash="", sw=1.2):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
               f'stroke="{stroke}" stroke-width="{sw}"{d}/>')


GLYPHS = {
    "lambda": '<path d="M9 7h4l9 20M15.500 13 8.500 27"/>',
    "db": '<ellipse cx="16" cy="9" rx="8" ry="3"/><path d="M8 9v14c0 4 16 4 16 0V9M8 16c0 4 16 4 16 0"/>',
    "bucket": '<path d="M7 9h18l-2.500 16h-13z"/><path d="M8 14h16"/>',
    "queue": '<rect x="6" y="11" width="5" height="10"/><rect x="13.500" y="11" width="5" height="10"/>'
             '<rect x="21" y="11" width="5" height="10"/>',
    "flow": '<rect x="12" y="6" width="8" height="6"/><rect x="5" y="20" width="8" height="6"/>'
            '<rect x="19" y="20" width="8" height="6"/><path d="M16 12v4M9 20v-4h14v4"/>',
    "bus": '<path d="M5 16h22M10 16V9M16 16v7M22 16V9"/><circle cx="10" cy="8" r="2"/>'
           '<circle cx="22" cy="8" r="2"/><circle cx="16" cy="24" r="2"/>',
    "pipe": '<path d="M5 12h22M5 20h22M20 8l7 8-7 8"/>',
    "api": '<path d="M12 9l-7 7 7 7M20 9l7 7-7 7"/>',
    "user": '<circle cx="16" cy="11" r="4.500"/><path d="M7 26c1-11 17-11 18 0"/>',
    "lock": '<rect x="8" y="14" width="16" height="12" rx="2"/><path d="M11.500 14v-3a4.500 4.500 0 0 1 9 0v3"/>',
    "gate": '<path d="M16 5l10 4v7c0 6-5 9-10 11-5-2-10-5-10-11V9z"/><path d="M11.500 16l3 3 6-6"/>',
    "doc": '<path d="M9 6h10l5 5v15H9zM13 15h7M13 20h7"/>',
    "face": '<path d="M6 11V6h5M21 6h5v5M26 21v5h-5M11 26H6v-5"/><circle cx="16" cy="16" r="5"/>',
    "param": '<path d="M6 10h20M6 16h20M6 22h20"/><circle cx="12" cy="10" r="2.500" fill="#fff"/>'
             '<circle cx="21" cy="16" r="2.500" fill="#fff"/><circle cx="14" cy="22" r="2.500" fill="#fff"/>',
    "chart": '<path d="M6 6v20h20M11 21v-6M16 21V11M21 21v-8"/>',
    "screen": '<rect x="5" y="7" width="22" height="15" rx="1.500"/><path d="M12 27h8M16 22v5"/>',
}


def icon(x, y, kind, color, size=34):
    s = size / 32
    out.append(f'<g transform="translate({x} {y}) scale({s:.4f})"><rect width="32" height="32" rx="6" '
               f'fill="{color}"/><g fill="none" stroke="#fff" stroke-width="1.900" '
               f'stroke-linecap="round" stroke-linejoin="round">{GLYPHS[kind]}</g></g>')


def node(x, y, w, h, kind, color, title, *lines):
    box(x, y, w, h)
    icon(x + 10, y + (h - 34) / 2, kind, color)
    n = len(lines)
    top = y + h / 2 - n * 8 + 4.5
    text(x + 53, top, title, 13.5, 700)
    for i, l in enumerate(lines):
        text(x + 53, top + 17 * (i + 1), l, 12, 400, MUTED)


def card(x, y, w, h, kind, color, title, *lines):
    box(x, y, w, h)
    icon(x + 10, y + 10, kind, color, 28)
    text(x + 46, y + 29, title, 13.5, 700)
    for i, l in enumerate(lines):
        text(x + 11, y + 56 + 16 * i, l, 12, 400, MUTED)


def chip(x, y, w, h, title, line="", color=AI):
    box(x, y, w, h, r=6)
    out.append(f'<rect x="{x}" y="{y + 8}" width="4" height="{h - 16}" fill="{color}"/>')
    text(x + 13, y + (h / 2 + 5 if not line else h / 2 - 3), title, 13, 700)
    if line:
        text(x + 13, y + h / 2 + 14, line, 11.5, 400, MUTED)


def layer(y, h, title, stacks, fill):
    box(LX, y, LW, h, fill, "#D5DCE3", 10)
    text(LX + 52, y + 21, title, 14, 700)
    text(LX + LW - 16, y + 21, stacks, 12, 400, MUTED, "end")


def group(x, y, w, h, title):
    box(x, y, w, h, "none", "#93A0AD", 8, "5 4")
    text(x + 12, y + 18, title, 12, 700, MUTED)


def arrow(points, color=LINE, dash="", both=False):
    d = "M" + " L".join(f"{x} {y}" for x, y in points)
    dd = f' stroke-dasharray="{dash}"' if dash else ""
    s = ' marker-start="url(#a)"' if both else ""
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.800" '
               f'stroke-linejoin="round" marker-end="url(#a)"{s}{dd}/>')


def label(x, y, s, anchor="middle"):
    w = len(s) * 5.7 + 10
    x0 = x - w / 2 if anchor == "middle" else x - 5
    out.append(f'<rect x="{x0:.1f}" y="{y - 12}" width="{w:.1f}" height="17" rx="3" fill="#fff" '
               'fill-opacity=".94"/>')
    text(x, y + 1, s, 12, 400, INK, anchor)


def step(x, y, n):
    out.append(f'<circle cx="{x}" cy="{y}" r="11" fill="{INK}"/>')
    text(x, y + 4.5, str(n), 12.5, 700, "#fff", "middle")


LX, LW = 320, 1190

# ------------------------------------------------------------------------------- frame
out.append(f'<rect width="{W}" height="{H}" fill="#fff"/>')
text(30, 42, "KYC in 90 Seconds: system architecture", 25, 700)
text(30, 65, "Agents gather evidence. Tools record facts. Deterministic rules decide. "
             "People handle what the rules cannot clear.", 14.5, 400, MUTED)
box(300, 88, 1476, 1034, "#FBFCFD", INK, 12, sw=1.6)
text(320, 111, "AWS account, us-east-1", 14, 700)

# ------------------------------------------------------------------------------- layers
layer(124, 196, "Access, API and ingress", "KycAuth, KycApi, KycIngress", "#FDF3F5")
layer(380, 262, "Orchestration and decisions", "KycOrchestration, KycLifecycle, KycTools", "#FDF2F8")
layer(684, 192, "Agents and evidence tools", "KycHarnesses, KycGateways, KycTools", "#EFF9F6")
layer(936, 168, "Data", "KycFoundation, KycTools, KycLifecycle", "#F6F3FC")

# ------------------------------------------------------------------------------- clients
for i, (t, l) in enumerate((("Applicant", "opens an account"), ("Reviewer", "decides open cases"),
                            ("Presenter", "runs the demo"))):
    node(30, 124 + i * 62, 220, 54, "user", MUTED, t, l)
box(30, 326, 220, 96, "#fff", INK, 8, sw=1.6)
icon(40, 338, "screen", INK)
text(83, 353, "Web console", 13.5, 700)
text(83, 370, "React, TypeScript", 12, 400, MUTED)
text(40, 394, "Applicant app, live process,", 12, 400, MUTED)
text(40, 410, "review queue, demo controls", 12, 400, MUTED)
arrow([(140, 302), (140, 324)])

# ------------------------------------------------------------------------------- layer 1
node(350, 154, 200, 66, "lock", SEC, "Amazon Cognito", "user pool, 3 groups,", "identity pool")
node(350, 240, 200, 66, "api", FLOW, "API Gateway", "HTTP API, 17 routes,", "JWT authorizer")
group(610, 160, 570, 146, "5 API Lambdas, least privilege each")
for i, (t, *ls) in enumerate((("Liveness", "face check", "sessions"), ("Demo", "faults, list", "update, reset"),
                              ("Accounts", "calls account", "platform"), ("Review", "queue, trace,", "decision"),
                              ("Applicants", "upload links,", "intake"))):
    x = 620 + i * 111
    box(x, 190, 105, 104)
    icon(x + 9, 199, "lambda", COMPUTE, 26)
    text(x + 9, 246, t, 13.5, 700)
    for j, l in enumerate(ls):
        text(x + 9, 263 + j * 16, l, 12, 400, MUTED)
card(1222, 190, 124, 104, "queue", FLOW, "SQS FIFO", "applicants queue", "and dead letters")
card(1372, 190, 124, 104, "pipe", FLOW, "Pipe", "EventBridge", "Pipes")
arrow([(550, 273), (608, 273)])
arrow([(1169, 242), (1220, 242)])
arrow([(1346, 242), (1370, 242)])

# client -> layer 1
arrow([(250, 350), (278, 350), (278, 187), (348, 187)])
arrow([(250, 380), (290, 380), (290, 273), (348, 273)])
step(278, 187, 1)
step(312, 273, 3)

# ------------------------------------------------------------------------------- layer 2
group(372, 412, 738, 98, "Step Functions workflows")
node(384, 438, 224, 62, "flow", FLOW, "Phase 1", "provisional, 90 s target")
node(630, 438, 224, 62, "flow", FLOW, "Phase 2", "full decision, minutes later")
node(876, 438, 224, 62, "flow", FLOW, "Phase 3", "re-assessment, any time")
arrow([(608, 469), (628, 469)])
group(372, 534, 738, 98, "Deterministic services, AWS Lambda, no model")
node(384, 560, 224, 62, "lambda", COMPUTE, "Decision engine", "pure rules on facts")
node(630, 560, 224, 62, "lambda", COMPUTE, "Audit writer", "seals each decision")
node(876, 560, 224, 62, "lambda", COMPUTE, "Account platform", "enforces limits and holds")
arrow([(741, 510), (741, 532)], both=True)
node(1168, 418, 166, 66, "bus", FLOW, "EventBridge", "lifecycle bus")
arrow([(1168, 451), (1112, 451)])
node(1168, 560, 166, 62, "queue", FLOW, "Review queue", "SQS, up to 7 days")
node(1360, 560, 140, 62, "lambda", COMPUTE, "Token", "saves to case")
arrow([(1110, 490), (1139, 490), (1139, 591), (1166, 591)])
arrow([(1334, 591), (1358, 591)])
label(1190, 538, "waits for a person")
step(1139, 510, 9)

# layer 1 -> layer 2
arrow([(1434, 294), (1434, 340), (580, 340), (580, 436)])
step(1434, 340, 4)
label(1300, 341, "starts Phase 1")
arrow([(784, 294), (784, 364), (1251, 364), (1251, 416)])
step(1251, 390, 10)
label(1160, 365, "publishes a list update")
arrow([(1006, 294), (1006, 410)])
label(1012, 389, "decision resumes the case", "start")

# ------------------------------------------------------------------------------- layer 3
group(372, 714, 446, 152, "7 AgentCore harnesses, Amazon Nova, memory off")
for i, (t, l) in enumerate((("Documents", "Phase 1"), ("Identity", "Phase 1"), ("Fraud", "Phase 1"),
                            ("Pre-Screen", "Phases 1, 2, 3"))):
    chip(382 + i * 108, 740, 102, 54, t, l)
for i, (t, l) in enumerate((("Compliance", "Phase 2, reasoning"), ("Notify", "Phase 2, no tools"),
                            ("Briefing", "review, no tools"))):
    chip(382 + i * 144, 802, 138, 54, t, l)
card(866, 740, 184, 112, "gate", SEC, "AgentCore Gateway", "one per jurisdiction (4),", "Cedar policy evaluated", "on every call")
card(1098, 740, 172, 112, "lambda", COMPUTE, "Tools Lambda", "6 evidence tools,", "one per check, take", "inputs from the case")
node(1324, 732, 176, 58, "doc", AI, "Textract", "reads the ID")
node(1324, 804, 176, 58, "face", AI, "Rekognition", "liveness, face match")
arrow([(818, 796), (864, 796)])
arrow([(1050, 796), (1096, 796)])
arrow([(1270, 770), (1297, 770), (1297, 761), (1322, 761)])
arrow([(1270, 822), (1297, 822), (1297, 833), (1322, 833)])
step(838, 796, 5)

# workflows -> agents
arrow([(372, 470), (352, 470), (352, 790), (370, 790)])
label(362, 664, "invokes agents", "start")

# ------------------------------------------------------------------------------- layer 4
for i, (k, c, t, *ls) in enumerate((
        ("db", DATA, "Accounts", "DynamoDB", "balance, posture,", "holds"),
        ("db", DATA, "History", "DynamoDB", "append-only Phase 3", "decisions"),
        ("bucket", STORE, "Evidence", "S3, Object Lock", "IDs and sealed", "decision records"),
        ("bucket", STORE, "Biometric", "S3, no Object Lock", "face frames, deleted", "after 24 hours"),
        ("db", DATA, "Cases", "DynamoDB", "facts, decisions,", "state, tax id apart"),
        ("db", DATA, "Velocity", "DynamoDB", "keyed hashes,", "24 hours"),
        ("param", OPS, "Controls", "Parameter Store", "faults, published", "list update"))):
    card(350 + i * 166, 966, 156, 116, k, c, t, *ls)

# decision services -> data
arrow([(372, 580), (336, 580), (336, 900), (1050, 900), (1050, 964)])
for x in (428, 594, 760):
    arrow([(x, 900), (x, 964)])
label(905, 900, "writes decisions and state")
step(336, 640, 7)
# tools -> data
arrow([(1130, 852), (1130, 964)], both=True)
label(1140, 920, "reads the case, records facts", "start")
step(1130, 896, 6)
# browser -> Rekognition (liveness stream)
arrow([(140, 422), (140, 1144), (1518, 1144), (1518, 846), (1502, 846)], AI, "7 5")
label(140, 640, "face video, streamed")
label(140, 658, "with temporary credentials")
step(140, 610, 2)

# ------------------------------------------------------------------------------- cross-cutting
box(1532, 124, 226, 980, "#F7F8FA", "#D5DCE3", 10)
text(1548, 145, "Across every layer", 14, 700)
card(1546, 160, 198, 124, "lock", SEC, "AWS KMS", "4 jurisdiction keys, trace", "key, case key, and an HMAC", "key for device hashes")
card(1546, 300, 198, 124, "gate", SEC, "AWS IAM", "one role per agent, scoped", "to its models; the browser", "may only stream liveness")
card(1546, 440, 198, 124, "chart", OPS, "CloudWatch", "logs, spans, review and", "Phase 2 metrics; Cedar", "decisions (LOG_ONLY first)")
text(1548, 604, "Guarantees", 14, 700)
for i, (a, b, c) in enumerate((
        ("Rules never read", "what an agent says,", "only recorded facts"),
        ("Failed checks go", "to a person, never", "to an approval"),
        ("An approval is sealed", "before the account", "opens or is lifted"),
        ("Limits are enforced", "by the platform,", "not the screen"),
        ("Only a person", "can clear a hold", ""))):
    y = 632 + i * 92
    out.append(f'<rect x="1548" y="{y - 13}" width="4" height="{54 if c else 37}" fill="{INK}"/>')
    text(1562, y, a, 13, 700)
    text(1562, y + 18, b, 13, 400, MUTED)
    if c:
        text(1562, y + 36, c, 13, 400, MUTED)

# ------------------------------------------------------------------------------- steps
STEPS = (
    ("Sign in. The console gets a token and", "temporary, single-purpose credentials."),
    ("The selfie video streams from the browser", "straight to Rekognition Face Liveness."),
    ("The ID is uploaded by signed link, then the", "application is submitted and queued."),
    ("The queue starts Phase 1. It starts Phase 2", "once a provisional account is open."),
    ("Agents run, four in parallel in Phase 1, and", "reach their tools only through the Gateway."),
    ("Each tool does its check and writes the", "result to the case as a fact."),
    ("The rules decide on the facts. The decision", "is sealed and the account platform acts."),
    ("Phase 2 adds PEP and adverse media, then", "lifts the limits, keeps some, or freezes."),
    ("Unclear cases wait for a reviewer, whose", "decision resumes the same workflow."),
    ("A list update re-screens open accounts and", "freezes a confirmed match at once."),
)
step(741, 424, 8)
for i, (a, b) in enumerate(STEPS):
    x, y = 42 + (i % 5) * 352, 1192 + (i // 5) * 54
    step(x, y, i + 1)
    text(x + 20, y - 1, a, 13)
    text(x + 20, y + 16, b, 13)
kx = 42
for c, t in ((COMPUTE, "Compute"), (FLOW, "Integration"), (AI, "AI services"), (DATA, "Database"),
             (STORE, "Storage"), (SEC, "Security"), (OPS, "Management")):
    out.append(f'<rect x="{kx - 11}" y="1291" width="14" height="14" rx="3" fill="{c}"/>')
    text(kx + 10, 1303, t, 12.5, 400, MUTED)
    kx += 40 + len(t) * 7.5
out.append(f'<path d="M{kx} 1298h40" stroke="{AI}" stroke-width="1.800" stroke-dasharray="7 5"/>')
text(kx + 48, 1303, "Direct from the browser", 12.5, 400, MUTED)
text(1758, 1303, "Identities and watchlists are synthetic. The console runs locally.", 12.5, 400, MUTED, "end")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       'font-family="Helvetica Neue, Helvetica, Arial, sans-serif" role="img" '
       'aria-label="Architecture of KYC in 90 Seconds: browser console, API, Step Functions workflows, '
       'AgentCore agents and tools, and data stores">\n'
       f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
       f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{LINE}"/></marker></defs>\n'
       + "\n".join(out) + "\n</svg>\n")
Path(__file__).with_name("architecture.svg").write_text(svg)
