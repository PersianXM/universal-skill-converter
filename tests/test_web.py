"""Web API smoke tests."""

from __future__ import annotations

import base64
import json
import zipfile
from io import BytesIO

from fastapi.testclient import TestClient

from usc.web.app import app

SAMPLE = """---
name: hyper-research
description: Research helper. Use when investigating topics.
---

# Hyper Research

### Step 1: Collect sources
Search.

### Step 2: Analyze
Think.

### Step 3: Report
Write.
"""


def test_index_serves_ui():
    client = TestClient(app)
    res = client.get("/")
    assert res.status_code == 200
    assert "USC" in res.text
    assert "/static/app.css" in res.text


def test_convert_paste_to_cursor_zip():
    client = TestClient(app)
    res = client.post(
        "/api/convert",
        data={"target": "cursor", "source": "auto", "content": SAMPLE, "optimize_flag": "false"},
    )
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/zip")
    report = json.loads(base64.b64decode(res.headers["x-usc-report"]))
    assert report["skill"] == "hyper-research"
    assert report["target"] == "cursor"
    assert report["compatibility"] >= 50
    zf = zipfile.ZipFile(BytesIO(res.content))
    names = zf.namelist()
    assert any(n.endswith("SKILL.md") for n in names)


def test_analyze_paste():
    client = TestClient(app)
    res = client.post("/api/analyze", data={"content": SAMPLE, "source": "auto"})
    assert res.status_code == 200
    body = res.json()
    assert body["detection"]["platform"] == "claude"
    assert body["quality"] >= 40
