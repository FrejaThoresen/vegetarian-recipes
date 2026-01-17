from __future__ import annotations

from pathlib import Path
from typing import Any

import mkdocs_gen_files
import yaml

DOCS_DIR = Path("docs")
RECIPES_DIR = DOCS_DIR / "recipes"
IMAGES_DIR = DOCS_DIR / "images"
PLACEHOLDER_IMAGE = "placeholder.svg"


def _split_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [str(value).strip()]


def _title_from_heading(content: str) -> str | None:
    for line in content.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def _read_front_matter(content: str) -> tuple[dict[str, Any], str]:
    if not content.startswith("---"):
        return {}, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content
    _, front_matter, body = parts
    data = yaml.safe_load(front_matter) or {}
    return data, body


def _image_or_placeholder(image: str | None) -> str:
    if not image:
        return PLACEHOLDER_IMAGE
    if (IMAGES_DIR / image).exists():
        return image
    return PLACEHOLDER_IMAGE


def _load_recipes() -> list[dict[str, Any]]:
    recipes: list[dict[str, Any]] = []
    for path in sorted(RECIPES_DIR.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        front_matter, body = _read_front_matter(content)
        title = (
            front_matter.get("title")
            or _title_from_heading(body)
            or path.stem.replace("-", " ").title()
        )
        image = _image_or_placeholder(front_matter.get("image"))
        tags = _split_list(front_matter.get("tags"))
        categories = _split_list(front_matter.get("categories"))
        summary = (front_matter.get("summary") or "").strip()
        recipes.append(
            {
                "path": path,
                "slug": path.stem,
                "title": title,
                "image": image,
                "tags": tags,
                "categories": categories,
                "summary": summary,
                "mtime": path.stat().st_mtime,
            }
        )
    return recipes


def _write_gallery(recipes: list[dict[str, Any]]) -> None:
    with mkdocs_gen_files.open("index.md", "w") as file:
        file.write("# Galleri\n\n")
        file.write('<div class="content-split">\n')
        file.write('  <div class="content-main">\n')
        file.write('    <div class="gallery-grid">\n')
        for recipe in recipes:
            file.write(
                (
                    '      <a class="gallery-card" href="recipes/{slug}.html">\n'
                    '        <img src="images/{image}" alt="{title}" />\n'
                    '        <span class="caption">{title}</span>\n'
                    "      </a>\n"
                ).format(**recipe)
            )

        file.write("    </div>\n")
        file.write("  </div>\n")
        file.write('  <aside class="content-side">\n')
        file.write('    <div class="sidebar-box">\n')
        file.write("      <h2>Nye Opskrifter</h2>\n")
        file.write('      <ul class="side-list">\n')
        latest = sorted(recipes, key=lambda item: item["mtime"], reverse=True)[:5]
        for recipe in latest:
            file.write(
                '        <li><a href="recipes/{slug}.html">{title}</a></li>\n'.format(
                    **recipe
                )
            )
        file.write("      </ul>\n")
        file.write("    </div>\n")
        file.write('    <div class="sidebar-box">\n')
        file.write("      <h2>Proteiner & Årstider</h2>\n")
        file.write('      <div class="tag-list">\n')
        for tag in sorted({tag for recipe in recipes for tag in recipe["tags"]}):
            anchor = tag.lower().replace(" ", "-")
            file.write(
                '        <a class="tag-pill" href="tags.md#{anchor}">{tag}</a>\n'.format(
                    tag=tag, anchor=anchor
                )
            )
        file.write("      </div>\n")
        file.write('      <ul class="category-list">\n')
        for category in sorted(
            {cat for recipe in recipes for cat in recipe["categories"]}
        ):
            anchor = category.lower().replace(" ", "-")
            file.write(
                '        <li><a href="categories.md#{anchor}">{category}</a></li>\n'.format(
                    category=category, anchor=anchor
                )
            )
        file.write("      </ul>\n")
        file.write("    </div>\n")
        file.write("  </aside>\n")
        file.write("</div>\n")


def _write_tag_pages(recipes: list[dict[str, Any]]) -> None:
    tags: dict[str, list[dict[str, Any]]] = {}
    for recipe in recipes:
        for tag in recipe["tags"]:
            tags.setdefault(tag, []).append(recipe)
    with mkdocs_gen_files.open("tags.md", "w") as file:
        file.write("# Proteiner.\n\n")
        for tag in sorted(tags):
            anchor = tag.lower().replace(" ", "-")
            file.write(f"## {tag} {{#{anchor}}}\n\n")
            for recipe in sorted(tags[tag], key=lambda item: item["title"].lower()):
                file.write("- [{title}](recipes/{slug}.html)\n".format(**recipe))
            file.write("\n")


def _write_category_pages(recipes: list[dict[str, Any]]) -> None:
    categories: dict[str, list[dict[str, Any]]] = {}
    for recipe in recipes:
        for category in recipe["categories"]:
            categories.setdefault(category, []).append(recipe)
    with mkdocs_gen_files.open("categories.md", "w") as file:
        file.write("# Årstider \n\n")
        for category in sorted(categories):
            anchor = category.lower().replace(" ", "-")
            file.write(f"## {category} {{#{anchor}}}\n\n")
            for recipe in sorted(
                categories[category], key=lambda item: item["title"].lower()
            ):
                file.write("- [{title}](recipes/{slug}.html)\n".format(**recipe))
            file.write("\n")


def _ensure_placeholder() -> None:
    placeholder = IMAGES_DIR / PLACEHOLDER_IMAGE
    if placeholder.exists():
        return
    placeholder.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="500" viewBox="0 0 800 500">\n'
        '  <rect width="800" height="500" fill="#eeeeee" />\n'
        '  <rect x="60" y="60" width="680" height="380" fill="#cccccc" />\n'
        '  <text x="100" y="260" font-family="Verdana" font-size="36" fill="#666666">Recipe Image</text>\n'
        "</svg>\n",
        encoding="utf-8",
    )


def _write_recipes_index(recipes: list[dict[str, Any]]) -> None:
    with mkdocs_gen_files.open("recipes.md", "w") as file:
        file.write("# Recipes\n\nAll recipes in one list.\n\n")
        for recipe in sorted(recipes, key=lambda item: item["title"].lower()):
            file.write(f"- [{recipe['title']}](recipes/{recipe['slug']}.html)\n")


def main() -> None:
    _ensure_placeholder()
    recipes = _load_recipes()
    _write_gallery(recipes)
    _write_tag_pages(recipes)
    _write_category_pages(recipes)
    _write_recipes_index(recipes)


main()
