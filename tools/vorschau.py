#!/usr/bin/env python3
"""Erzeugt eine eigenständige Vorschau-HTML der Anzeige (Daten + Karte eingebettet),
z. B. für Screenshots oder zum Anschauen ohne laufenden Pi.

  python3 tools/vorschau.py http://localhost:8080 vorschau.html
"""
import base64
import json
import os
import sys
import urllib.request

base, out = sys.argv[1].rstrip("/"), sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
web = os.path.join(here, "..", "web")

data = json.load(urllib.request.urlopen(base + "/api/anzeige"))
if data.get("map"):
    svg = urllib.request.urlopen(base + data["map"]).read()
    data["map"] = "data:image/svg+xml;base64," + base64.b64encode(svg).decode()
if data.get("logo"):   # eigenes Apothekenlogo einbetten
    r = urllib.request.urlopen(base + data["logo"])
    data["logo"] = f"data:{r.headers.get_content_type()};base64," + base64.b64encode(r.read()).decode()
logo = open(os.path.join(web, "apotheken-a.svg"), "rb").read()
html = open(os.path.join(web, "anzeige.html"), encoding="utf-8").read()
html = html.replace("/static/apotheken-a.svg", "data:image/svg+xml;base64," + base64.b64encode(logo).decode())
inject = ("<script>window.__VORSCHAU = " + json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
          + ";</script>\n<script>\n\"use strict\";")
html = html.replace("<script>\n\"use strict\";", inject, 1)
open(out, "w", encoding="utf-8").write(html)
print(out)
