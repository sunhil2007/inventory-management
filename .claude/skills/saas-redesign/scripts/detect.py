#!/usr/bin/env python3
"""Read-only project scan for the saas-redesign skill. Prints JSON.

Usage: detect.py [src_dir]   (default: client/src)
Heuristic by design: output is candidates for a human/LLM to confirm.
"""
import json
import re
import sys
from pathlib import Path

HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
# padding/margin/gap declarations with a literal length (var(...) values do not match)
SPACING = re.compile(r"\b(?:padding|margin|gap)(?:-[a-z]+)?\s*:\s*[^;{}]*?\d(?:\.\d+)?(?:px|rem|em)\b")
STYLE_BLOCK = re.compile(r"<style\b[^>]*>(.*?)</style>", re.S)


def read(path):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def find_router(src):
    """Return (path, routes) for the file that calls createRouter."""
    for p in sorted(src.rglob("*.js")) + sorted(src.rglob("*.ts")):
        text = read(p)
        if "createRouter" in text:
            routes = re.findall(r"path:\s*['\"]([^'\"]+)['\"]", text)
            return str(p), routes
    return None, []


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "client/src")
    if not src.is_dir():
        print(json.dumps({"error": f"not a directory: {src}"}))
        sys.exit(1)

    router_file, routes = find_router(src)

    root = src / "App.vue"
    root_text = read(root)
    root_style = "".join(STYLE_BLOCK.findall(root_text))
    # Count both literal router-link tags and component-style RouterLink usage.
    nav_links = len(re.findall(r"<(?:router-link|RouterLink)\b", root_text))

    # package.json sits next to src (client/package.json) or one level up
    pkg_text = ""
    for cand in (src.parent / "package.json", src / "package.json"):
        if cand.exists():
            pkg_text = read(cand)
            break
    libs = [name for name in (
        "element-plus", "vuetify", "primevue", "quasar", "naive-ui", "ant-design-vue",
        "@headlessui/vue", "@heroicons/vue", "lucide-vue-next", "@iconify/vue",
        "tailwindcss", "bootstrap",
    ) if f'"{name}"' in pkg_text]

    files = {}
    for p in sorted(src.rglob("*.vue")):
        styles = "".join(STYLE_BLOCK.findall(read(p)))
        files[str(p)] = {
            "hardcoded_colors": len(HEX.findall(styles)),
            "hardcoded_spacing": len(SPACING.findall(styles)),
            "style_lines": len([l for l in styles.splitlines() if l.strip()]),
        }

    report = {
        "src": str(src),
        "router_file": router_file,
        "routes": routes,
        "root_component": str(root) if root.exists() else None,
        "root_nav_link_count": nav_links,
        "has_top_nav": bool(re.search(r"top-nav|navbar|nav-bar", root_text)),
        "global_style_in_root": bool(root_style.strip()),
        "existing_css_variables": sorted(set(re.findall(r"(--[a-zA-Z0-9-]+)\s*:", root_style))),
        "uses_i18n_nav_keys": bool(re.search(r"t\(\s*['\"]nav\.", root_text)),
        "locale_files": [str(p) for p in sorted((src / "locales").glob("*"))] if (src / "locales").is_dir() else [],
        "ui_or_icon_libraries": libs,
        "totals": {
            "hardcoded_colors": sum(f["hardcoded_colors"] for f in files.values()),
            "hardcoded_spacing": sum(f["hardcoded_spacing"] for f in files.values()),
        },
        "files": files,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
