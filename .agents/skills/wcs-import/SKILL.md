---
name: wcs-import
description: "Importe des ressources déjà publiées sur GitHub Pages par le compte WildCodeSchool (thème workshops-jekyll-theme) et les adapte au thème Simplonline. Accepte une ou plusieurs URLs. Création locale uniquement — le déploiement passe par jekyll-deploy."
---

# Skill: Import Wild Code School

Récupère l'intégralité d'un dépôt Jekyll publié par `WildCodeSchool` (pages, images, fichiers annexes) et le convertit en ressource locale au thème `simplonco/simplonline-ressources-jekyll-theme`, prête à être testée puis déployée.

## Quand utiliser ce skill

- L'utilisateur fournit une ou plusieurs URLs de ressources Wild Code School à reprendre
- Déclencheur : `Importe {url} [{url} …]`

Les URLs acceptées :

| Forme | Exemple | Dépôt résolu |
|-------|---------|--------------|
| GitHub Pages | `https://wildcodeschool.github.io/workshop-html-css-basics/` | `WildCodeSchool/workshop-html-css-basics` |
| Dépôt GitHub | `https://github.com/WildCodeSchool/workshop-html-css-basics` | idem |
| Nom court | `workshop-html-css-basics` | idem |

La casse de l'owner GitHub est indifférente (`wildcodeschool` = `WildCodeSchool`).

**Important** : comme `quest-to-github`, ce skill s'arrête après la création locale. Le déploiement (`Déploie {slug}`) et l'archivage sont des commandes séparées.

## Principes

- **Langue d'origine conservée** : ne pas traduire. Un workshop en anglais reste en anglais ; `lang` est réglé sur la langue détectée (`en`, `fr`…).
- **Fidélité** : tout le contenu pédagogique est repris (texte, code, images, fichiers téléchargeables, pages secondaires). Seuls changent la mise en forme propre au thème WCS et les éléments listés dans « Règles de conversion ».
- **Rien n'est inventé** : pas d'objectifs, de résumé ni de section ajoutés au contenu.

---

## Flux de travail

Pour un lot, exécuter les étapes 1 et 2 pour **toutes** les URLs avant de commencer la conversion, afin de poser toutes les questions d'un coup.

### Étape 1 : Résolution et inspection de chaque source

Pour chaque URL, résoudre `{repo}` puis :

```bash
gh api repos/WildCodeSchool/{repo} --jq '{default_branch, archived, size}'
gh api repos/WildCodeSchool/{repo}/pages --jq '{build_type, source}'
```

- `source.branch` / `source.path` indiquent d'où le site est publié (souvent `main` + `/`, parfois `/docs` ou `gh-pages`). C'est **ce** dossier qu'il faut importer.
- Si `build_type` vaut `workflow`, lire le workflow dans `.github/workflows/` pour savoir quel dossier est publié.
- Si le dépôt ou Pages est introuvable : signaler l'URL comme ignorée et continuer le lot.

Cloner dans le scratchpad de la session (jamais dans `repos/`) :

```bash
git clone --depth 1 --branch {source.branch} https://github.com/WildCodeSchool/{repo}.git {scratchpad}/wcs-import/{repo}
```

Relever dans le `_config.yml` source : `remote_theme`, `title`, `description`, `style`, `type`, `main_image`, `lang`, `layout` (dans `defaults`), `show_toc`.

Si `remote_theme` n'est **pas** `WildCodeSchool/workshops-jekyll-theme` (autre thème, site non Jekyll, HTML pur…) : prévenir l'utilisateur que les règles de ce skill ne couvrent pas ce cas et lui demander s'il veut tenter l'import quand même.

### Étape 2 : Doublons et domaine

1. **Déjà importé ?** Chercher l'URL source dans le registre et les brouillons :
   ```
   grep(pattern="WildCodeSchool/{repo}", path=".", include="registry.jsonl")
   grep(pattern="WildCodeSchool/{repo}", path="REGISTRY.md")
   ```
   Si trouvé → demander « Continuer (écraser) / Ignorer ».

2. **Ressource proche ?** Comme en mode From scratch de `jekyll-create`, chercher les mots du titre dans `registry.jsonl` et signaler les ressources similaires (lien `site_url`). Ne pas bloquer : juste informer.

3. **Domaine** : déduire une proposition à partir de la clé `style` du thème WCS :

   | `style` WCS | Domaine proposé |
   |-------------|-----------------|
   | `dev` | `dev-web` |
   | `data` | `data` |
   | `ciber` | `infra` |
   | `design` | `design` |
   | `wild` ou absent | à demander |

   Poser les questions de domaine avec l'outil de question (une question par ressource, 4 maximum par appel, option recommandée en premier). Ne jamais demander de taper au clavier.

4. **Type « atelier »** : les imports WCS sont le plus souvent des ateliers (workshops). Par défaut, le skill propose de les nommer comme les ateliers existants (convention `infra-atelier-…` du registre) :

   | Élément | Atelier (par défaut) | Ressource simple |
   |---------|----------------------|------------------|
   | Slug | `{DOMAIN}-atelier-{SLUG}` | `{DOMAIN}-{SLUG}` |
   | Titre (`_config.yml` + front matter) | `Atelier : {TITRE}` | `{TITRE}` |

   Le préfixe porte aussi sur le **titre** : `generate-registry.py` trie les registres par titre, c'est donc « Atelier : … » qui regroupe les ateliers dans l'ordre alphabétique. Utiliser le séparateur « Atelier : » (forme majoritaire du registre).

   `{SLUG}` et `{TITRE}` viennent du `title` du `_config.yml` source (ou, à défaut, du nom du dépôt), slugifié avec les règles de `jekyll-create`. Avant de préfixer, retirer du nom les mots qui feraient doublon : `workshop`, `atelier`, et un préfixe `workshop-` du nom de dépôt (ex. `HTML/CSS Basics workshop` → `HTML/CSS Basics` → `dev-web-atelier-html-css-basics`). Le préfixe « Atelier : » reste en français même si le contenu est dans une autre langue, pour l'homogénéité du registre.

   Demander confirmation avec l'outil de question, en même temps que le domaine (une question par ressource ; option recommandée en premier) :
   ```json
   { "question": "Nommer « {TITRE} » comme un atelier ?", "header": "Type",
     "options": [
       {"label": "Atelier (Recommandé)", "description": "Slug {DOMAIN}-atelier-{SLUG}, titre « Atelier : {TITRE} »"},
       {"label": "Ressource simple", "description": "Slug {DOMAIN}-{SLUG}, titre « {TITRE} »"}
     ] }
   ```
   Pour un lot, regrouper domaine et type dans les mêmes appels (4 questions maximum par appel).

5. **Unicité** : si `repos/{slug}/` existe déjà ou si le slug est dans `registry.jsonl`, suffixer avec `-wcs`.

Afficher ensuite un récapitulatif du lot (URL → titre → slug → domaine) avant de convertir.

### Étape 3 : Copie du contenu

Créer `repos/{slug}/` (slug retenu à l'étape 2) et y copier **tout le dossier publié** sauf :

| Exclu | Raison |
|-------|--------|
| `.git/`, `_site/`, `.jekyll-cache/`, `.sass-cache/` | Historique / artefacts de build |
| `_config.yml`, `Gemfile`, `Gemfile.lock`, `.gitignore` | Remplacés par les templates Simplon |
| `.github/` | Remplacé par le workflow Simplon |
| `.DS_Store`, `node_modules/` | Bruit |

Tout le reste est conservé **avec la même arborescence** (pages `.md`, images, PDF, archives `.zip`, dossiers `_data/`, `_includes/` locaux…) pour que les liens relatifs continuent de fonctionner. Ne pas renommer les images existantes.

Si le dépôt contient un `_layouts/` ou `_includes/` local qui surcharge le thème WCS : le signaler dans le rapport, car il peut entrer en conflit avec le thème Simplon.

**Dossier publié ≠ racine** (ex. Pages servi depuis `/docs`) : le contenu de ce dossier va à la racine de `repos/{slug}/`. Inspecter aussi le reste du dépôt : du code de départ ou une correction (ex. `index.html` + `style.css` à la racine) est souvent utile à l'apprenant. Le copier dans `starter/` (jamais à la racine : un `index.html` y remplacerait la page de la ressource) et faire pointer les liens « télécharger / start from » vers `https://github.com/simplonco/{slug}/tree/main/starter`. Le `README.md` racine non publié n'est pas repris (le signaler s'il contient une information utile).

**Pages HTML orphelines** : une page `.html` autonome qu'aucune page ne lie (ancienne version, CSS manquant…) n'est pas reprise ; la signaler dans le rapport.

**Versions multilingues** (ex. `README.md` + `README-FR.md` au même contenu) : demander quelle(s) version(s) garder, en même temps que domaine et type. Option recommandée : les deux, **FR en principal** (`README.md`, `lang: fr`) et l'autre langue en page secondaire nommée par son code (`en.md` → `/en`), avec `lang: en` et `parent` dans son front matter. Recâbler les liens de bascule entre les deux pages (`./` ↔ `./en`).

### Étape 4 : Fichiers Jekyll Simplon

Depuis `.agents/skills/jekyll-create/templates/` :

- `_config.yml` → remplacer `{{TITLE}}` par le titre retenu à l'étape 2 (avec « Atelier : » le cas échéant) et `{{DESCRIPTION}}` par la description source (sans emojis), et `lang: fr` par la langue détectée du contenu
- `Gemfile`
- `jekyll.yml` → `.github/workflows/jekyll.yml`

`.gitignore` (le template n'existe pas, l'écrire directement) :

```
_site/
.sass-cache/
.jekyll-cache/
.jekyll-metadata
Gemfile.lock
.DS_Store
```

Les clés WCS `style`, `type`, `show_clone`, `main_image`, `titles_from_headings` ne sont **pas** reportées dans `_config.yml`.

### Étape 5 : Conversion du markdown

Appliquer les « Règles de conversion » ci-dessous à **chaque** fichier `.md` copié (pas seulement `README.md`).

### Étape 6 : Vérification de fidélité

Pour chaque page, comparer source et résultat :

```bash
# à lancer sur {source}/{page}.md puis sur repos/{slug}/{page}.md
grep -cE '^#{1,6} ' {page}.md                              # titres
grep -oE '!\[[^]]*\]\([^)]+\)|<img [^>]+>' {page}.md | wc -l  # images
grep -cE '^\s*```' {page}.md                               # délimiteurs de blocs de code
grep -oE '\]\([^)]+\)' {page}.md | wc -l                    # liens
```

- Le nombre de titres doit être identique, sauf le `# Titre` de tête retiré (voir « Titres »).
- Le nombre d'images, de blocs de code et de liens doit être identique, sauf suppressions prévues par les règles (aide synchrone, rendu, marque…).
- Vérifier que chaque image référencée existe dans le dossier local.
- Vérifier qu'il ne reste ni `{{ site.` lié à une clé WCS, ni classe `bi bi-`, ni lien absolu vers `wildcodeschool.github.io/{repo}`.

Corriger les écarts non justifiés avant de passer à la suite.

### Étape 7 : Enregistrement dans le brouillon

Ajouter une ligne par ressource dans `REGISTRY.md`, section « En cours », et incrémenter le compteur :

```markdown
- [{{TITRE}}](../repos/{{slug}}/) ({{DOMAIN}}) — import de https://github.com/WildCodeSchool/{repo}
```

La mention « import de » est reprise par `jekyll-deploy` pour remplir `source_url`.

**Ne pas toucher à `registry.jsonl`** — il n'est mis à jour qu'au déploiement.

### Étape 8 : Rapport et test local

Afficher un tableau récapitulatif du lot :

| Source | Slug | Domaine | Pages | Images | Points d'attention |
|--------|------|---------|-------|--------|--------------------|

Les « points d'attention » listent tout ce qui a été retiré ou demande une relecture humaine : layout `tic-tac` aplati, liens vers d'autres ressources WCS non importées, phrases supprimées (aide synchrone, rendu, marque), surcharges `_layouts/` locales, contenu dépendant d'une séance en présentiel.

Proposer le test local. Pour un lot, lancer les sites en parallèle sur des ports distincts (un port livereload distinct par site) :

```bash
(cd repos/{slug-1} && bundle exec jekyll serve --port 4400 --livereload --livereload-port 36000) &
(cd repos/{slug-2} && bundle exec jekyll serve --port 4401 --livereload --livereload-port 36001) &
wait
```

Rappeler les commandes suivantes : `Déploie {slug}`, puis `Archive {slug}`.

Supprimer le clone du scratchpad une fois le lot terminé.

---

## Règles de conversion

### Front matter

Chaque page `.md` reçoit (ou garde) un front matter au format Simplon :

```yaml
---
title: "{{TITRE}}"
description: "{{DESCRIPTION}}"
show_toc: true
---
```

- `README.md` : le titre retenu à l'étape 2 (avec « Atelier : » le cas échéant) et la `description` du `_config.yml` source.
- Page secondaire : garder son `title` s'il existe, sinon prendre son premier titre ; ajouter `parent: {slug-de-la-page-principale}` (même convention que `solution.md` dans `jekyll-create`).
- Pas de `description` dans la source : reprendre telle quelle la phrase d'introduction de la page qui présente l'atelier (ne pas en rédiger une).
- Supprimer les clés propres au thème WCS : `style`, `type`, `main_image`, `show_clone`, `layout: tic-tac` / `layout: default`.
- Conserver `show_toc: false` si la source le désactivait explicitement.

### Titres

- Si la page commence par un `# Titre` qui reprend le titre du site (ou en est une variante, ex. « HTML/CSS Basics workshop »), le **supprimer** : le thème affiche déjà `title`. S'il est différent (ex. « Special guests: Chip and Dale » pour « Git / GitHub »), le garder : il sera décalé avec les autres.
- Puis appliquer la règle de `jekyll-create` : la hiérarchie commence au `##`. Si des `#` subsistent, décaler **tous** les niveaux d'un cran (`#`→`##`, `##`→`###`…), sans sauter de niveau.
- Le décalage se fait **hors blocs de code** : un `# wild-project` dans un bloc ` ``` ` est du contenu, pas un titre. Utiliser un script qui suit l'ouverture/fermeture des blocs plutôt qu'un `sed` global.
- Ne pas traduire ni reformuler les titres.

### Éléments du thème WCS

| Source WCS | Simplon |
|-----------|---------|
| `{: .alert-info }` / `{: .alert-warning }` | Identique (normaliser en `{:.alert-info}` / `{:.alert-warning}`) |
| `<div class="alert-info" markdown="1">…</div>` | Identique |
| `{: .text-center }` / `{: .text-end }` | Identique |
| `<details markdown="1">` | Identique |
| `> ` blockquote | Identique |
| `<i class="bi bi-…"></i>` (Bootstrap Icons) | Supprimer la balise `<i>` (le thème Simplon ne charge pas ces icônes) ; garder le texte du lien. Si l'icône était le seul contenu d'un lien, la remplacer par un texte explicite. |
| `main_image` (config ou front matter) | Image `![](chemin)` en tout début de contenu, juste après le front matter (avant tout titre). Sur chaque page de langue s'il y en a plusieurs. |
| `show_clone: true` | Ajouter, si pertinent, un bloc ` ```bash\ngit clone https://github.com/WildCodeSchool/{repo}.git\n``` ` **uniquement** si le dépôt contient du code de départ utile à l'apprenant ; sinon ignorer |
| Layout `tic-tac` (atelier en binôme, sections `##` en deux colonnes) | Contenu gardé linéaire, dans l'ordre. Signaler dans le rapport que l'atelier était prévu en binôme, et relever les phrases qui parlent des colonnes (« Left column: Chip… ») : elles ne correspondent plus au rendu. |

### Images et fichiers

- Images **relatives** : déjà copiées, chemins inchangés.
- Images **distantes** hébergées par WCS (`raw.githubusercontent.com/WildCodeSchool/…`, `wildcodeschool.github.io/…`, `user-images.githubusercontent.com`, `github.com/WildCodeSchool/…/assets/…`) : télécharger dans `images/` et réécrire le lien, car elles peuvent disparaître avec le compte WCS.
- Images distantes tierces (MDN, Picsum, CDN…) : laisser telles quelles.
- Liens vers des fichiers du dépôt (`.zip`, `.pdf`, starter…) : vérifier qu'ils sont bien copiés.

### Liens

| Lien source | Traitement |
|-------------|-----------|
| `https://wildcodeschool.github.io/{repo}/…` (même ressource) | Lien relatif |
| `https://github.com/WildCodeSchool/{repo}/…` (même dépôt) | Lien relatif vers le fichier copié si possible |
| Autre ressource WCS déjà importée (`WildCodeSchool/{autre}` présent dans `registry.jsonl` en `source_url`) | `site_url` Simplon correspondant |
| Autre ressource WCS importée mais pas encore déployée (« import de …/{autre} » dans la section « En cours » de `REGISTRY.md`) | `https://simplonco.github.io/{slug}/` (URL future) ; signaler qu'elle devra être déployée avant ou avec celle-ci |
| Autre ressource WCS non importée | Garder le lien, le lister dans les points d'attention |
| Lien externe | Inchangé |

### Marque et contexte Wild Code School

- Retirer les références à la marque qui n'ont pas de valeur pédagogique : « WCS purple » → « purple », « Wild Code School », « Wilder(s) », logos WCS. Garder la valeur technique (ici la couleur `#a306b6`).
- Ne pas renommer d'office les noms d'exemple qui contiennent la marque (`wild-project`, `wild-dale`…) : demander à l'utilisateur, car ils apparaissent dans de nombreuses commandes.
- Appliquer les règles « Pas de soumission ni de validation » de `jekyll-create` **dans la langue de la page** : retirer consignes de rendu, validation par un formateur, renvois vers une aide synchrone (« ask your trainer », « call the instructor », « demande à ton formateur »…).
- Retirer les références à une séance précise (« this morning », « during the live session », dates, noms de formateurs, liens Discord/Slack/Odyssey internes).
- **Ne pas** appliquer le remplacement `quête` → `ressource` ni aucune autre reformulation.

---

## Erreurs courantes

| Erreur | Cause | Solution |
|--------|-------|----------|
| `gh api …/pages` → 404 | Pages désactivé ou dépôt privé | Vérifier l'URL ; si le dépôt existe sans Pages, demander s'il faut importer quand même |
| Images cassées en local | Chemin absolu `/images/…` qui supposait la racine du domaine | Réécrire en relatif (`images/…`) |
| Page secondaire sans style | `layout` WCS resté dans le front matter | Supprimer la clé `layout` |
| Erreur Liquid au build | Balise `{% include %}` vers un include du thème WCS | Retirer l'include et reproduire son contenu en markdown |
| Doublon de slug | Ressource Simplon de même titre | Suffixe `-wcs` |

## Limitations connues

- Les textes français de WCS contiennent souvent des espaces insécables (avant `!`, `?`, `:`) : chercher les phrases à supprimer par un extrait sans ponctuation, pas par la phrase exacte.

- Le thème Simplon affiche ses libellés en français (« Table des matières »…) quelle que soit la valeur de `lang`. Une page en anglais garde donc quelques libellés français : c'est attendu, ne pas tenter de les surcharger.
