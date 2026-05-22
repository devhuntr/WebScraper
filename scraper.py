import sys
import requests
from bs4 import BeautifulSoup
from datetime import date


def scrape(url: str) -> dict:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    response = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    title = soup.title.string.strip() if soup.title else "Untitled"

    meta_desc = ""
    meta = soup.find("meta", attrs={"name": "description"})
    if meta and meta.get("content"):
        meta_desc = meta["content"].strip()

    headings = [h.get_text(strip=True) for h in soup.find_all(["h1", "h2", "h3"]) if h.get_text(strip=True)]

    paragraphs = [p.get_text(strip=True) for p in soup.find_all("p") if len(p.get_text(strip=True)) > 40][:6]

    links = []
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        href = a["href"]
        if text and href.startswith("http") and len(text) > 2:
            links.append((text, href))
    links = list(dict.fromkeys(links))[:8]

    return {
        "url": url,
        "title": title,
        "description": meta_desc,
        "headings": headings[:10],
        "paragraphs": paragraphs,
        "links": links,
    }


def to_markdown(data: dict) -> str:
    today = date.today().strftime("%Y-%m-%d")
    lines = [
        f"# {data['title']}",
        f"\n> Scraped from {data['url']} on {today}",
    ]

    if data["description"]:
        lines += ["\n## Overview", f"\n{data['description']}"]

    if data["headings"]:
        lines += ["\n## Page Structure"]
        for h in data["headings"]:
            lines.append(f"- {h}")

    if data["paragraphs"]:
        lines += ["\n## Key Content"]
        for p in data["paragraphs"]:
            lines.append(f"\n{p}")

    if data["links"]:
        lines += ["\n## Links"]
        for text, href in data["links"]:
            lines.append(f"- [{text}]({href})")

    return "\n".join(lines)


def scrape_one(url: str, output_file: str):
    print(f"Scraping {url}...")
    try:
        data = scrape(url)
        md = to_markdown(data)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"  Saved to {output_file}")
    except Exception as e:
        print(f"  ERROR: {e}")


def url_to_filename(url: str) -> str:
    host = url.removeprefix("https://").removeprefix("http://").split("/")[0]
    return host.replace(".", "_") + ".md"


def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python scraper.py <url> [output.md]")
        print("  python scraper.py sites.txt")
        sys.exit(1)

    arg = sys.argv[1]

    if arg.endswith(".txt"):
        with open(arg, encoding="utf-8") as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]
        print(f"Found {len(urls)} URLs in {arg}\n")
        for url in urls:
            scrape_one(url, url_to_filename(url))
    else:
        output_file = sys.argv[2] if len(sys.argv) > 2 else "output.md"
        scrape_one(arg, output_file)


if __name__ == "__main__":
    main()
