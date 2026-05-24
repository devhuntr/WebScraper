import os
import sys
import json
import subprocess
import urllib.request
import urllib.error
from datetime import date


def detect_type(diff: str) -> str:
    lines = diff.splitlines()
    added = " ".join(l[1:] for l in lines if l.startswith("+") and not l.startswith("+++")).lower()
    files = " ".join(l for l in lines if l.startswith("diff --git")).lower()

    if any(f in files for f in [".md", "readme"]):
        return "docs"
    if any(f in files for f in ["test", "spec"]):
        return "test"
    if any(f in files for f in ["package.json", "package.swift", ".yml", ".toml", ".yaml"]):
        return "chore"
    if any(w in added for w in ["fix", "bug", "error", "crash", "nil", "null"]):
        return "fix"
    if any(kw in added for kw in ["def ", "func ", "class ", "struct ", "protocol "]):
        return "feat"
    return "refactor"


def git_run(args: list[str]) -> str:
    result = subprocess.run(["git"] + args, capture_output=True, text=True)
    return result.stdout


def get_staged_diff() -> str:
    diff = git_run(["diff", "--staged"])
    if not diff.strip():
        print("❌ No staged changes found. Run `git add` first.")
        sys.exit(1)
    return diff


def get_recent_commits(count: int) -> str:
    return git_run(["log", "--oneline", f"-{count}"])


def groq_generate(prompt: str, api_key: str) -> str:
    import requests as req_lib
    url = "https://api.groq.com/openai/v1/chat/completions"
    resp = req_lib.post(url, json={
        "model": "llama-3.1-8b-instant",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1000,
    }, headers={
        "Authorization": f"Bearer {api_key}",
    })
    if not resp.ok:
        print(f"❌ API error: HTTP {resp.status_code}: {resp.text}")
        sys.exit(1)
    return resp.json()["choices"][0]["message"]["content"].strip()


def main():
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        print("❌ Set the GROQ_API_KEY environment variable.")
        sys.exit(1)

    args = sys.argv[1:]

    if "--changelog" in args:
        idx = args.index("--changelog")
        try:
            count = int(args[idx + 1])
        except (IndexError, ValueError):
            count = 10

        commits = get_recent_commits(count)
        if not commits.strip():
            print("❌ No commits found in this repository.")
            sys.exit(1)

        today = date.today().strftime("%Y-%m-%d")
        prompt = f"""You are a changelog generator. Given the following git commits, produce a formatted markdown changelog.

Group the commits under these headers (only include headers that have relevant entries):
## Changelog - {today}

### ✨ Features
### 🐛 Bug Fixes
### 🔧 Chores
### 📝 Docs
### ♻️ Refactors

Rules:
- Each entry should be a bullet point starting with `-`
- Keep descriptions concise and user-facing
- Return ONLY the formatted markdown, nothing else — no preamble, no explanation

Git commits:
{commits}"""

        print(f"📝 {groq_generate(prompt, api_key)}")

    else:
        diff = get_staged_diff()
        commit_type = detect_type(diff)

        prompt = f"""You are a git commit message generator. Analyze the following git diff and write a single commit message.

Rules:
- Use Conventional Commits format: {commit_type}(<scope>): <description>
- The type MUST be: {commit_type}
- The scope should be a short noun describing the area changed (e.g. auth, api, ui) — omit if unclear
- The description must be in imperative tense (e.g. "add", "fix", "update"), lowercase, no trailing period
- Output ONLY the commit message — no explanation, no quotes, no markdown

Git diff:
{diff}"""

        print(f"✅ {groq_generate(prompt, api_key)}")


if __name__ == "__main__":
    main()
