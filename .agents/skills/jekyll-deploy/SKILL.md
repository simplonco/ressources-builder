---
name: jekyll-deploy
description: Déploie un site Jekyll sur GitHub Pages. Crée le dépôt distant, active GitHub Pages, initialise Git et pousse le premier commit. Ajoute la fiche au registre (registry.jsonl) au statut Terminé.
---

# Skill: Jekyll Deploy

Déploie un site Jekyll existant sur GitHub Pages. Ce skill se concentre uniquement sur la création du dépôt distant, l'activation de GitHub Pages et le push initial.

## Quand utiliser ce skill

- L'utilisateur veut pousser un dépôt Jekyll local vers GitHub
- L'utilisateur veut activer GitHub Pages sur un dépôt
- L'étape de déploiement d'une conversion de quest (après `jekyll-create`)

## Responsabilités

1. Vérifier l'état pré-requis (dossier local, dépôt distant absent, workflow présent)
2. Créer le dépôt distant sur GitHub
3. Activer GitHub Pages
4. Initialiser Git et pousser le premier commit (après confirmation explicite)
5. Vérifier que le déploiement a réellement réussi
6. Ajouter la fiche au registre (`registry.jsonl` statut `done`) et retirer la ligne de `REGISTRY.md`

## Prérequis

- Le dossier du site Jekyll doit exister dans `repos/`
- Le dossier doit contenir au minimum `_config.yml` et `README.md`
- Le fichier `.github/workflows/jekyll.yml` doit être présent (sinon copier depuis le template)
- L'outil `gh` (GitHub CLI) doit être installé et authentifié
- Le dépôt ne doit pas déjà exister sur GitHub

## Flux de travail

### Étape 1 : Informations de déploiement

Demander à l'utilisateur (si non renseigné) :
- **Nom du dépôt** : au format `{domain}-{slug}` (ex: `dev-web-installer-et-utiliser-visual-studio-code`)
- **Organisation** : `simplonco` (par défaut)
- **Visibilité** : public (par défaut)
- **Description** : description de la ressource (optionnel)

### Étape 2 : Vérifications préalables

1. **Vérifier que le dossier local existe** dans `repos/`
2. **Vérifier que le dépôt n'existe pas déjà sur GitHub** :
   ```bash
   gh repo view simplonco/{repo-name} 2>&1
   ```
   Si le dépôt existe déjà → avertir l'utilisateur et demander s'il faut écraser ou annuler.
3. **Vérifier que `jekyll.yml` est présent** dans `.github/workflows/` :
   ```bash
   ls repos/{repo-name}/.github/workflows/jekyll.yml
   ```
   Si absent → le copier depuis `templates/jekyll.yml`.

### Étape 3 : Créer le dépôt distant

```bash
gh repo create simplonco/{repo-name} \
  --public \
  --description "Description de la ressource" \
  --add-readme=false \
  --gitignore=none \
  --license=none
```

### Étape 4 : Activer GitHub Pages

```bash
gh api repos/simplonco/{repo-name}/pages -X POST -f build_type=workflow
```

### Étape 5 : Git init, commit et push

```bash
cd repos/{repo-name}

# Initialiser le dépôt Git
git init

# Ajouter le remote SSH (alias github.com-simplon, voir note ci-dessous)
git remote add origin git@github.com-simplon:simplonco/{repo-name}.git

# Ajouter tous les fichiers
git add .

# Premier commit
git commit -m "Initial commit: setup Jekyll site"

# Push vers GitHub
git push -u origin main
```

**Note SSH** : le push passe par l'alias `github.com-simplon`, défini dans `~/.ssh/config` et associé à la clé du compte membre de `simplonco`. Avec `git@github.com:`, git utilise la clé par défaut et le push est refusé. Si l'alias n'existe pas sur la machine (`ssh -T git@github.com-simplon` échoue), revenir à `git@github.com:simplonco/{repo-name}.git`.

### Étape 6 : Vérification post-push

Vérifier que le déploiement a bien démarré :

```bash
gh run list --repo simplonco/{repo-name} --limit 1
```

Si le build échoue → afficher les logs et aider à diagnostiquer.

Si le dépôt contient un `challenge.ipynb` (voir `jekyll-create`, Étape 7.2), vérifier que le notebook est bien accessible depuis GitHub, car c'est ce fichier qu'ouvre le lien Colab des pages :

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://raw.githubusercontent.com/simplonco/{repo-name}/main/challenge.ipynb
```

Un code autre que `200` (dépôt privé, fichier absent) → le signaler à l'utilisateur : le lien `https://colab.research.google.com/github/simplonco/{repo-name}/blob/main/challenge.ipynb` ne fonctionnera pas.

### Étape 7 : Enregistrement dans le registre

La ressource passe du statut « En cours » (REGISTRY.md) à « Terminé » (registry.jsonl).

#### 7.1 Générer le résumé et les topics

1. Lire le `README.md` du dépôt local (`repos/{repo-name}/`)
2. Générer un résumé concis (2-4 phrases) décrivant :
   - Le sujet de la ressource
   - Le public cible (niveau)
   - Les contenus principaux (exercices, vidéos, quiz...)
   - Les prérequis éventuels

3. **Proposer les topics** :
   a. Extraire les notions/technologies du contenu markdown :
      - Section « Notions abordées »
      - Titre et description
      - Langages de programmation dans les blocs de code
      - Concepts clés du sujet
   
   b. Lister les topics existants dans `registry.jsonl` :
      ```
      grep(pattern='"topics":', path=".", include="registry.jsonl")
      ```
      Extraire et dédoublonner tous les topics utilisés.
   
   c. Croiser : topics détectés ∩ topics existants → proposals prioritaires.
   
   d. Appeler l'outil `question` avec `{ "questions": [{ "question": "Topics pour cette ressource ? (topics existants en priorité)", "header": "Topics", "multiple": true, "options": [{"label": "topic1", "description": "existe déjà"}, {"label": "topic2", "description": "existe déjà"}, {"label": "topic-nouveau", "description": "nouveau"}] }] }`. Ajouter une option saisie libre pour des topics non détectés.
   
   e. **Avertissement doublons** : si un topic proposé est très similaire à un topic existant (ex: `js` vs `javascript`), avertir et suggérer la forme existante.

4. **Proposer le niveau** :
   a. Déduire le niveau du contenu (public visé, prérequis, complexité des notions). Seules trois valeurs sont autorisées : `débutant`, `intermédiaire`, `avancé`.

   b. Appeler l'outil `question` avec `{ "questions": [{ "question": "Niveau de cette ressource ?", "header": "Niveau", "options": [{"label": "débutant", "description": "..."}, {"label": "intermédiaire", "description": "..."}, {"label": "avancé", "description": "..."}] }] }`, en plaçant le niveau déduit en premier avec la mention « (suggéré) » dans sa description.

   c. Le résumé doit mentionner le même niveau que le champ `level` (ex: « Niveau débutant. »).

#### 7.2 Ajouter la fiche au registre

Ajouter une entrée dans `registry.jsonl` avec le statut `done` :

```json
{"id": {{quest_id}}, "title": "{{TITRE}}", "domain": "{{DOMAIN}}", "level": "{{NIVEAU}}", "slug": "{{DOMAIN}}-{{SLUG}}", "status": "done", "topics": [{{TOPICS}}], "repo_url": "https://github.com/simplonco/{{DOMAIN}}-{{SLUG}}", "site_url": "https://simplonco.github.io/{{DOMAIN}}-{{SLUG}}/", "summary": "{{RÉSUMÉ}}"}
```

Note : le champ `id` est optionnel (uniquement pour les ressources créées via quest JSON). Le champ `level` est obligatoire et vaut `débutant`, `intermédiaire` ou `avancé`.

Si la ligne « En cours » de `REGISTRY.md` se termine par `— import de {URL}` (ressource importée par le skill `wcs-import`), ajouter le champ `"source_url": "{URL}"` à l'entrée, sans `id`.

#### 7.3 Régénérer les registres

```bash
python3 scripts/generate-registry.py
```

Cela met à jour automatiquement :
- Les tableaux dans `registry/{domaine}.md`
- Les compteurs dans `REGISTRY.md`

#### 7.4 Retirer la ligne de REGISTRY.md

Ouvrir `REGISTRY.md` et supprimer la ligne correspondante dans la section « En cours ». Le compteur est mis à jour automatiquement par `generate-registry.py`.

### Étape 8 : Confirmation

Résumer les actions effectuées :
- Dépôt GitHub créé : `https://github.com/simplonco/{repo-name}`
- GitHub Pages activé : `https://simplonco.github.io/{repo-name}/`
- Fiche dans le registre : ajoutée avec statut `Terminé` dans `registry.jsonl`
- Ligne « En cours » retirée de `REGISTRY.md`
- **L'archivage local est une commande séparée** (ex: `Archive quest-{id}`) — elle déplace le JSON et le repo local vers les archives
- Appeler l'outil `question` avec `{ "questions": [{ "question": "Le déploiement est terminé. Archiver les fichiers locaux ?", "header": "Archivage", "options": [{"label": "Oui", "description": "Déplacer le JSON et le repo vers archives/"}, {"label": "Non", "description": "Laisser les fichiers en place"}] }] }` pour demander à l'utilisateur s'il veut archiver les fichiers locaux.

## Workflow GitHub Actions

Le fichier `.github/workflows/jekyll.yml` doit être présent dans le dépôt. Si absent, le copier depuis le template :

```yaml
name: Deploy Jekyll site to Pages

on:
  push:
    branches: ["main"]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: "pages"
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Setup Ruby
        uses: ruby/setup-ruby@4e97ecde5048e1e0816923020652678063ffbf65 # v1.339.0
        with:
          ruby-version: '3.3'
          bundler-cache: true
          cache-version: 0
      - name: Setup Pages
        id: pages
        uses: actions/configure-pages@v5
      - name: Build with Jekyll
        run: bundle exec jekyll build --baseurl "${{ steps.pages.outputs.base_path }}"
        env:
          JEKYLL_ENV: production
      - name: Upload artifact
        uses: actions/upload-pages-artifact@v3

  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    needs: build
    steps:
      - name: Deploy to GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v5
```

## URL de déploiement

Après le push, le site sera accessible sur :
```
https://simplonco.github.io/{repo-name}/
```

Le build prend quelques minutes. Vérifier le statut dans l'onglet Actions du dépôt GitHub.

## Erreurs courantes

| Erreur | Cause | Solution |
|--------|-------|----------|
| `gh: not found` | Dépôt pas encore créé | Exécuter `gh repo create` |
| `Pages not enabled` | GitHub Pages non activé | Exécuter `gh api .../pages -X POST` |
| `Permission denied` | Pas les droits sur l'org | Vérifier l'authentification `gh auth status` |
| Build échoue | Gemfile manquant ou incompatible | Vérifier que `Gemfile` est présent et à jour |
| Dépôt déjà existant | Double déploiement | Vérifier avec `gh repo view` avant création |

---

## Commandes utiles

### Vérifier le statut du dépôt
```bash
gh repo view simplonco/{repo-name}
```

### Vérifier le statut de GitHub Pages
```bash
gh api repos/simplonco/{repo-name}/pages
```

### Voir les builds GitHub Actions
```bash
gh run list --repo simplonco/{repo-name}
```

### Forcer un rebuild
```bash
gh api repos/simplonco/{repo-name}/pages/builds -X POST
```
