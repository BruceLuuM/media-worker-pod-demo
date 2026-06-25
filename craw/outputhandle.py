import os
import re
import pandas as pd

INPUT_DIR = "output"
PACKAGES_FILE = os.path.join(INPUT_DIR, "packages.csv")
OUTPUT_FILE = "all_packages.txt"


def get_package_key(filename):
    name = filename[:-4]

    name = re.sub(
        r"_table_\d+$",
        "",
        name
    )

    return name


#
# Load package metadata
#
metadata = {}

if os.path.exists(PACKAGES_FILE):

    packages_df = pd.read_csv(
        PACKAGES_FILE
    )

    for _, row in packages_df.iterrows():

        package_id = str(
            row.get(
                "package_id",
                ""
            )
        ).strip()

        package_name = str(
            row.get(
                "package_name",
                ""
            )
        ).strip()

        description = str(
            row.get(
                "description",
                ""
            )
        ).strip()

        url = str(
            row.get(
                "url",
                ""
            )
        ).strip()

        key = (
            f"{package_name}_{package_id}"
        )

        metadata[key] = {
            "package_name": package_name,
            "description": description,
            "url": url
        }

#
# Group csv files
#
packages = {}

for filename in sorted(
    os.listdir(INPUT_DIR)
):

    if not filename.endswith(".csv"):
        continue

    if filename == "packages.csv":
        continue

    package_key = get_package_key(
        filename
    )

    if package_key not in packages:
        packages[package_key] = []

    packages[package_key].append(
        filename
    )

#
# Generate TXT
#
with open(
    OUTPUT_FILE,
    "w",
    encoding="utf-8"
) as out:

    for package_key in sorted(
        packages.keys()
    ):

        info = metadata.get(
            package_key,
            {}
        )

        package_name = info.get(
            "package_name",
            package_key
        )

        description = info.get(
            "description",
            ""
        )

        url = info.get(
            "url",
            ""
        )

        out.write(
            "=" * 80 + "\n"
        )

        out.write(
            f"<PACKAGE>\n"
        )

        out.write(
            f"PACKAGE_KEY: {package_key}\n"
        )

        out.write(
            f"PACKAGE_NAME: {package_name}\n"
        )

        if description:
            out.write(
                f"DESCRIPTION: {description}\n"
            )

        if url:
            out.write(
                f"URL: {url}\n"
            )

        out.write("\n")

        #
        # Tables
        #
        files = sorted(
            packages[package_key]
        )

        for idx, filename in enumerate(
            files,
            start=1
        ):

            path = os.path.join(
                INPUT_DIR,
                filename
            )

            out.write(
                f"[TABLE {idx}]\n"
            )

            try:

                df = pd.read_csv(
                    path,
                    dtype=str
                ).fillna("")

                headers = list(
                    df.columns
                )

                out.write(
                    "COLUMNS:\n"
                )

                for col in headers:
                    out.write(
                        f"- {col}\n"
                    )

                out.write("\nROWS:\n")

                for row_idx, row in df.iterrows():

                    out.write(
                        f"Row {row_idx + 1}:\n"
                    )

                    for col in headers:

                        value = str(
                            row[col]
                        ).strip()

                        if value:
                            out.write(
                                f"  {col}: {value}\n"
                            )

                    out.write("\n")

            except Exception as ex:

                out.write(
                    f"ERROR READING TABLE: {ex}\n"
                )

            out.write("\n")

        out.write(
            "</PACKAGE>\n\n"
        )

print(
    f"Saved {OUTPUT_FILE}"
)