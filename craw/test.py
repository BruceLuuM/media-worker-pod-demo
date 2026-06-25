import requests

html = requests.get(
    "https://movitel.co.mz/package-mobile",
    headers={
        "User-Agent": "Mozilla/5.0"
    }
).text

print(html[:5000])

with open("page.html", "w", encoding="utf-8") as f:
    f.write(html)