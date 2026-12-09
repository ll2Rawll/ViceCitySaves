#!/usr/bin/env python3
"""Publish the committed website tree to gh-pages with a normal, non-force push.

Preview: python scripts/publish_download_site.py
Publish: python scripts/publish_download_site.py --push
Requires Git and origin/main to match HEAD; GitHub Pages must be enabled separately.
"""
import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKER = "Publish ViceCitySaves website from "


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def publish(push=False):
    if git("status", "--porcelain", "--", "website"):
        raise SystemExit("Commit the website changes before publishing.")
    source = git("rev-parse", "HEAD")
    tree = git("rev-parse", "HEAD:website")
    print(f"Website tree: {tree}\nSource commit: {source}")
    if not push:
        print("Preview only. Pass --push to publish this tree to origin/gh-pages.")
        return
    remote_main = git("ls-remote", "origin", "refs/heads/main").split()
    if not remote_main or remote_main[0] != source:
        raise SystemExit("Push this source commit to origin/main first.")
    remote_pages = git("ls-remote", "origin", "refs/heads/gh-pages").split()
    parents = []
    if remote_pages:
        previous = remote_pages[0]
        git("fetch", "origin", "refs/heads/gh-pages")
        if git("rev-parse", f"{previous}^{{tree}}") == tree:
            print("The published branch already matches this website.")
            return
        subject = git("log", "-1", "--format=%s", previous)
        if not subject.startswith(MARKER):
            raise SystemExit("gh-pages has changes outside this publisher. Bring them into website/ before publishing.")
        old_source = subject.removeprefix(MARKER)
        ancestry = subprocess.run(["git", "merge-base", "--is-ancestor", old_source, source], cwd=ROOT)
        if ancestry.returncode:
            raise SystemExit("The published source is not an ancestor of HEAD. Reconcile the source history first.")
        parents = ["-p", previous]
    commit = git("commit-tree", tree, *parents, "-m", MARKER + source)
    # A normal push rejects races or a divergent remote; no branches are force-replaced.
    git("push", "origin", f"{commit}:refs/heads/gh-pages")
    print(f"Published branch commit: {commit}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--push", action="store_true")
    publish(parser.parse_args().push)
