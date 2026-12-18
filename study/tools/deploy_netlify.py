#!/usr/bin/env python3
"""Deploy the checked build to the existing Netlify site and verify its files."""

import argparse
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import quote, urlsplit, urlunsplit

from build_phone_site import OUTPUT, REPORT, TOOLS

SITE_ID = "bd5a879a-6a36-4e0f-813c-524a3a6cf1fe"
SITE_URL = "https://cool-yeot-cac844.netlify.app"


class ServedHTML(HTMLParser):
    """Compare page content while allowing Netlify's comments and pretty URLs."""

    def __init__(self, content: bytes):
        super().__init__(convert_charrefs=True)
        self.nodes = []
        self.feed(content.decode("utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        normalized = []
        for name, value in attrs:
            if name == "href" and value:
                url = urlsplit(value)
                if not url.scheme and not url.netloc and url.path in {"index.html", "/index.html"}:
                    value = urlunsplit(("", "", "/", url.query, url.fragment))
            normalized.append((name, value))
        self.nodes.append(("start", tag, sorted(normalized)))

    def handle_endtag(self, tag):
        self.nodes.append(("end", tag))

    def handle_data(self, value):
        if value.strip():
            self.nodes.append(("text", value))


def fetch(url: str, token: str = "") -> bytes:
    # Feed credentials through stdin so they never appear in process arguments.
    config = f'header = "Authorization: Bearer {token}"\n' if token else ""
    result = subprocess.run(
        ["curl", "--fail", "--silent", "--show-error", "--location",
         "--max-time", "60", "--retry", "2", "--config", "-", url],
        input=config.encode(), capture_output=True, check=True,
    )
    return result.stdout


def api(path: str) -> dict | list:
    return json.loads(fetch(f"https://api.netlify.com/api/v1{path}", os.environ["NETLIFY_AUTH_TOKEN"]))


def verify(result: dict, production: bool) -> str:
    deploy_id = result["deploy_id"]
    deploy = api(f"/deploys/{quote(deploy_id, safe='')}")
    if deploy["site_id"] != SITE_ID or deploy["state"] != "ready":
        raise ValueError("Deployment is not ready on the expected site")
    report = json.loads(REPORT.read_text())
    expected = {"index.html", report["styles"], report["preparation"], report["simulation"], *report["media"].values()}
    files = {item["path"].lstrip("/"): item for item in api(f"/deploys/{deploy_id}/files")}
    for name in sorted(expected):
        local = (OUTPUT / name).read_bytes()
        if name not in files or files[name]["sha"] != hashlib.sha1(local).hexdigest():
            raise ValueError(f"Uploaded file differs from the checked build: {name}")
    # Previews may require Netlify sign-in. Verify their contents using the API.
    for name in ["index.html", report["styles"], report["preparation"], report["simulation"]]:
        raw = fetch(f"https://api.netlify.com/api/v1/deploys/{deploy_id}/files/{quote(name, safe='/')}?raw=true",
                    os.environ["NETLIFY_AUTH_TOKEN"])
        if raw != (OUTPUT / name).read_bytes():
            raise ValueError(f"Deployed content differs: {name}")
    if production:
        site = api(f"/sites/{SITE_ID}")
        if site.get("published_deploy", {}).get("id") != deploy_id:
            raise ValueError("The verified deployment is not published")
        for name in ["index.html", report["styles"], report["preparation"], report["simulation"]]:
            served = fetch(f"{SITE_URL}/{name}?verify={deploy_id}")
            expected_content = (OUTPUT / name).read_bytes()
            matches = ServedHTML(served).nodes == ServedHTML(expected_content).nodes if name.endswith(".html") else served == expected_content
            if not matches:
                raise ValueError(f"Live URL serves different content: {name}")
    url = SITE_URL if production else deploy.get("deploy_ssl_url") or result["deploy_url"]
    message = f"Verified {len(expected)} deployed files.\n\n{'Production' if production else 'Preview'}: {url}\n"
    print(message)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as stream:
            stream.write(message)
    return url


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--production", action="store_true")
    parser.add_argument("--alias", default="local-preview")
    parser.add_argument("--verify-result", type=Path, help="Verify a previous CLI JSON result without deploying")
    args = parser.parse_args()
    if not os.environ.get("NETLIFY_AUTH_TOKEN"):
        raise SystemExit("Set the repository secret NETLIFY_AUTH_TOKEN before deploying")
    if os.environ.get("NETLIFY_SITE_ID", SITE_ID) != SITE_ID:
        raise SystemExit("Refusing to deploy to a different Netlify site")
    if args.verify_result:
        verify(json.loads(args.verify_result.read_text()), args.production)
        return
    subprocess.run(["python3", str(TOOLS / "check_phone_site.py")], check=True)
    if args.production and os.environ.get("GITHUB_ACTIONS") == "true":
        if os.environ["GITHUB_REF"] != "refs/heads/main" or os.environ["GITHUB_EVENT_NAME"] not in {"push", "workflow_dispatch"}:
            raise SystemExit("Production deployment requires main, outside a pull request")
        head = subprocess.check_output([
            "gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/commits/main", "--jq", ".sha",
        ], text=True).strip()
        if head != os.environ["GITHUB_SHA"]:
            print("Skipped an outdated production build; a newer commit is on main.")
            return
    site = api(f"/sites/{SITE_ID}")
    if site["ssl_url"].rstrip("/") != SITE_URL:
        raise ValueError("Netlify site address does not match the configured app")
    command = [str(TOOLS / "node_modules/.bin/netlify"), "deploy", "--no-build", "--dir", str(OUTPUT),
               "--site", SITE_ID, "--json", "--timeout", "600",
               "--message", f"GitHub {os.environ.get('GITHUB_SHA', 'local build')}"]
    command += ["--prod"] if args.production else ["--alias", args.alias]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        details = (result.stderr or result.stdout).replace(os.environ["NETLIFY_AUTH_TOKEN"], "[redacted]")
        raise SystemExit(f"Netlify deployment failed:\n{details}")
    payload = json.loads(result.stdout)
    result_file = Path(os.environ.get("RUNNER_TEMP", str(OUTPUT.parent / ".git/project-auth"))) / "netlify-deploy.json"
    result_file.write_text(json.dumps(payload, indent=2) + "\n")
    verify(payload, args.production)


if __name__ == "__main__":
    main()
