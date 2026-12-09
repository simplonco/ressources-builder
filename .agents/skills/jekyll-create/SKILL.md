---
name: jekyll-create
description: Assistant de création de ressources Jekyll avec le thème Simplonline. Gère la conversion depuis JSON, la création depuis zéro via un assistant interactif, et l'ajout de brouillons dans REGISTRY.md.
---

# Skill: Jekyll Create

Assistant de création de ressources Jekyll utilisant le thème Simplonline.

## Quand utiliser ce skill

- L'utilisateur veut créer une ressource Jekyll (depuis un fichier JSON ou depuis zéro)
- L'utilisateur veut convertir un fichier de quest JSON en markdown Jekyll
- L'utilisateur veut créer un squelette de contenu avec le thème Simplonline

## Modes de fonctionnement

| Mode | Déclencheur | Description |
|------|-------------|-------------|
| **Assistant** | "Créer une ressource Jekyll" | Questionnaire interactif → recherche dans le registre → génère squelette |
| **Conversion** | "Convertir quest-{id}.json" | Parse JSON → applique mappings → génère markdown complet |
| **From scratch** | "Créer depuis mon markdown" | Applique front matter + templates Jekyll uniquement |

## Structure du projet

```
ressources-builder/
├── .agents/skills/jekyll-create/   # Ce skill
│   ├── SKILL.md
│   └── templates/
│       ├── _config.yml               # Configuration Jekyll
│       ├── Gemfile                   # Dépendances Ruby
│       ├── .gitignore                # Fichiers à ignorer
│       └── jekyll.yml                # Workflow GitHub Actions
├── quests/
│   ├── todo/                         # JSON en attente
│   └── archives/                     # JSON traités
├── repos/                            # Dépôts générés (sortie)
├── registry.jsonl                    # Registre source de vérité (JSONL)
├── registry/                         # Registres par domaine (tableaux générés)
│   ├── dev-web.md
│   └── design.md
├── REGISTRY.md                       # Index du registre (liens vers domaines)
└── AGENTS.md
```

---

## Mode Assistant

Quand l'utilisateur demande de créer une ressource Jekyll sans fichier JSON source.

### Étape 1 : Questionnaire

Poser les questions suivantes à l'utilisateur :

**1. Besoin d'assistance pour le squelette ?**
Appeler l'outil `question` avec `{ "questions": [{ "question": "Besoin d'assistance pour le squelette ?", "header": "Squelette", "options": [{"label": "Oui", "description": "Continuer avec le questionnaire"}, {"label": "Non", "description": "Mode from scratch"}] }] }` :
- **Oui** → continuer
- **Non** → passer au mode "From scratch" (l'utilisateur fournit son propre markdown)

**2. Quel domaine ?**
Appeler l'outil `question` avec `{ "questions": [{ "question": "Quel est le domaine ?", "header": "Domaine", "options": [{"label": "dev-web", "description": "Développement web"}, {"label": "data", "description": "Data / IA"}, {"label": "infra", "description": "Infrastructure / DevOps"}, {"label": "design", "description": "Design / UI-UX"}] }] }`. NE JAMAIS demander de taper au clavier.

**3. Objectifs et notions abordées ?**
- Demander les objectifs pédagogiques et les notions techniques couvertes
- Analyser ces informations pour la recherche de contenu similaire

**4. Recherche de contenu similaire**
- Découper le sujet en mots individuels (ex : « React Context » → `react`, `context`)
- **Passage 1** : un appel à l'outil `grep` par mot, union des résultats (dédoublonner par slug) :
  ```
  grep(pattern="react", path=".", include="registry.jsonl")
  grep(pattern="context", path=".", include="registry.jsonl")
  ```
  Extraire les champs `title`, `site_url` et `repo_url` de chaque ligne retournée.
- **Passage 2** (si le passage 1 donne 0 résultat) : réessayer avec synonymes, traductions françaises ou termes élargis (ex : `context` → `état`, `state`, `composant`, `props`)
- Si trouvé : afficher les ressources avec des liens cliquables :
  ```
  Ressources similaires trouvées :
  - [Titre](site_url)
  ```
  Si `site_url` vide (ressource non déployée) → `[Titre](repo_url)`.
  Si plusieurs résultats, demander d'abord lequel est concerné (même logique de résolution que `create-variant`). Puis appeler l'outil `question` avec `{ "questions": [{ "question": "La ressource [X] couvre déjà [Y]. Que veux-tu faire ?", "header": "Inspiration", "options": [{"label": "S'en inspirer", "description": "Utiliser comme référence"}, {"label": "Créer une variante", "description": "Cloner la ressource existante et la modifier"}, {"label": "Créer différent", "description": "Continuer avec autre chose"}] }] }` :
   - **S'en inspirer** : proposer un lien vers le site existant comme référence, puis continuer le questionnaire (étape 5)
   - **Créer une variante** : déléguer au skill `create-variant` avec le titre de la ressource parente. Le questionnaire s'arrête ici — le skill crée le clone et la fiche JSONL.
   - **Créer différent** : continuer le questionnaire (étape 5)
- Si pas trouvé après les deux passages : continuer (étape 5)

**5. Quel serait le titre de ta ressource ?**

**6. Veux-tu des contenus interactifs ?**
Appeler l'outil `question` avec `{ "questions": [{ "question": "Veux-tu des contenus interactifs ?", "header": "Interactif", "multiple": true, "options": [{"label": "YouTube", "description": "Vidéo intégrée"}, {"label": "Quiz", "description": "Questions à choix"}, {"label": "Stepper", "description": "Pas à pas"}, {"label": "Playground", "description": "HTML/CSS/JS interactif"}, {"label": "SQL Playground", "description": "Éditeur SQL interactif"}, {"label": "Solution cachée", "description": "Section dépliable inline"}, {"label": "Solution séparée", "description": "Page dédiée"}, {"label": "Exercices inline", "description": "Blocs dépliants"}] }] }`. NE JAMAIS demander de taper au clavier.

### Étape 2 : Génération du squelette minimal

**IMPORTANT** : Ne PAS générer de contenu beyond le squelette. Ne pas rédiger d'objectifs, de notions ni de texte explicatif. Laisser des placeholders `[À compléter]`. Le rôle du squelette est de poser la structure et les artefacts, pas de rédiger.

En fonction des réponses, générer un fichier markdown `README.md` avec :

**1. Structure de base** :
```markdown
---
title: "{{TITLE}}"
description: "{{DESCRIPTION}}"
show_toc: true
---

# {{TITLE}}

> #### 🎯 Objectifs
> - [À compléter]

## Notions abordées

- [À compléter]

## Contenu

[À compléter]
```

**2. Artefacts préconfigurés** (ajoutés après la section « Contenu » selon les choix question 6) :

**YouTube** — thumbnail auto-convertie en iframe :
```markdown
[![Titre de la vidéo](https://img.youtube.com/vi/VIDEO_ID/0.jpg)](https://youtu.be/VIDEO_ID)
```

**Quiz** — include du thème :
```markdown
{% capture quiz_data %}
[{"question": "Question exemple ?", "options": ["Réponse A", "Réponse B", "Réponse C", "Réponse D"], "correct": 0}]
{% endcapture %}
{% include quiz.html data=quiz_data %}
```

**Stepper** — plugin `jekyll-stepper` (4 backticks) :
```markdown
````stepper
# Étape 1 : [À compléter]
[Contenu de l'étape 1]

# Étape 2 : [À compléter]
[Contenu de l'étape 2]
````
```

**Playground** — include du thème :
```markdown
{% capture my_html %}
<h1>[À compléter]</h1>
{% endcapture %}

{% include playground.html id="demo" initial_html=my_html %}
```

**SQL Playground** — include du thème (éditeur SQL + sql.js WASM) :
```markdown
{% capture db_schema %}
CREATE TABLE exemple (
  id INTEGER PRIMARY KEY,
  nom TEXT NOT NULL
);

INSERT INTO exemple VALUES (1, 'Alice');
{% endcapture %}

{% capture initial_query %}
SELECT * FROM exemple;
{% endcapture %}

{% include sql-playground.html
  id="sql-demo"
  schema=db_schema
  query=initial_query
%}
```

**Solution cachée** — section dépliable inline (documentation thème) :
```markdown
<details markdown="1">
<summary>Voir la solution</summary>

[À compléter]

</details>
```

**Solution séparée** — fichier `solution.md` séparé :
- Créer `solution.md` avec le front matter prérempli :
```yaml
---
title: "{{TITLE}} - Solution"
description: "{{DESCRIPTION}}"
show_toc: true
parent: "{{TITLE}}"
---
```
Plus `[À compléter]` dans le corps.

**Exercices** — blockquote Jekyll native (pas `xtext arrow`) :
```markdown
> #### 🎯 À toi de jouer !
> [Consigne de l'exercice à compléter]
```

### Étape 3 : Enregistrement dans le brouillon

Ajouter une ligne dans `REGISTRY.md` sous la section « En cours » :

```markdown
- [{{TITRE}}](../repos/{{DOMAIN}}-{{SLUG}}/) ({{DOMAIN}})
```

Incrémenter le compteur dans l'en-tête « En cours (N) ».

**Ne pas toucher à `registry.jsonl`** — ce fichier n'est mis à jour qu'au moment de la publication.

### Étape 4 : Créer le dépôt local

1. Créer le dossier `repos/{{DOMAIN}}-{{SLUG}}/`
2. Copier les templates Jekyll depuis `templates/`
3. Remplacer les placeholders dans `_config.yml` :
   - `{{TITLE}}` → titre de la ressource
   - `{{DESCRIPTION}}` → description (ou valeur par défaut)
4. Écrire le fichier `README.md` avec le contenu généré
5. Créer le dossier `images/`

---

## Mode From scratch

Quand l'utilisateur choisit de créer une ressource sans questionnaire (fournit son propre markdown).

### Étape 1 : Demander le markdown

Demander à l'utilisateur de fournir son contenu markdown.

### Étape 2 : Recherche de contenu similaire

Extraire le titre du markdown fourni (premier `# Titre` ou front matter `title`).

Découper le sujet en mots individuels (ex : « CSS Variables » → `css`, `variables`).

- **Passage 1** : un appel à l'outil `grep` par mot, union des résultats (dédoublonner par slug) :
  ```
  grep(pattern="css", path=".", include="registry.jsonl")
  grep(pattern="variables", path=".", include="registry.jsonl")
  ```
  Extraire les champs `title`, `site_url` et `repo_url` de chaque ligne retournée.
- **Passage 2** (si passage 1 donne 0 résultat) : réessayer avec synonymes, traductions françaises ou termes élargis
- Si trouvé : afficher les ressources avec des liens cliquables :
  ```
  Ressources similaires trouvées :
  - [Titre](site_url)
  ```
  Si `site_url` vide (ressource non déployée) → `[Titre](repo_url)`.
  Si plusieurs résultats, demander d'abord lequel est concerné. Puis appeler l'outil `question` avec `{ "questions": [{ "question": "La ressource [X] couvre déjà [Y]. Que veux-tu faire ?", "header": "Inspiration", "options": [{"label": "S'en inspirer", "description": "Utiliser comme référence"}, {"label": "Créer une variante", "description": "Cloner la ressource existante et la modifier"}, {"label": "Créer différent", "description": "Continuer avec mon propre contenu"}] }] }` :
    - **S'en inspirer** : proposer un lien vers le site existant comme référence, puis passer à l'étape 3
    - **Créer une variante** : déléguer au skill `create-variant` avec le titre de la ressource parente. Le workflow s'arrête ici.
    - **Créer différent** : passer à l'étape 3
- Si pas trouvé après les deux passages : passer directement à l'étape 3

### Étape 3 : Domaine

Demander le domaine :
```json
{
  "questions": [{
    "question": "Quel est le domaine ?",
    "header": "Domaine",
    "options": [
      {"label": "dev-web", "description": "Développement web"},
      {"label": "data", "description": "Data / IA"},
      {"label": "infra", "description": "Infrastructure / DevOps"},
      {"label": "design", "description": "Design / UI-UX"}
    ]
  }]
}
```

### Étape 4 : Créer le dépôt local

1. Slugifier le titre → `{SLUG}`
2. Créer le dossier `repos/{{DOMAIN}}-{{SLUG}}/`
3. Copier les templates Jekyll depuis `templates/`
4. Remplacer les placeholders dans `_config.yml`
5. Écrire le fichier `README.md` avec le markdown fourni par l'utilisateur
6. Créer le dossier `images/`

### Étape 5 : Enregistrement dans le brouillon

Ajouter une ligne dans `REGISTRY.md` sous la section « En cours » :

```markdown
- [{{TITRE}}](../repos/{{DOMAIN}}-{{SLUG}}/) ({{DOMAIN}})
```

Incrémenter le compteur dans l'en-tête « En cours (N) ».

**Ne pas toucher à `registry.jsonl`** — ce fichier n'est mis à jour qu'au moment de la publication.

---

## Mode Conversion

Quand l'utilisateur fournit un fichier JSON de quest à convertir.

### Étape 1 : Vérifications préliminaires

1. **Vérifier si la quest a déjà été convertie** :
   ```
   grep(pattern="\"id\": *{{quest_id}},", path=".", include="registry.jsonl")
   ```
   - Si trouvé : informer l'utilisateur ("Cette quest a déjà été convertie : {URL}") et appeler l'outil `question` avec `{ "questions": [{ "question": "Cette quest est déjà convertie. Continuer (écraser) ?", "header": "Doublon", "options": [{"label": "Continuer", "description": "Écraser la conversion"}, {"label": "Annuler", "description": "Ne rien faire"}] }] }`

2. **Demander le domaine** (si non renseigné) en appelant l'outil `question` avec `{ "questions": [{ "question": "Quel est le domaine ?", "header": "Domaine", "options": [{"label": "dev-web", "description": "Développement web"}, {"label": "data", "description": "Data / IA"}, {"label": "infra", "description": "Infrastructure / DevOps"}, {"label": "design", "description": "Design / UI-UX"}] }] }`. NE JAMAIS demander de taper au clavier.

### Étape 2 : Parse du JSON

Lire le fichier `quests/todo/quest-{id}.json` et extraire :
- `quest_id` → identifiant unique
- `revision.title` → titre de la quest
- `revision.description` → description
- `pages[]` → tableau des pages (content, solution)

### Étape 3 : Slugification du titre

- Supprimer les emojis (ex: 👩‍🏫, ✅, 🤓)
- Minuscules
- Remplacer les espaces par des tirets
- Supprimer les caractères spéciaux (ponctuation, accents)
- Ex: "👩‍🏫 Installer et utiliser Visual Studio Code" → `installer-et-utiliser-visual-studio-code`

### Étape 4 : Vérifier l'unicité du slug

Si `repos/{{DOMAIN}}-{{SLUG}}/` existe déjà, ajouter le `quest_id` : `{{DOMAIN}}-{{SLUG}}-{{quest_id}}`

### Étape 5 : Génération des fichiers

1. **Dossier** : `repos/{{DOMAIN}}-{{SLUG}}/` + `repos/{{DOMAIN}}-{{SLUG}}/images/`

2. **README.md** → page principale (page avec chapter_type="content")
   - Ajouter un lien vers la page solution si elle existe en bas de page

3. **solution.md** → page solution (si chapter_type="solution" existe)
   - Ajouter " - Solution" au titre de la page dans le front matter
   - Ajouter `parent: titre-de-la-page-principale` dans le front matter

4. **Templates Jekyll** :
   - `_config.yml` → copier depuis `templates/_config.yml` et remplacer les placeholders
   - `Gemfile` → copier depuis `templates/Gemfile`
   - `.gitignore` → copier depuis `templates/.gitignore`
   - `.github/workflows/jekyll.yml` → copier depuis `templates/jekyll.yml`

### Étape 6 : Conversion du markdown

Appliquer les mappings de syntaxe (voir section "Règles de conversion" ci-dessous).

### Étape 7 : Téléchargement des images

1. Extraire toutes les URLs d'images du markdown (`![...](...)`)
2. Télécharger chaque image dans `repos/{{DOMAIN}}-{{SLUG}}/images/`
3. Renommer les fichiers avec un nom descriptif
4. Réécrire les URLs dans le markdown : `![](images/nom-fichier.ext)`
5. Ne pas mettre de `alt` text pour les images (souvent décoratives)

### Étape 7.2 : Challenges et solutions hébergés sur Google Colab / Drive

**Obligatoire dès que la quest renvoie vers un notebook externe** (`colab.research.google.com/drive/{ID}` ou `drive.google.com/file/d/{ID}`), pour le challenge comme pour la solution. Objectif : la ressource ne doit plus dépendre d'un fichier Google Drive qui peut être supprimé ou rendu privé.

#### 1. Récupérer les notebooks

Pour chaque lien, télécharger le notebook à partir de son `{ID}` :

```bash
curl -sL "https://drive.google.com/uc?export=download&id={ID}" -o /tmp/quest-{id}-{exercice|solution}.ipynb
```

Le fichier est accessible seulement s'il s'agit d'un JSON contenant une clé `"cells"`. Une erreur 404 ou une page HTML signifie qu'il est inaccessible.

- **Notebook d'exercices inaccessible** → avertir l'utilisateur et lui demander s'il faut retirer le challenge ou le reconstituer. Ne rien inventer.
- **Notebook de solution inaccessible** → ce n'est pas bloquant : la solution sera rédigée (point 4).

#### 2. Héberger le notebook d'exercices dans le dépôt

1. Copier le notebook dans `repos/{{DOMAIN}}-{{SLUG}}/challenge.ipynb` :
   - vider les sorties : `outputs = []` et `execution_count = null` pour chaque cellule de code ;
   - appliquer les remplacements de termes (`quête` → `ressource`) et corriger les coquilles évidentes dans les cellules Markdown.
2. Remplacer le lien Drive du README par le notebook hébergé :
   ```
   https://colab.research.google.com/github/simplonco/{{DOMAIN}}-{{SLUG}}/blob/main/challenge.ipynb
   ```
   Ce lien n'est fonctionnel qu'une fois le dépôt poussé (dépôts `simplonco` publics) : le tester après le déploiement.

#### 3. Intégrer les énoncés dans la page

Dans la section Challenge du README, après le lien vers le notebook :

1. Ajouter la phrase : `Tu trouveras aussi tous les exercices du notebook ci-dessous.`
2. Pour chaque exercice du notebook, ajouter :
   - un titre, sous le titre `Challenge` ;
   - l'énoncé, harmonisé avec la ressource : tutoiement, « affiche » plutôt que « renvoie » quand le programme doit afficher, bornes ou cas ambigus précisés (ex : « bornes incluses ») ;
   - le code fourni par le notebook (listes, variables de départ), dans un bloc ` ```python ` ;
   - la capture de la sortie attendue, si le notebook en contient une : les images sont intégrées en base64 dans les cellules Markdown (`data:image/png;base64,...`). Les décoder dans `images/sortie-attendue-{exercice}.png`.
3. Après les exercices, ne garder que les critères d'auto-évaluation, sous le titre `Critères de réussite`. Retirer toute consigne de soumission ou de validation (voir « Pas de soumission ni de validation » dans les règles de conversion).

#### 4. Intégrer les solutions dans `solution.md`

**Ne jamais publier un lien externe vers une solution.** `solution.md` contient la solution de chaque exercice :

- une phrase d'introduction avec un lien vers le notebook hébergé, en précisant que ce n'est pas la seule solution possible ;
- pour chaque exercice : le même titre que dans le README, l'énoncé en citation (`> `), le code dans un bloc ` ```python `, puis une courte explication si elle aide (piège, notion clé).

Sources de la solution :
- si le notebook de solution est accessible, partir de son code, **sans le considérer comme juste** : il peut contenir des bugs ou suivre une ancienne version de l'énoncé ;
- sinon, rédiger la solution.

Dans les deux cas, n'utiliser que les notions vues dans la ressource et les précédentes. Mentionner une écriture plus avancée en remarque seulement.

#### 5. Vérifier chaque solution par exécution

**Obligatoire avant tout enregistrement.** Une solution non vérifiée ne doit pas être publiée.

1. Exécuter chaque extrait avec `python3`, en fournissant les saisies `input()` sur l'entrée standard.
2. Tester plusieurs entrées, dont les cas limites : bornes des conditions, zéro, valeurs égales, nombres négatifs.
3. Comparer la sortie à un résultat **calculé indépendamment** du code testé (autre formule, force brute, fonction de la bibliothèque standard) et aux captures de sortie attendue.
4. S'assurer que le code publié dans `solution.md` est identique au code testé.
5. Si l'énoncé laisse une ambiguïté qui change le résultat, retenir l'interprétation la plus naturelle, la rendre explicite dans l'énoncé de la page et la signaler à l'utilisateur.

Récapituler à l'utilisateur : les notebooks accessibles ou non, les bugs trouvés dans les solutions d'origine, les interprétations retenues et le nombre de vérifications réussies.

### Étape 7.5 : Vérification de fidélité

**Obligatoire avant tout enregistrement.** Cette étape compare le README.md généré avec le JSON source pour détecter les écarts.

#### Exécuter le script de vérification

```bash
python3 scripts/verify-conversion.py {{quest_id}}
```

Le dépôt est retrouvé par son titre. Si plusieurs dépôts ont des titres proches (le script le signale), préciser le dossier : `python3 scripts/verify-conversion.py {{quest_id}} {{DOMAIN}}-{{SLUG}}`.

Le script vérifie automatiquement :
- Les titres (sections manquantes et inventées)
- Les paragraphes (ratio de similarité)
- Les blocs spéciaux (quiz, youtube, tabs, stepper, solution, quests, etc.)
- Les images (téléchargées et dans le bon répertoire)

Si le script n'est pas disponible ou échoue, effectuer les vérifications manuellement en suivant les étapes ci-dessous.

#### 1. Extraire les titres du JSON source

Pour chaque page du JSON, extraire les lignes qui commencent par `#`, `##`, `###` (titres markdown). Construire une liste ordonnée de tous les titres attendus.

#### 2. Extraire les titres du README généré

Même opération sur le fichier `README.md` généré.

#### 3. Comparer les titres

- **Titres manquants** : titres présents dans le JSON mais absents du README → ❌ Erreur
- **Titres inventés** : titres présents dans le README mais absents du JSON → ⚠️ Avertissement (vérifier qu'il ne s'agit pas de contenu inventé)

#### 4. Vérifier les paragraphes par section

Pour chaque section correspondante (même titre) :

1. Compter les paragraphes (lignes non vides, non-titres, non-blocs de code) dans le JSON
2. Compter les paragraphes dans le README
3. Si la différence est > 20% : signaler comme potentiellement incomplet

#### 5. Vérifier les blocs spéciaux

S'assurer que chaque bloc spécial du JSON a été converti :

| Bloc JSON | Vérification |
|-----------|-------------|
| ` ```quiz ` | Présence de `{% include quiz.html %}` ou `{% capture quiz_data %}` |
| ` ```youtube ` | Présence d'un lien YouTube markdown |
| ` ```tabs ` | Présence de `<details markdown="1">` |
| ` ```stepper ` | Présence de ````````stepper` (pass-through) |
| ` ```solution ` | Présence de `<details>` ou fichier `solution.md` |
| ` ```quests ` | Présence d'un lien vers une URL GitHub Pages |
| ` ```ressource ` | Présence de `{:.alert-info}` |
| ` ```js live ` | Présence de `{% include playground.html %}` |
| ` ```sql live ` | Présence de `{% include sql-playground.html %}` |

#### 6. Vérifier les images

Comparer le nombre d'images du JSON (URLs dans `![...](...)`) avec le nombre de fichiers dans `repos/{{DOMAIN}}-{{SLUG}}/images/`.

#### 7. Générer un rapport

```
Vérification de fidélité pour quest-{id} :

✅ Titres : 8/8
✅ Paragraphes : 42/44 (95%)
❌ Sections manquantes :
  - "Lessons learned" (page 1, ligne 45)
  - "Quiz" (page 1, ligne 67)
⚠️ Blocs non convertis :
  - quiz (3 questions) → non converti
✅ Images : 1/1
```

#### 8. Corriger les écarts

Si des erreurs (❌) sont détectées :

1. **Sections manquantes** : réinsérer le contenu manquant depuis le JSON dans le README.md, en appliquant les mappings de conversion
2. **Blocs spéciaux non convertis** : appliquer la conversion appropriée (quiz → Jekyll quiz, youtube → lien, etc.)
3. **Contenu inventé** : supprimer les sections/titres du README qui n'ont pas de correspondance dans le JSON
4. **Ré-exécuter le script** après correction pour confirmer :
   ```bash
   python3 scripts/verify-conversion.py {{quest_id}}
   ```
   Répéter jusqu'à obtenir ✅ Conversion fidèle

Si seuls des avertissements (⚠️) sont présents : les signaler à l'utilisateur mais continuer.

**Ne jamais enregistrer un brouillon contenant des erreurs (❌).**

#### 9. Vérifier la hiérarchie des titres

Le script ne contrôle pas le niveau des titres. Avant d'enregistrer, afficher le plan de la page et vérifier qu'il commence au `##` (voir « Hiérarchie : commencer au `##` » dans les règles de conversion).

### Étape 8 : Enregistrement dans le brouillon

Ajouter une ligne dans `REGISTRY.md` sous la section « En cours » :

```markdown
- [{{TITRE_SANS_EMOJIS}}](../repos/{{DOMAIN}}-{{SLUG}}/) ({{DOMAIN}})
```

Incrémenter le compteur dans l'en-tête « En cours (N) ».

**Ne pas toucher à `registry.jsonl`** — ce fichier n'est mis à jour qu'au moment de la publication.

---

## Annulation d'un brouillon

Quand l'utilisateur veut annuler une ressource en cours de création :

### Étape 1 : Retirer la ligne de REGISTRY.md

1. Ouvrir `REGISTRY.md`
2. Supprimer la ligne correspondante dans la section « En cours »
3. Décrémenter le compteur dans l'en-tête « En cours (N) »

### Étape 2 : Supprimer le dépôt local (optionnel)

Demander à l'utilisateur s'il veut supprimer le dossier local :

```bash
rm -rf repos/{{DOMAIN}}-{{SLUG}}
```

### Étape 3 : Confirmation

Informer l'utilisateur que le brouillon a été annulé. Aucun fichier dans `registry.jsonl` n'a été modifié.

---

## Règles de conversion

### Mapping des syntaxes

| Syntaxe source | Équivalent Jekyll |
|---------------|-------------------|
| ` ```alert-info\n...\n``` ` | `{:.alert-info}` après le paragraphe, **seulement si c'est un vrai encadré** (voir « Encadrés rares ») ; sinon texte normal |
| ` ```alert-warning\n...\n``` ` | `{:.alert-warning}` après le paragraphe, **seulement si c'est un vrai piège** (voir « Encadrés rares ») ; sinon texte normal |
| ` ```alert-error\n...\n``` ` | `{:.alert-warning}` (error → warning) |
| ` ```alert-success\n...\n``` ` | `{:.alert-info}` (success → info) |
| ` ```xtext story\n...\n``` ` | Bloc quote `> ` avec chaque ligne préfixée |
| ` ```xtext arrow\n...\n``` ` | Bloc quote `> ` avec chaque ligne préfixée |
| ` ```xtext intro\n...\n``` ` | Texte brut (paragraphe standard) |
| ` ```js live\n...\n``` ` | Playground interactif (`playground.html`) |
| ` ```sql live\n...\n``` ` | SQL Playground (`sql-playground.html`) |
| ` ```quests\n2114\n``` ` | Lien vers le site de la quest (utiliser registry.jsonl) |
| ` ```ressource\n...\n``` ` | Bloc avec `{:.alert-info}` + contenu formaté |
| ` ````stepper\n...\n```` ` ou ` ````stepper nonLinear\n...\n```` ` | ` ````stepper ` (plugin `jekyll-stepper`) — retirer `nonLinear` : le plugin ne reconnaît que `stepper` seul |
| ` ````solution\n...\n```` ` | `<details>` ou fichier `solution.md` séparé |
| ` ```youtube\nURL\n``` ` | Lien markdown vers la vidéo |
| ` ````tabs\n...\n```` ` | Dépliants `<details markdown="1">` avec `<summary>` |
| ` ```mermaid\n...\n``` ` | Image générée via mermaid.ink |

### Remplacement de termes

| Terme source | Terme cible |
|--------------|-------------|
| `quête` | `ressource` |
| `À la fin de cette quête tu sauras` | `Objectifs` |

### Pas de soumission ni de validation

Les ressources ne sont plus des quêtes : les apprenants les réalisent **en autonomie**, sans rendu à soumettre, sans validation ni correction par un pair ou un formateur. Retirer tout ce qui suppose une soumission :

- les consignes de rendu : « soumets ton lien », « N'oublie pas de soumettre ton lien à la quête », « poste le lien vers ton notebook en commentaire pour validation », « rends-le accessible en lecture à toute personne disposant du lien »… ;
- les critères qui ne servent qu'à valider un rendu, par exemple « Le fichier en lien est consultable » ;
- toute mention d'une correction ou d'une validation par un pair ou un formateur ;
- tout renvoi vers une aide humaine synchrone : « n'hésite pas à demander de l'aide à ton formateur », « demande à tes camarades », « vois avec ton mentor »… Les ressources doivent pouvoir être suivies en asynchrone, sans personne à qui s'adresser. Supprimer la phrase entière, avec l'éventuel encadré qui la porte (ex : un `alert-warning` « IMPORTANT » qui ne contient que cette mention).

Garder les critères qui aident l'apprenant à **vérifier lui-même** son travail (ex : « Toutes les questions sont résolues », « Avoir bien organisé les planètes ») sous un titre `Critères de réussite`. Si aucun critère ne reste, supprimer la section. Quand une solution existe, l'apprenant s'auto-corrige avec elle : le lien `[Voir la solution](solution)` suffit.

Ne pas appliquer le remplacement `quête` → `ressource` à ces phrases : elles doivent disparaître, pas devenir « soumets ton lien à la ressource ».

### Invites de console (`>>>`)

Les sources copient souvent des exemples depuis la console Python : lignes préfixées par `>>>` (ou `...`), résultats écrits comme du code, parfois dans un bloc ` ```shell ` / ` ```text ` séparé qui commence lui aussi par `>>>`. Dans un bloc ` ```python `, ces chevrons s'affichent comme un opérateur et le code copié provoque une `SyntaxError`.

Réécrire chaque bloc pour qu'il soit copiable et exécutable tel quel :

- retirer les invites `>>>` et `...` ;
- résultat de **1 à 3 lignes** : le mettre en commentaire, juste sous la ligne qui le produit (`# ['a', 'B', 'c']`, `# TypeError: …`) ; fusionner les blocs de sortie séparés dans le bloc de code ;
- résultat de **4 lignes ou plus** (DataFrame, `cv_results_`, rapport de classification, boucle qui affiche plusieurs lignes…) : ne pas le commenter, c'est illisible. Le bloc ` ```python ` ne garde que le code ; juste après, une ligne `Sortie :` puis un bloc ` ```text ` avec le résultat tel qu'affiché. Si un bloc produit plusieurs sorties longues, le découper en morceaux de code suivis chacun de leur sortie, sans couper une boucle ou une fonction ;
- une expression seule (`liste[1]`) n'affiche rien hors de la console : l'entourer de `print(...)` ;
- écrire le résultat tel que Python l'affiche réellement (`print("monjour")` affiche `monjour`, sans guillemets ; les listes s'affichent avec des apostrophes) ;
- pour les valeurs qui changent à chaque exécution (`id()`, nombres aléatoires), ajouter « (le nombre sera différent chez toi) ».

Exécuter chaque bloc réécrit (avec les définitions qui le précèdent dans la page) et vérifier que les commentaires correspondent à la sortie réelle.

Avant :
````
```python
>>> liste = ['a', 'b', 'c']
>>> liste[1]
'b'
```
````

Après :
````
```python
liste = ['a', 'b', 'c']
print(liste[1])
# b
```
````

Sortie longue, après :
````
```python
print(df.describe().round(2))
```

Sortie :

```text
        Age   Fare
count  714.0  891.0
mean    29.7   32.2
...
```
````

### Retours à la ligne

Jekyll (kramdown) n'affiche pas les retours à la ligne simples : deux lignes de texte qui se suivent sont fusionnées en un seul paragraphe. La plateforme d'origine, elle, affichait chaque ligne séparément.

Ajouter **deux espaces en fin de ligne** (saut de ligne Markdown) à chaque ligne de texte suivie d'une autre ligne de texte du même paragraphe.

Avant (rendu sur une seule ligne) :
```markdown
Suis le lien ci-dessous et réalise les exercices.
**N'oublie pas de faire une copie du notebook avant de commencer**
[Python 1.1 Les variables](https://…)
```

Après (`␣` représente une espace, à ne pas écrire tel quel) :
```markdown
Suis le lien ci-dessous et réalise les exercices.␣␣
**N'oublie pas de faire une copie du notebook avant de commencer**␣␣
[Python 1.1 Les variables](https://…)
```

Ne pas ajouter ces espaces :
- à l'intérieur des blocs de code ;
- avant une ligne qui commence un élément de liste, un titre, un tableau, une citation, une balise HTML ou Liquid (`{% … %}`) ;
- avant une ligne d'attribut kramdown (`{:.alert-info}`), qui doit suivre directement son paragraphe ;
- sur la dernière ligne d'un paragraphe.

### Titres

- Supprimer le titre "Sommaire" si présent (Jekyll génère automatiquement la TOC)
- Aligner la hiérarchie des titres sur le thème (voir ci-dessous) : **à vérifier à chaque conversion**, dans `README.md` comme dans `solution.md`

#### Hiérarchie : commencer au `##`

Le thème affiche lui-même le titre de la page (front matter `title`) en `<h1>`, et son sommaire (TOC) est prévu pour une structure qui **commence au `##`**. Beaucoup de sources — en particulier les quests du parcours **infra** — structurent leurs intertitres à partir de `#`. Ne jamais recopier ces niveaux tels quels.

Règles :

- **Aucun `#` dans le corps de la page** : le seul `<h1>` est le titre généré par le thème.
- Les grandes sections sont en `##`, leurs sous-sections en `###`, puis `####`.
- **Pas de décalage aveugle** : relire le plan obtenu et corriger les niveaux incohérents de la source.
  - Source entièrement en `#` / `##` : descendre tous les titres d'un niveau.
  - Source mixte (ex : un seul `# Introduction` puis des `##`) : ne descendre que le `#`.
  - Niveau sauté (`#` suivi de `###`) : ramener la sous-section juste sous sa section (`##` puis `###`).
  - `Quiz`, `Résumé`, `Challenge` sont des sections (`##`), même si la source place le quiz en sous-titre du résumé.
  - Les critères (`Critères de réussite`, `Critères d'acceptation`) sont une sous-section du challenge (`###`).
- Ne pas toucher aux lignes commençant par `#` à l'intérieur des blocs de code (commentaires, shebang).

Avant :
```markdown
# Introduction
# 👉 Les boucles
## La boucle `for`
# ☝️ Résumé
## 📝 Quiz
# 💪 Challenge
# 🧐 Critères d'acceptation
```

Après :
```markdown
## Introduction
## 👉 Les boucles
### La boucle `for`
## ☝️ Résumé
## 📝 Quiz
## 💪 Challenge
### 🧐 Critères d'acceptation
```

Contrôle avant l'enregistrement du brouillon — afficher le plan (hors blocs de code) et vérifier qu'il ne contient aucun `#` seul et aucun niveau sauté :

```bash
awk '/^ *```/{c=!c} !c && /^#{1,6} /' repos/{{DOMAIN}}-{{SLUG}}/README.md
```

`scripts/verify-conversion.py` compare le texte des titres, pas leur niveau : il ne détecte pas ce problème.

### Listes

Avant :
````
✅ Qu'est ce qu'un éditeur de code
✅ Comment installer Visual Studio Code.
````

Après :
```markdown
- ✅ Qu'est ce qu'un éditeur de code
- ✅ Comment installer Visual Studio Code.
```

### Balisage spécial

Avant :
```
:def[HTML]{value="HyperText Markup Language"}
```

Après :
```markdown
HTML (HyperText Markup Language)
```

### alert-info / alert-warning

Avant :
````
```alert-info
Contenu de l'alerte
```
````

Après :
```markdown
Contenu de l'alerte
{:.alert-info}
```

#### Encadrés rares

Certaines sources encadrent presque chaque paragraphe : les recopier tels quels donne des pages saturées de boîtes, où plus rien ne ressort. Un `{:.alert-…}` s'applique à un seul bloc : un encadré de la source qui contient un titre en gras, une liste et un exemple deviendrait trois boîtes.

- Le **texte de cours** (définitions, explications, listes, « Exemple concret », « Utilisations principales »…) reste du texte normal, même s'il est dans un bloc `alert-*` de la source. Un intitulé en gras reste en gras, sans encadré.
- `{:.alert-info}` seulement pour un **point clé** à retenir, une **astuce** pratique ou un **renvoi** vers une autre ressource (et le lien `[Voir la solution](solution){:.alert-info}`).
- `{:.alert-warning}` seulement pour un **piège réel** : erreur fréquente, fuite de données, comportement surprenant du code, sécurité. « Ces notions seront vues plus tard » n'est pas un avertissement.
- **Jamais deux encadrés d'affilée** : fusionner en un seul paragraphe ou déclasser le second en texte normal.
- Viser **3 à 6 encadrés par page** (README), lien solution compris ; 0 à 3 dans `solution.md`.

Ne supprimer aucun texte en appliquant cette règle : seul l'encadrement change.

### xtext story

Avant :
````
```xtext story
Bonjour,
Ceci est un brief.
```
````

Après :
```markdown
> Bonjour,
> Ceci est un brief.
```

### xtext arrow

Avant :
````
```xtext arrow
**🎯 À toi de jouer !**
Ceci est un brief.
```
````

Après :
```markdown
> #### 🎯 À toi de jouer !
> Ceci est un brief.
```

Ajuster le niveau d'intertitre en cohérence avec la hiérarchie de la page.

### xtext intro

Avant :
````
```xtext intro
Dans cette ressource, tu apprendras...
```
````

Après :
```markdown
Dans cette ressource, tu apprendras...
```

Le bloc `xtext intro` est un texte d'introduction — paragraphe standard, pas de bloc quote.

### js live (→ Playground interactif)

Les blocs `js live` contiennent du code HTML/CSS/JS séparé par des marqueurs `!--- nom-fichier.ext`.

1. Séparer le bloc par les marqueurs `!--- `
2. Identifier le type selon le nom du fichier (`.html` → `my_html`, `.css` → `my_css`, `.js` → `my_js`)
3. Générer les blocs `{% capture %}` et l'include `playground.html`

**Avant** :
````
```js live
!--- index.html

<!DOCTYPE html>
<html>...</html>

!--- style.css

:root { ... }
```
````

**Après** :
````markdown
{% capture my_html %}
<!DOCTYPE html>
<html>...</html>
{% endcapture %}

{% capture my_css %}
:root { ... }
{% endcapture %}

{% include playground.html
  id="demo"
  initial_html=my_html
  initial_css=my_css
%}
````

**Variante inline** (un seul type de code) :
````markdown
{% include playground.html
  id="demo"
  initial_html="<h1>Hello</h1>"
%}
````

**Règles** :
- L'`id` doit être unique par page
- Si uniquement HTML : syntaxe inline
- Si HTML + CSS + JS : utiliser les 3 captures
- `default_tab` selon le focus du contenu :
  - `html` (défaut), `css` ou `js`
  - Si le bloc contient uniquement du JS → `default_tab="js"`

### sql live (→ SQL Playground interactif)

Les blocs `sql live` contiennent du code SQL pour un éditeur interactif.

**Avant** :
````
```sql live
SELECT * FROM wizard WHERE lastname = 'Potter';
```
````

**Après** :
````markdown
{% capture initial_query %}
SELECT * FROM wizard WHERE lastname = 'Potter';
{% endcapture %}

{% include sql-playground.html
  id="sql-demo"
  query=initial_query
%}
````

**Variante avec schema** (si le bloc contient CREATE TABLE + INSERT) :

**Avant** :
````
```sql live
CREATE TABLE wizard (
  id INTEGER PRIMARY KEY,
  firstname TEXT
);

INSERT INTO wizard VALUES (1, 'Harry');

SELECT * FROM wizard;
```
````

**Après** :
````markdown
{% capture db_schema %}
CREATE TABLE wizard (
  id INTEGER PRIMARY KEY,
  firstname TEXT
);

INSERT INTO wizard VALUES (1, 'Harry');
{% endcapture %}

{% capture initial_query %}
SELECT * FROM wizard;
{% endcapture %}

{% include sql-playground.html
  id="sql-demo"
  schema=db_schema
  query=initial_query
%}
````

**Règles** :
- L'`id` doit être unique par page
- Si le bloc contient uniquement des requêtes SELECT → pas de `schema`
- Si le bloc contient CREATE TABLE/INSERT → extraire dans `schema`
- Le contenu reste fidèle au JSON source

**Compatibilité MySQL → SQLite** :
Le SQL playground utilise sql.js (SQLite). Appliquer les transformations suivantes au `schema` :

| MySQL | SQLite |
|-------|--------|
| `INT NOT NULL AUTO_INCREMENT` | `INTEGER PRIMARY KEY` |
| `VARCHAR(n)` | `TEXT COLLATE NOCASE` |
| `BOOLEAN DEFAULT 0` | `INTEGER DEFAULT 0` |
| `DATE DEFAULT NULL` | `TEXT DEFAULT NULL` |
| `\'` (échappement apostrophe) | `''` (double apostrophe) |
| `'0'`, `'1'` (entiers en string) | `0`, `1` (entiers natifs) |

Ajouter `COLLATE NOCASE` aux colonnes TEXT pour rendre les comparaisons insensibles à la casse (comportement MySQL par défaut).

Ne pas modifier les requêtes SELECT.

### quests (liens vers autres quests)

Avant :
````
```quests
2114
```
````

Après :
```markdown
[Titre de la quest cible](URL_DEPLOYEMENT)
```

Utiliser l'URL de déploiement depuis `registry.jsonl` :
```
grep(pattern="\"id\": *{{quest_id}},", path=".", include="registry.jsonl")
```
Extraire le champ `site_url` de la ligne JSON retournée.
Si la quest cible n'est pas dans le registre, avertir l'utilisateur et lui demander quoi faire.

Exception : si le bloc `quests` sert à imposer la ressource précédente (voir « Pré-requis » ci-dessous), il devient la section `## Pré-requis`, pas un lien isolé.

### Pré-requis (ressources d'une suite)

Les ressources se font en autonomie : on ne bloque pas l'apprenant, on lui indique ce qu'il doit avoir fait avant. Ne jamais garder de message du type « Merci de terminer la quête précédente en premier ! » (souvent un ` ```alert-warning ` suivi d'un bloc ` ```quests `).

Quand la ressource fait partie d'une suite numérotée (ex : « 3.3 Python - … », « JS Basics 06 - … ») ou que la source impose une ressource précédente, ajouter une section `## Pré-requis` avec **un seul lien, vers la ressource précédente** de la suite :

```markdown
## Pré-requis

Avoir validé la ressource suivante :

[Voir la ressource "{{TITRE_PRECEDENT}}"](https://simplonco.github.io/{{SLUG_PRECEDENT}}/)
```

- **Place** : juste après la section `## Objectifs`, avant le titre `##` suivant. Sans section Objectifs, en tête de page, juste après le front matter.
- **Ordre de la suite** : suivre la numérotation des titres. Quand deux ressources ont le même numéro, la version « Introduction » passe avant la version complète ; dans les autres cas, demander l'ordre à l'utilisateur.
- **URL** : `site_url` de la ressource précédente dans `registry.jsonl`. Si elle n'est pas encore déployée, utiliser son URL GitHub Pages future (`https://simplonco.github.io/{{DOMAIN}}-{{SLUG}}/`) et signaler à l'utilisateur que le lien ne marchera qu'après son déploiement.
- **Première ressource de la suite** : pas de section Pré-requis.
- **Conversion de plusieurs quests d'une même suite** : relier chaque ressource à la précédente. Si la suite existe déjà en partie (ressources déployées), proposer d'ajouter aussi la section aux ressources existantes ; leur mise à jour en ligne est un nouveau push, à faire seulement avec l'accord de l'utilisateur.

### ressource

Avant :
````
```ressource
https://example.com
# Titre de la ressource
Description de la ressource
```
````

Après :
```markdown
**Titre de la ressource**

Description de la ressource

[https://example.com](https://example.com)
{:.alert-info}
```

### solution (deux cas)

**Cas 1 — Solution de challenge en bas de page** :
Le bloc `solution` contient la réponse au challenge final → fichier `solution.md` séparé.

Avant (dans le README.md) :
````
````solution
# Solution du challenge
Contenu de la solution...
````
````

Après (dans README.md) :
```markdown
---

[Voir la solution](solution){:.alert-info}
```

**Cas 2 — Solution inline** :
Si la solution apparaît au milieu du texte → bloc `<details>` :

```markdown
<details markdown="1">
<summary>Voir la solution</summary>

Contenu de la solution...

</details>
```

### Quiz

Le JSON source peut contenir des quiz au format :
```quiz
# Question ?
[x] A
[] B
[] C
[] D
```

Convertir en :
````markdown
{% capture quiz_data %}
[{"question": "Question ?", "options": ["A", "B", "C", "D"], "correct": 0}]
{% endcapture %}
{% include quiz.html data=quiz_data %}
````

### youtube

Avant :
````
```youtube
https://www.youtube.com/watch?v=VIDEO_ID
```
````

Après :
```markdown
[Voir la vidéo YouTube](https://www.youtube.com/watch?v=VIDEO_ID)
```

Le thème auto-détecte les URLs YouTube et les remplace par des iframes embed.

### tabs (→ dépliants)

Les blocs `tabs` contiennent des onglets séparés par des marqueurs `!--- nom-onglet`.

Avant :
````
````tabs
!--- Ubuntu
Tape simplement cette commande
```sh
sudo apt install gh
```

!--- Mac OS
Tape simplement cette commande
```sh
brew install gh
```
````
````

Après :
```markdown
<details markdown="1">
<summary>Ubuntu</summary>

Tape simplement cette commande
```sh
sudo apt install gh
```

</details>

<details markdown="1">
<summary>Mac OS</summary>

Tape simplement cette commande
```sh
brew install gh
```

</details>
```

Règles :
- Séparer par les marqueurs `!--- `
- Le nom après `!---` devient le `<summary>`
- Garder une ligne vide avant et après le `<summary>`

### mermaid (→ image)

1. Encoder le code mermaid en base64
2. Télécharger l'image depuis `https://mermaid.ink/img/{base64}`
3. Sauvegarder dans `images/` avec un nom descriptif
4. Remplacer le bloc par une image markdown

Commande :
```bash
echo 'CODE_MERMAID' | base64 | tr -d '\n' | xargs -I {} curl -sL -o images/nom-image.png "https://mermaid.ink/img/{}"
```

### stepper

Les blocs ````````stepper` sont en **pass-through** — le plugin `jekyll-stepper` gère le rendu.

Format attendu (4 backticks) :
`````markdown
````stepper
# Titre de l'étape 1
Contenu markdown de l'étape 1.

# Titre de l'étape 2
Contenu markdown de l'étape 2.
````
`````

Les blocs steppers utilisent 4 backticks pour permettre l'imbrication de blocs de code à 3 backticks.

**Aucune option après `stepper`** : le plugin ne détecte que la ligne ` ````stepper ` exacte. Une source en ` ````stepper nonLinear ` doit devenir ` ````stepper ` ; sinon le bloc s'affiche en texte brut.

### Liens vers des ressources externes

- Récupérer le titre de la page web pour le titre de la ressource
- Formater : `[Titre de la ressource](URL)`

---

## Front Matter des pages

### Page principale
```yaml
---
title: {{TITLE}}
description: {{DESCRIPTION}}
show_toc: true
---
```

### Page solution
```yaml
---
title: {{TITLE}} - Solution
description: {{DESCRIPTION}}
show_toc: true
parent: titre-de-la-page-principale
---
```

---

## Templates

Les templates se trouvent dans `templates/` :
- `_config.yml` : Configuration Jekyll avec le thème simplonline
- `Gemfile` : Dépendances Ruby (jekyll, webrick, jekyll-remote-theme, jekyll-readme-index, jekyll-stepper)
- `.gitignore` : Fichiers à ignorer (_site/, .jekyll-cache/, etc.)
- `jekyll.yml` : Workflow GitHub Actions pour le déploiement

---

## Structure d'un dépôt généré

```
repos/{{DOMAIN}}-{{SLUG}}/
├── README.md                  # Page principale (content)
├── solution.md                # Page solution (si existe)
├── challenge.ipynb            # Notebook du challenge (si la quest en utilise un, voir Étape 7.2)
├── images/                    # Images téléchargées
├── _config.yml                # Config Jekyll
├── Gemfile                    # Dépendances
├── .gitignore                 # Fichiers à ignorer
└── .github/
    └── workflows/
        └── jekyll.yml         # Workflow GitHub Actions
```

---

## Artefacts du thème

Ces fonctionnalités sont gérées automatiquement par le thème Jekyll Simplonline — aucune conversion nécessaire.

### YouTube (auto-détection JS)
Le module `YouTubeEmbedder` détecte automatiquement les URLs YouTube et les remplace par des iframes embed (16:9, `youtube-nocookie.com`).

### Stepper (plugin Jekyll)
Le plugin `jekyll-stepper` convertit les blocs stepper en composants accordion avec navigation Previous/Next.

### Playground — Console (auto-détection)
Le playground affiche automatiquement la sortie console du code exécuté ainsi que les erreurs JavaScript.

### Quiz (include Jekyll)
Les quiz sont convertis en utilisant `{% include quiz.html %}`.

### SQL Playground (include Jekyll)
Le SQL Playground affiche un éditeur SQL interactif avec exécution dans le navigateur via sql.js (SQLite compilé en WebAssembly). Aucun serveur requis. sql.js est lazy-loadé uniquement quand un `sql-playground` est présent (~700 KB WASM).

---

## Commandes Jekyll pour test local

### Installation des dépendances
```bash
cd repos/{{DOMAIN}}-{{SLUG}}
bundle install
```

### Lancer le serveur local
```bash
bundle exec jekyll serve --livereload
```

Le site sera disponible sur `http://localhost:4000`

---

## Limitations

- Les emojis dans les titres sont supprimés lors du slugifield
- Les images externes sont téléchargées dans le dossier `/images` et les URLs réécrites
- Les liens vers d'autres quests utilisent le format `quest-{id}` si le slug n'est pas connu
- `alert-error` et `alert-success` ne sont pas supportés — convertis en `alert-warning` et `alert-info`
