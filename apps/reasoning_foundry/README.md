# Reasoning Foundry

Depuis la racine du dépôt, lancez l’[app Reasoning Foundry](http://127.0.0.1:8505).

```sh
.venv/bin/python apps/reasoning_foundry/app.py
```

Foundry utilise `artifacts/db/foundry.sqlite3` pour les
comptes, les habilitations et les avis, et charge le catalogue depuis l’édition
fiscale épinglée. La connexion est obligatoire. Sur une base neuve, créez
d’abord un compte local. Les options `--store` et `--port` permettent de
choisir une autre base ou un autre port.

Foundry reconnaît aussi les anciennes bases `foundry.sqlite3` dans
`artifacts/reasoning-foundry/tax-law/` et `artifacts/reasoning-foundry/tax-law-pilot-2/`.
Après migration, une commande qui mentionne un ancien chemin absent ouvre la
base existante. Si plusieurs bases existent, choisissez un fichier avec
`--store`. Utilisez ce même fichier comme source pour la copie de travail.

## Compte local

Dans l’interface locale, tout compte connecté peut consulter les fiches
complètes, proposer des sources ou des typologies et déposer un avis sur une
réponse. Utilisez votre compte existant ou créez-en un avec cette commande.

```sh
.venv/bin/python apps/reasoning_foundry/app.py --create-user expert@example.invalid --name "Expert"
```

## Démonstration

Explorer présente uniquement **20 cas d’entraînement du Pilot 4** issus de
[l’export D](../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t3-export-001/README.md).
Chacun des cinq sujets comprend un cas facile, un cas moyen et sa variante,
ainsi qu’un cas difficile. Le Pilot 4 a conservé les identifiants `P2-…`, les
énoncés et les réponses. Les [explications révisées](../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t2-explanations-001/README.md)
ont fait l’objet d’une relecture indépendante par IA. Explorer ne charge aucun
cas de validation ou de test.

1. Dans **Explorer**, utilisez **Affiner par typologie** pour filtrer les sujets et problèmes. Ouvrez par exemple le [cas d’amortissement d’un véhicule](http://127.0.0.1:8505/?case=P2-CH-07.2%401) et sa variante.
2. Lisez la question, les faits et les sources. **Réponse** donne les conclusions retenues. Ouvrez **Raisonnement** pour suivre les liens par étape, et **Justification de la réponse** pour lire les justifications, les informations manquantes et les alternatives. **Provenance et relecture** identifie le lot, les versions et le motif de la décision documentaire.
3. En haut de la fiche, choisissez **Donner un avis sur ce cas**. **Revenir à la fiche** abandonne le brouillon. **Enregistrer le dépôt** crée un reçu lié à la version exacte de la réponse affichée. **Suivre les demandes** affiche son état courant et **Historique** conserve les événements datés. L’onglet **Contribuer** accepte aussi les propositions de sources et de typologies.

La relecture documentaire, l’avis d’un expert et l’autorisation d’entraînement sont trois décisions distinctes. Un dépôt conserve l’avis sans déclencher de traitement. Les versions actuelles ont un usage d’ingénierie et de revue internes.

## Domaines, cas de base et variantes

Tous les éléments d’Explorer sont des **cas pratiques**. Un **cas de base** regroupe
ses variantes sous **Voir les variantes**. Une **variante** ouvre sa propre fiche
et donne accès au cas de base. La recherche retrouve aussi les variantes repliées.
Une fiche sans lien de variante n’a pas de badge.

Le catalogue `foundry-cases-1` utilise `domain` et `case`. Pour un cas, `domains`
contient les identifiants de domaines, `variant_of` désigne la version du cas de
base ou vaut `null`, et `group` conserve le groupe de partition. Le bloc `origin`
fixe le lot, la version et l’empreinte de la fiche consultable. Le manifeste T3
conserve les empreintes des données originales. Le catalogue ne recopie pas les réponses. Les contrats et lots rf-2 conservent leurs champs `family`
et `scenario` pour la compatibilité. Les fiches fiscales acceptent aussi les liens `?scenario=…`.

Pour reproduire le catalogue des cas consultables à partir de l’édition locale :

```sh
.venv/bin/python -B scripts/reasoning/export_foundry_case_catalog.py > /tmp/foundry-case-catalog.json
```

Installez les lots locaux `20261229-t1-migration-001` (dossiers d’entraînement et
sources), `20261229-t2-explanations-001` (explications et relectures) et
`20261229-t3-export-001` (manifeste et `train-d.jsonl`) dans
`artifacts/reasoning-foundry/tax-law-pilot-4/`. Foundry vérifie les empreintes
et la décision finale de chaque fiche sélectionnée. Si le lot T3 manque,
le catalogue reste indisponible.

Le test de démarrage et d’habilitation installe une édition dans un répertoire
temporaire sans historique.

```sh
PYTHONPATH=src:tests .venv/bin/python -B -m pytest -q tests/reasoning_foundry/test_published_catalog.py
```

## Atelier d’administration sur une copie temporaire

L’atelier active le circuit manuel distinct. Utilisez une copie SQLite privée
avec les manifestes, éditions originales et reçus de calcul d’origine.
Si vous avez choisi une base avec `--store`, indiquez le même chemin dans
`RF_STORE` avant la copie. Sinon, le script recherche la base comme le lanceur.

```sh
RF_WORK=$(mktemp -d) &&
PYTHONPATH=src .venv/bin/python - "$RF_WORK/atelier.sqlite" "${RF_STORE:-}" <<'PY' &&
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

from knowledge_foundry.applications.contributors.http import default_store
from knowledge_foundry.shared.paths import REPOSITORY_ROOT

requested = Path(sys.argv[2]) if sys.argv[2] else None
store = default_store(REPOSITORY_ROOT / "artifacts", "foundry", requested)
with closing(sqlite3.connect(store.resolve().as_uri() + "?mode=ro", uri=True)) as source, \
     closing(sqlite3.connect(sys.argv[1])) as target:
    source.backup(target)
PY
.venv/bin/python apps/reasoning_foundry/app.py --store "$RF_WORK/atelier.sqlite" --atelier
```

Utilisez un compte administrateur existant sur la copie ou créez-en un avec
`--create-user`, `--name` et `--admin`. Pour un compte nominatif, ajoutez
`internal` et les habilitations nécessaires avec `--foundry-role`. Les habilitations spécialisées
sont `admission`, `authorize`, `operator`, `owner` et `release`. Le serveur
vérifie les droits à chaque action. Une source URL attend une copie locale de
la même édition avant admission.

Dans **Suivre les demandes**, passez en Production, qualifiez un dépôt admissible
et autorisez une demande manuelle avec ses entrées, sorties, limites et revues.
Téléchargez son paquet, déclarez le lancement, puis importez le résultat JSON
(`result` et `changes`). Examinez l’impact, consignez les revues par version
et validez une nouvelle version interne uniquement avec l’habilitation requise.
Après un changement de mode, revérifiez l’autorisation. Consultez les
[contrats et la consigne opérateur](../../doc/reasoning-foundry/contracts-and-workflow.md#manual-contributors-operation).

Pour exercer ce parcours sans les données internes, générez le lot fictif dans une autre base.

```sh
.venv/bin/python examples/reasoning-foundry/replay.py "$RF_WORK/colis"
.venv/bin/python apps/reasoning_foundry/app.py --store "$RF_WORK/colis.sqlite" --create-user colis@example.invalid --name "Responsable du test" --admin
.venv/bin/python apps/reasoning_foundry/app.py --store "$RF_WORK/colis.sqlite" --atelier --foundry-fixture "$RF_WORK/colis"
```

**Reprise.** Sauvegardez SQLite et rouvrez la copie avec le même catalogue et les
mêmes options. Vérifiez le mode, la base et le dernier événement. Une base périmée
ou un résultat divergent demande une nouvelle qualification du périmètre et une
demande liée à la base courante. Une demande exportée ne dispense pas de revérifier
le mandat au moment du lancement.
