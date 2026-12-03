#!/usr/bin/env python3
"""Génère REGISTRY.md et registry/{domaine}.md depuis registry.jsonl.

Préserve la section « En cours » de REGISTRY.md (fiches brouillons non encore publiées).
"""

import json
import re
import os
from collections import defaultdict

JSONL_PATH = "registry.jsonl"
REGISTRY_DIR = "registry"
INDEX_PATH = "REGISTRY.md"
LEVELS = ("débutant", "intermédiaire", "avancé")


def load_registry(path):
    entries = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def validate_levels(entries):
    """Vérifie que chaque fiche a un champ `level` parmi les valeurs autorisées."""
    errors = [
        f"  - {e.get('slug', e.get('title'))} : {e.get('level')!r}"
        for e in entries
        if e.get("level") not in LEVELS
    ]
    if errors:
        raise SystemExit(
            f"Champ `level` absent ou invalide (attendu : {', '.join(LEVELS)}) :\n"
            + "\n".join(errors)
        )


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


NUMBERED_TITLE = re.compile(r"^(\d+(?:\.\d+)*)\s+(\S+)(.*)$")


def title_sort_key(title):
    """Clé de tri des titres : regroupe les séries numérotées par thème.

    « 2.1 Pandas - Merge » se trie comme « Pandas 2.1 - Merge » : thème (premier
    mot après le numéro), puis numéro de la série (1.2 avant 1.10). Les titres
    sans numéro du même thème viennent après la série (« Python - Shorthand
    syntax » après « 4.8 Python - Inheritance »).
    """
    match = NUMBERED_TITLE.match(title)
    if match:
        number, theme, rest = match.groups()
        return (theme.lower(), 0, tuple(int(n) for n in number.split(".")), rest.lower())
    words = title.split()
    theme = words[0].lower() if words else ""
    return (theme, 1, (), title.lower())


def extract_en_cours_section(path):
    """Extrait la section « En cours » existante depuis REGISTRY.md."""
    if not os.path.exists(path):
        return [], 0

    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.split("\n")
    en_cours_lines = []
    in_en_cours = False
    count = 0

    for line in lines:
        if line.startswith("## 🔄 En cours"):
            in_en_cours = True
            # Extraire le compteur depuis l'en-tête
            match = re.search(r"\((\d+)\)", line)
            if match:
                count = int(match.group(1))
            continue
        elif line.startswith("## ") and in_en_cours:
            # On a atteint la section suivante
            in_en_cours = False
            continue
        elif in_en_cours and line.strip():
            en_cours_lines.append(line)

    return en_cours_lines, count


def generate_domain_md(domain, entries, slug_index):
    lines = [f"# {domain}\n"]
    lines.append("| Titre | Niveau | Variante de | ID | Repos | Site |")
    lines.append("|-------|--------|-------------|-----|-------|------|")
    for e in sorted(entries, key=lambda x: title_sort_key(x["title"])):
        title = e["title"]
        anchor = f"#{slugify(title)}"
        title_link = f"[{title}]({anchor})"
        slug = e.get("slug", "")
        eid = e.get("id") if e.get("id") else "—"

        # Variante de
        variant_of = e.get("variant_of")
        if variant_of and variant_of in slug_index:
            parent_title = slug_index[variant_of]
            parent_anchor = f"#{slugify(parent_title)}"
            variant_link = f"[{parent_title}]({parent_anchor})"
        elif variant_of:
            variant_link = variant_of
        else:
            variant_link = "—"

        # Repos
        repo_url = e.get("repo_url", "")
        if repo_url:
            repo_name = slug
            repo_link = f"[{repo_name}]({repo_url})"
        else:
            repo_link = "—"

        # Site
        site_url = e.get("site_url", "")
        if site_url:
            site_short = site_url.replace("https://simplonco.github.io/", "").rstrip("/")
            site_link = f"[{site_short}]({site_url})"
        else:
            site_link = "—"

        lines.append(f"| {title_link} | {e['level']} | {variant_link} | {eid} | {repo_link} | {site_link} |")
    lines.append("")
    return "\n".join(lines)


def generate_index_md(domains_data, en_cours_lines):
    total_done = 0
    for domain, entries in domains_data.items():
        for e in entries:
            if e["status"] == "done":
                total_done += 1

    lines = ["# Registre des contenus\n"]

    # Section En cours (préservée depuis le fichier existant)
    en_cours_count = len(en_cours_lines)
    lines.append(f"## 🔄 En cours ({en_cours_count})\n")
    for line in en_cours_lines:
        lines.append(line)
    if en_cours_lines:
        lines.append("")

    # Section Terminé (générée depuis registry.jsonl)
    lines.append(f"## ✅ Terminé ({total_done})\n")

    for domain in sorted(domains_data.keys()):
        count = len(domains_data[domain])
        lines.append(f"- [{domain}]({REGISTRY_DIR}/{domain}.md) ({count})")

    lines.append("")
    return "\n".join(lines)


def main():
    entries = load_registry(JSONL_PATH)
    validate_levels(entries)

    os.makedirs(REGISTRY_DIR, exist_ok=True)

    # Préserver la section En cours depuis le fichier existant
    en_cours_lines, _ = extract_en_cours_section(INDEX_PATH)

    # Build slug → title index for variant resolution
    slug_index = {e["slug"]: e["title"] for e in entries if "slug" in e}

    # Group by domain (uniquement les fiches terminées pour les registres par domaine)
    domains_data = defaultdict(list)
    for e in entries:
        if e["status"] == "done":
            domains_data[e["domain"]].append(e)

    # Generate domain files
    for domain, domain_entries in domains_data.items():
        domain_path = os.path.join(REGISTRY_DIR, f"{domain}.md")
        content = generate_domain_md(domain, domain_entries, slug_index)
        with open(domain_path, "w", encoding="utf-8") as f:
            f.write(content)

    # Generate index (avec préservation de la section En cours)
    index_content = generate_index_md(domains_data, en_cours_lines)
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        f.write(index_content)

    print(f"Registre régénéré : {len(entries)} fiches, {len(domains_data)} domaines, {len(en_cours_lines)} en cours")


if __name__ == "__main__":
    main()
