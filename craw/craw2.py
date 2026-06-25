import os
import re
import time
import pandas as pd
from io import StringIO

from bs4 import BeautifulSoup
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright


BASE_URL = "https://movitel.co.mz"
LIST_URL = f"{BASE_URL}/package-mobile"
OUTPUT_DIR = "output"

os.makedirs(OUTPUT_DIR, exist_ok=True)


def clean_text(text):
    if not text:
        return ""

    return re.sub(r"\s+", " ", text).strip()


def safe_filename(name):
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    return name.strip()


def switch_to_english(page):
    """
    Switch site language to English.
    Safe to call even if already English.
    """

    try:
        current_lang = page.locator(
            "div.nat-header-lang-new > a"
        ).first.inner_text()

        print(
            f"Current language: {current_lang}"
        )

        if "English" in current_lang:
            print(
                "Already English"
            )
            return

    except:
        pass

    try:
        print(
            "Switching to English..."
        )

        page.locator(
            "div.nat-header-lang-new"
        ).first.click()

        page.wait_for_timeout(1000)

        english_btn = page.locator(
            "ul.dropdown-menu a"
        ).filter(
            has_text="English"
        ).last

        english_btn.click()

        page.wait_for_load_state(
            "networkidle"
        )

        page.wait_for_timeout(3000)

        print(
            "Language switched"
        )

    except Exception as e:
        print(
            f"Language switch failed: {e}"
        )


def get_package_links(page):

    print(
        "Loading package list..."
    )

    page.goto(
        LIST_URL,
        wait_until="domcontentloaded",
        timeout=120000
    )

    page.wait_for_timeout(3000)

    switch_to_english(page)

    page.wait_for_selector(
        "div.nat-product-new-item-text",
        timeout=60000
    )

    links = page.locator(
        "div.nat-product-new-item-text a[href^='/package-mobile/']"
    )

    results = set()

    count = links.count()

    print(
        f"Found {count} link elements"
    )

    for i in range(count):

        href = links.nth(i).get_attribute(
            "href"
        )

        if href:
            results.add(
                urljoin(
                    BASE_URL,
                    href
                )
            )

    results = sorted(results)

    print(
        f"Found {len(results)} unique package pages"
    )

    return results


def extract_package_name(soup):

    try:
        rating = soup.select_one(
            ".nat-prod-detail-rating"
        )

        if rating:

            span = rating.select_one(
                "span.ng-binding"
            )

            if span:
                return clean_text(
                    span.get_text()
                )

    except:
        pass

    return "Unknown Package"


def extract_description(soup):

    try:
        desc = soup.select_one(
            "div[ng-bind-html*='fullDesc']"
        )

        if desc:
            return clean_text(
                desc.get_text(
                    " ",
                    strip=True
                )
            )

    except:
        pass

    return ""


def extract_tables(soup):

    tables_data = []

    tables = soup.find_all("table")

    for table in tables:

        rows = []

        for tr in table.find_all("tr"):

            cols = []

            for cell in tr.find_all(
                ["th", "td"]
            ):
                cols.append(
                    clean_text(
                        cell.get_text(
                            " ",
                            strip=True
                        )
                    )
                )

            if cols:
                rows.append(cols)

        if len(rows) >= 2:
            tables_data.append(rows)

    return tables_data



def save_package_tables(
    package_name,
    package_id,
    soup
):
    """
    Extract all HTML tables from page and
    preserve rowspan/colspan structure.
    """

    tables = soup.find_all("table")

    saved = 0

    for idx, table in enumerate(tables):

        try:

            html_table = str(table)

            dfs = pd.read_html(
                StringIO(html_table)
            )

            if not dfs:
                continue

            df = dfs[0]

            #
            # Flatten MultiIndex columns
            #
            if isinstance(
                df.columns,
                pd.MultiIndex
            ):

                new_cols = []

                for col in df.columns:

                    parts = []

                    for x in col:

                        x = str(x).strip()

                        if (
                            x
                            and x != "nan"
                            and x not in parts
                        ):
                            parts.append(x)

                    new_cols.append(
                        " - ".join(parts)
                    )

                df.columns = new_cols

            filename = (
                f"{safe_filename(package_name)}_{package_id}"
            )

            if len(tables) > 1:
                filename += (
                    f"_table_{idx+1}"
                )

            filepath = os.path.join(
                OUTPUT_DIR,
                f"{filename}.csv"
            )

            df.to_csv(
                filepath,
                index=False,
                encoding="utf-8-sig"
            )

            saved += 1

        except Exception as ex:

            print(
                f"Failed table {idx+1}"
            )

            print(ex)

    return saved

def scrape_package(page, url):

    print(f"Scraping {url}")

    page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=120000
    )

    page.wait_for_timeout(2000)

    soup = BeautifulSoup(
        page.content(),
        "lxml"
    )

    package_name = (
        extract_package_name(
            soup
        )
    )

    description = (
        extract_description(
            soup
        )
    )

    package_id = (
        url.rstrip("/")
        .split("/")[-1]
    )

    table_count = (
        save_package_tables(
            package_name,
            package_id,
            soup
        )
    )

    return {
        "package_id": package_id,
        "package_name": package_name,
        "description": description,
        "url": url,
        "table_count": table_count
    }

def main():

    packages = []

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        page = browser.new_page()

        links = get_package_links(
            page
        )

        for index, url in enumerate(
            links,
            start=1
        ):

            print(
                f"\n[{index}/{len(links)}]"
            )

            try:

                package = scrape_package(
                    page,
                    url
                )

                packages.append(
                    package
                )

            except Exception as ex:

                print(
                    f"ERROR: {url}"
                )

                print(ex)

            time.sleep(1)

        browser.close()

    if packages:

        summary_df = pd.DataFrame(
            packages
        )

        summary_file = os.path.join(
            OUTPUT_DIR,
            "packages.csv"
        )

        summary_df.to_csv(
            summary_file,
            index=False,
            encoding="utf-8-sig"
        )

        print(
            f"\nSaved package summary:"
        )

        print(summary_file)

        print(
            f"Packages: {len(packages)}"
        )

    else:

        print(
            "No package data found."
        )


if __name__ == "__main__":
    main()