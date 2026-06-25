import re
import time
import pandas as pd

from bs4 import BeautifulSoup
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright


BASE_URL = "https://movitel.co.mz"
LIST_URL = f"{BASE_URL}/package-mobile"


def clean_text(text):
    if not text:
        return ""

    return re.sub(r"\s+", " ", text).strip()


def get_package_links(page):
    print("Loading package list...")

    page.goto(
        LIST_URL,
        wait_until="networkidle",
        timeout=120000
    )

    page.wait_for_timeout(5000)

    html = page.content()

    soup = BeautifulSoup(html, "lxml")

    links = set()

    for a in soup.select("a[href]"):
        href = a.get("href")

        if not href:
            continue

        if re.match(
            r"^/package-mobile/\d+$",
            href
        ):
            links.add(
                urljoin(BASE_URL, href)
            )

    print(
        f"Found {len(links)} package pages"
    )

    return sorted(links)


def extract_tables_from_page(html, url):
    soup = BeautifulSoup(html, "lxml")

    records = []

    title = ""

    for tag in soup.select(
        "h1,h2,h3,label,.nat-product-title"
    ):
        txt = clean_text(tag.get_text())

        if txt:
            title = txt
            break

    tables = soup.find_all("table")

    print(
        f"  tables found: {len(tables)}"
    )

    for table_index, table in enumerate(tables):

        rows = []

        for tr in table.find_all("tr"):

            cols = []

            for td in tr.find_all(
                ["td", "th"]
            ):
                cols.append(
                    clean_text(
                        td.get_text(
                            " ",
                            strip=True
                        )
                    )
                )

            if cols:
                rows.append(cols)

        if len(rows) < 2:
            continue

        max_cols = max(
            len(row)
            for row in rows
        )

        headers = rows[0]

        while len(headers) < max_cols:
            headers.append(
                f"column_{len(headers)+1}"
            )

        for row in rows[1:]:

            while len(row) < max_cols:
                row.append("")

            item = {
                "package_name": title,
                "package_url": url,
                "table_index": table_index
            }

            for idx, header in enumerate(headers):
                key = (
                    header
                    if header
                    else f"column_{idx+1}"
                )

                item[key] = row[idx]

            records.append(item)

    return records


def scrape_package(page, url):
    try:
        print(
            f"Scraping: {url}"
        )

        page.goto(
            url,
            wait_until="networkidle",
            timeout=120000
        )

        page.wait_for_timeout(3000)

        html = page.content()

        return extract_tables_from_page(
            html,
            url
        )

    except Exception as e:
        print(
            f"Failed {url}: {e}"
        )
        return []


def main():

    all_records = []

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True
        )

        page = browser.new_page()

        links = get_package_links(page)

        if not links:
            print(
                "No package links found."
            )

            print(
                "Saving rendered page for debugging..."
            )

            with open(
                "debug_listing.html",
                "w",
                encoding="utf-8"
            ) as f:
                f.write(
                    page.content()
                )

            browser.close()
            return

        for url in links:

            rows = scrape_package(
                page,
                url
            )

            all_records.extend(rows)

            time.sleep(1)

        browser.close()

    if not all_records:
        print(
            "No table data found."
        )
        return

    df = pd.DataFrame(
        all_records
    )

    output = (
        "movitel_packages.csv"
    )

    df.to_csv(
        output,
        index=False,
        encoding="utf-8-sig"
    )

    print(
        f"Saved {len(df)} rows to {output}"
    )


if __name__ == "__main__":
    main()