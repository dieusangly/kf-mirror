# Reasoning Foundry

Depuis la racine du dépôt, lancez l’[app Reasoning Foundry](http://127.0.0.1:8505).

```sh
.venv/bin/python apps/reasoning_foundry/app.py
```

[Corpus LCB-FT](../contributors/README.md) reste une app indépendante sur le port 8503.
Les deux apps peuvent utiliser les mêmes comptes SQLite locaux, mais chacune ne sert
que ses scénarios, sources, pièces jointes, contributions et historiques.
Les sessions sont distinctes. `--store` et `--port` permettent de choisir une autre
base ou un autre port.

## Compte local

Si le compte existe déjà, ne le recréez pas. Accordez `internal` pour consulter et
contribuer. Pour lire les trajectoires fiscales et déposer un avis DF, ajoutez
`expert` ou `independent_reviewer` selon le mandat.

```sh
.venv/bin/python apps/reasoning_foundry/app.py --create-user expert@example.invalid --name "Expert"
.venv/bin/python apps/reasoning_foundry/app.py --foundry-role expert@example.invalid internal
.venv/bin/python apps/reasoning_foundry/app.py --foundry-role expert@example.invalid expert
```

## Démonstration

- **Explorer**. Avec T3 et T4 installés, affiche 35 scénarios par défaut.
  KYC (Connaissance de la clientèle), BO (Bénéficiaires effectifs) et KYC + BO
  regroupent 21 scénarios. DF (Droit fiscal) en présente 14 avec deux trajectoires
  retenues. L’option **Inclure les dossiers DF sans paire retenue** rend accessibles
  les 9 autres dossiers publiés. Les cas d’évaluation scellés restent privés.
  Pour parcourir les sources, passages ou jugements, ouvrez **Choisir un type de fiche**.
- **Comparer**. Ouvrez [df-01a@1](http://127.0.0.1:8505/?scenario=df-01a%401).
  Choisissez le raisonnement avec des preuves en texte libre ou structurées.
  Question, faits et sources restent dans la même fiche. Les étapes donnent accès
  aux passages cités et au jugement documentaire. Les détails techniques indiquent
  la version et le code expérimental. Le compte doit être habilité.
- **Contribuer**. Depuis une fiche, donnez un avis ou signalez un point sur sa
  version exacte. **Revenir à la fiche** annule le brouillon et reprend la lecture
  au même endroit. Depuis l’onglet, proposez une source (PDF ou URL), une famille,
  un sujet ou une autre typologie. **Sujet** correspond au champ technique `topic`.
- **Suivre les demandes** montre le dernier état et la version visée.
  **Historique** montre chaque action datée, par exemple l’enregistrement puis
  le retrait du même dépôt. **FAQ** reprend ces parcours.

Autres points de départ dans la recherche : KYC `d-773ef9c92aad@1`,
BO `d-69cbf3c26a42@1` et KYC + BO `d-ca901c359947@1`.

La démo enregistre les dépôts sans modifier le catalogue ni déclencher de traitement,
d’export ou d’entraînement. Un jugement documentaire ne remplace pas un avis expert.
Les avis rattachés au catalogue publié DF restent des dépôts de démo sur le lot
et la version exacts. Le lot fiscal est réservé au lancement local.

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
