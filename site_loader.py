from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import requests

SITE_PAGES: list[tuple[str, str]] = [
    ("Home", "https://shakibmolla.com/"),
    ("About", "https://shakibmolla.com/about/"),
    ("Services", "https://shakibmolla.com/services/"),
    ("Projects", "https://shakibmolla.com/projects/"),
    ("Blog", "https://shakibmolla.com/blog/"),
    ("Contact", "https://shakibmolla.com/contact/"),
]

KNOWLEDGE_FILE = Path(__file__).parent / "knowledge.md"
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; AskShakibAssistant/1.0; +https://ask-shakib.streamlit.app/)"
}


def _decode_cfemail(hex_str: str) -> str:
    try:
        key = int(hex_str[:2], 16)
        return "".join(
            chr(int(hex_str[i : i + 2], 16) ^ key)
            for i in range(2, len(hex_str), 2)
        )
    except ValueError:
        return ""


def _extract_contact_links(soup: BeautifulSoup) -> dict[str, str]:
    links: dict[str, str] = {}

    for el in soup.select("[data-cfemail]"):
        email = _decode_cfemail(el.get("data-cfemail", ""))
        if email:
            links["Email"] = email
            break

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith("mailto:") and "Email" not in links:
            links["Email"] = href.removeprefix("mailto:").split("?")[0]
        elif "calendar.app.google" in href:
            links["Book a call"] = href
        elif "wa.me/" in href:
            links["WhatsApp"] = href
        elif "linkedin.com/in/" in href:
            links["LinkedIn"] = href
        elif "github.com/" in href and href.rstrip("/").count("/") == 3:
            links["GitHub"] = href
        elif ("x.com/" in href or "twitter.com/" in href) and href.rstrip("/").count("/") == 3:
            links["X (Twitter)"] = href

    return links


def _clean_page_html(html: str, page_url: str) -> tuple[str, dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    contact_links = _extract_contact_links(soup)

    for el in soup.select("[data-cfemail]"):
        email = _decode_cfemail(el.get("data-cfemail", ""))
        if email:
            el.replace_with(email)

    root = soup.find("main") or soup.body or soup

    for tag in root.find_all(
        ["script", "style", "noscript", "svg", "iframe", "video", "audio", "input", "textarea", "select", "form"]
    ):
        tag.decompose()

    # Preserve links to individual projects and blog posts so the assistant can share URLs
    for a in root.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith("#") or href.startswith("javascript:"):
            continue
        full_url = urljoin(page_url, href)
        if re.search(r"shakibmolla\.com/(projects|blog)/[^/]+/?$", full_url):
            link_text = " ".join(a.get_text(" ", strip=True).split())
            if link_text:
                a.string = f"{link_text} ({full_url})"

    raw_text = root.get_text("\n", strip=True)
    lines: list[str] = []
    seen_recent: list[str] = []
    for raw_line in raw_text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            continue
        if line in {"Unmute video", "No stories found.", "Try another search or explore a different category.", "Show all stories", "Clear filters ×", "No matching stories. Try one of the topics below."}:
            continue
        if seen_recent and seen_recent[-1] == line:
            continue
        lines.append(line)
        seen_recent.append(line)

    return "\n".join(lines), contact_links


def _fetch_single_page(page: tuple[str, str]) -> tuple[str, str, str, dict[str, str]]:
    name, url = page
    resp = requests.get(url, headers=REQUEST_HEADERS, timeout=10)
    resp.raise_for_status()
    text, links = _clean_page_html(resp.text, resp.url)
    return name, url, text, links


def fetch_website_knowledge() -> str:
    sections: list[str] = []
    all_links: dict[str, str] = {}

    with ThreadPoolExecutor(max_workers=len(SITE_PAGES)) as executor:
        futures = [executor.submit(_fetch_single_page, page) for page in SITE_PAGES]
        for (name, url), future in zip(SITE_PAGES, futures):
            try:
                page_name, page_url, text, links = future.result()
                all_links.update(links)
                if text:
                    sections.append(f"## {page_name} ({page_url})\n{text}")
            except Exception:
                continue

    if not sections:
        return ""

    header_lines = [
        "# Website Content for Md Shakib Molla (https://shakibmolla.com/)",
    ]
    if all_links:
        header_lines.append("\n## Contact & Social Links")
        for label, value in all_links.items():
            header_lines.append(f"- {label}: {value}")

    return "\n\n".join(["\n".join(header_lines), *sections]) + "\n"


def load_website_knowledge() -> str:
    live_content = fetch_website_knowledge()
    if live_content:
        return live_content
    if KNOWLEDGE_FILE.exists():
        return KNOWLEDGE_FILE.read_text(encoding="utf-8")
    return ""


if __name__ == "__main__":
    content = fetch_website_knowledge()
    if not content:
        raise SystemExit("Failed to fetch website content.")
    KNOWLEDGE_FILE.write_text(content, encoding="utf-8")
    print(f"Wrote {len(content)} characters to {KNOWLEDGE_FILE}")
