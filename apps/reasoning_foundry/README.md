# Reasoning Foundry

Depuis la racine du dépôt, lancez l’[app Reasoning Foundry](http://127.0.0.1:8505).

```sh
.venv/bin/python apps/reasoning_foundry/app.py
```

[Corpus LCB-FT](../contributors/README.md) reste une app indépendante sur le port 8503.
Les deux apps peuvent utiliser les mêmes comptes SQLite locaux, mais chacune ne sert
que ses cas pratiques, sources, pièces jointes, contributions et historiques.
Les sessions sont distinctes. `--store` et `--port` permettent de choisir une autre
base ou un autre port.

## Compte local

Si le compte existe déjà, ne le recréez pas. Accordez `internal` pour consulter et
contribuer. Pour lire les réponses fiscales et déposer un avis sur une réponse, ajoutez
`expert` ou `independent_reviewer` selon le mandat.

```sh
.venv/bin/python apps/reasoning_foundry/app.py --create-user expert@example.invalid --name "Expert"
.venv/bin/python apps/reasoning_foundry/app.py --foundry-role expert@example.invalid internal
.venv/bin/python apps/reasoning_foundry/app.py --foundry-role expert@example.invalid expert
```

## Démonstration

Explorer présente **44 cas pratiques** avec les lots installés. Les 21 fiches KYC, BO et KYC + BO utilisent la réponse B3 retenue pour chaque cas, y compris les six réponses corrigées. Les 23 fiches de droit fiscal utilisent les réponses T3 de la version cumulative `expansion`. Les cinq dossiers consultables du pilote y figurent déjà. Les neuf cas fiscaux scellés restent dans le lot d’évaluation hors application. [Sélection B3](../../artifacts/reasoning-foundry/20261129-dossiers-001/references-revues.json) · [Catalogue T3](../../artifacts/archive/reasoning-foundry/20261207-t3-001/README.md)

1. Dans **Explorer**, sélectionnez un domaine. **Affiner par typologie** propose ses sujets, catégories et problèmes. Ouvrez par exemple le [cas KYC](http://127.0.0.1:8505/?case=d-773ef9c92aad%401), le [cas BO](http://127.0.0.1:8505/?case=d-69cbf3c26a42%401) ou le [cas fiscal du teneur de compte](http://127.0.0.1:8505/?case=df-01a%401).
2. Lisez la question, les faits et les sources. **Réponse** reprend les conclusions rédigées avec le cas et retenues après relecture. **Raisonnement** reprend les constats, les informations manquantes, les alternatives et les passages cités. **Provenance et relecture** identifie le lot, la réponse versionnée et la décision documentaire.
3. Depuis la réponse, choisissez **Donner un avis sur cette réponse**. **Revenir à la fiche** abandonne le brouillon. **Enregistrer le dépôt** crée un reçu sur la version exacte. **Suivre les demandes** affiche son état courant et **Historique** conserve les événements datés. L’onglet **Contribuer** accepte aussi les propositions de sources et de typologies.

La relecture documentaire, l’avis d’un expert et l’autorisation d’entraînement sont trois décisions distinctes. Un dépôt conserve l’avis sans déclencher de traitement. Les versions actuelles ont un usage d’ingénierie et de revue internes.

La prochaine édition T3 conserve les 23 cas fiscaux consultables et leurs réponses. Elle ajoute les étapes, les liens vers les étapes précédentes et les passages qui les étayent, puis fait relire le tout avant affichage. La qualification du dataset reste séparée. [Plan et passation fiscale](../../doc/tax-law-training-development-plan.md#active-next-session-handoff)

## Domaines, cas de base et variantes

Tous les éléments d’Explorer sont des **cas pratiques**. Un **cas de base** regroupe
ses variantes sous **Voir les variantes**. Une **variante** ouvre sa propre fiche
et donne accès au cas de base. La recherche retrouve aussi les variantes repliées.
Une fiche sans lien de variante n’a pas de badge.

Le catalogue `foundry-cases-1` utilise `domain` et `case`. Pour un cas, `domains`
contient les identifiants de domaines, `variant_of` désigne la version du cas de
base ou vaut `null`, et `group` conserve le groupe de partition. Le bloc `origin`
fixe le lot, la version et l’empreinte du contenu relu. Le catalogue ne recopie
pas les réponses. Les contrats et lots rf-2 conservent leurs champs `family`
et `scenario` pour la compatibilité. Les anciens liens `?scenario=…` restent valides.

Pour reproduire le catalogue des cas consultables à partir des lots locaux :

```sh
.venv/bin/python -B scripts/export_foundry_case_catalog.py > /tmp/foundry-case-catalog.json
```

Un prochain lot fiscal peut épingler son `case-catalog.json` au même format dans
son manifeste. Foundry le vérifie contre les versions de consultation avant de
lire les variantes. Le catalogue de consultation n’est pas un export d’entraînement.

## Atelier d’administration sur une copie temporaire

L’atelier active le circuit manuel distinct. Utilisez une copie SQLite privée
avec les manifestes, éditions originales et reçus de calcul d’origine.

```sh
RF_WORK=$(mktemp -d)
.venv/bin/python - "$RF_WORK/atelier.sqlite" <<'PY'
from contextlib import closing
import sqlite3
import sys

with closing(sqlite3.connect("file:artifacts/contributions/contributions.sqlite3?mode=ro", uri=True)) as source, \
     closing(sqlite3.connect(sys.argv[1])) as target:
    source.backup(target)
PY
.venv/bin/python apps/reasoning_foundry/app.py --store "$RF_WORK/atelier.sqlite" --atelier
```

Utilisez un compte administrateur existant sur la copie ou créez-en un avec
`--create-user`, `--name` et `--admin`. Pour un compte nominatif, ajoutez les
habilitations nécessaires avec `--foundry-role`. Les habilitations spécialisées
sont `admission`, `authorize`, `operator`, `owner` et `release`. Le serveur
vérifie les droits à chaque action. Une source URL attend une copie locale de
la même édition avant admission.

Dans **Suivre les demandes**, passez en Production, qualifiez un dépôt admissible
et autorisez une demande manuelle avec ses entrées, sorties, limites et revues.
Téléchargez son paquet, déclarez le lancement, puis importez le résultat JSON
(`result` et `changes`). Examinez l’impact, consignez les revues par version
et validez une nouvelle version interne uniquement avec l’habilitation requise.
Après un changement de mode, revérifiez l’autorisation. Consultez les
[contrats et la consigne opérateur](../../doc/reasoning-foundry.md#manual-contributors-operation).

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
