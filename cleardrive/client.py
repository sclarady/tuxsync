# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Shawn M. Clarady
"""The Google client TuxSync signs in with.

Public builds carry no Google client: each person makes a free Desktop-app client in their own Google
Cloud project (about ten minutes, https://tuxsync.com/google-client.html) and loads its file once. A
project used only by its owner needs no Google review. A build may still bundle a client; the user's
own file always takes priority.
"""
import json
import os
from pathlib import Path

from . import about

SETUP_URL = about.WEBSITE_URL.rstrip("/") + "/google-client.html"
BUNDLED = Path(__file__).with_name("client_secret.json")


def validate(data):
    """The 'installed' section of a Desktop-app client file, or ValueError saying in plain words what is wrong."""
    if not isinstance(data, dict):
        raise ValueError("That file is not a Google client file.")
    if "web" in data:
        raise ValueError("That is a \"Web application\" client. TuxSync needs a \"Desktop app\" client: "
                         "create one under Clients, with Application type set to Desktop app.")
    inst = data.get("installed")
    if not isinstance(inst, dict):
        raise ValueError("That file is not a Google Desktop-app client file. Download it from Google Cloud: "
                         "Google Auth Platform, Clients, then the download button next to your Desktop client.")
    cid = str(inst.get("client_id") or "")
    if not cid.endswith(".apps.googleusercontent.com") or cid.startswith("REPLACE"):
        raise ValueError("The client file has no valid client ID.")
    if not str(inst.get("client_secret") or "") or str(inst.get("client_secret")).startswith("REPLACE"):
        raise ValueError("The client file has no client secret. Download the JSON file again from Google Cloud.")
    return inst


def read_file(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"Could not read that file: {exc}") from None
    if len(text) > 64 * 1024:
        raise ValueError("That file is too large to be a Google client file.")
    try:
        data = json.loads(text)
    except ValueError:
        raise ValueError("That file is not a Google client file (it is not JSON).") from None
    validate(data)
    return data


def install(paths, src):
    """Save the client file at ``src`` as the user's own client (private to the user). Returns its project ID."""
    data = read_file(src)
    paths.ensure()
    dest = paths.client_secret
    tmp = dest.with_name(dest.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as h:
        json.dump(data, h)
    os.chmod(tmp, 0o600)
    tmp.replace(dest)
    return data["installed"].get("project_id") or ""


def remove(paths):
    """Stop using the user's own client file (the bundled one, if any, is used again)."""
    try:
        paths.client_secret.unlink()
        return True
    except FileNotFoundError:
        return False


def describe(paths, bundled=None):
    """Which client sign-in will use: {'kind': 'own'|'builtin'|None, 'project': str}."""
    bundled = BUNDLED if bundled is None else Path(bundled)
    for kind, path in (("own", paths.client_secret), ("builtin", bundled)):
        if path.exists():
            try:
                project = (json.loads(path.read_text()).get("installed") or {}).get("project_id") or ""
            except (OSError, ValueError, AttributeError):
                project = ""
            return {"kind": kind, "project": project}
    return {"kind": None, "project": ""}


def summary(paths, bundled=None):
    """One line for the window: which Google client is in use."""
    d = describe(paths, bundled)
    if d["kind"] == "own":
        return f"Signs in with your own Google client (project {d['project']})." if d["project"] \
            else "Signs in with your own Google client."
    if d["kind"] == "builtin":
        return "Signs in with the Google client built into this copy of TuxSync."
    return "No Google client set up yet."
