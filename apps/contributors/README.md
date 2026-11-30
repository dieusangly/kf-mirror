# Espace contributeurs

Pour ouvrir les **21 scénarios de Reasoning Foundry** avec votre compte personnel,
suivre le [guide de lancement local](#atelier-local-reasoning-foundry).

## Essai local

Depuis la racine du dépôt, dans l’environnement Python du projet, créer un
compte puis lancer l’application.

```sh
.venv/bin/python apps/contributors/app.py --create-user admin@example.org --name "Administration du corpus" --admin
.venv/bin/python apps/contributors/app.py
```

Pour la démo, la création demande un mot de passe d’au moins 8 caractères
sans l’afficher.
Ouvrir [l’espace contributeurs](http://127.0.0.1:8503) et choisir **Se connecter**.
Le serveur Python et le fichier SQLite sont alors sur le poste local.

## Distribution aux contributeurs

1. **Préparer un serveur unique** avec le dépôt, l’environnement Python, le
   registre des jeux de données et les artefacts acceptés. Copier les artefacts
   nécessaires avec le déploiement. Placer SQLite sur un disque persistant
   et sauvegardé. Réserver l’accès au fichier au compte de service.
2. **Publier une URL HTTPS privée** via un proxy inverse sur le même serveur.
   Le proxy termine TLS, conserve l’en-tête `Host` public et relaie vers
   `127.0.0.1:8503`. Configurer le proxy pour accepter les dépôts de 15 Mio
   transmis en base64. L’origine passée à l’application doit correspondre à
   l’URL distribuée.
3. **Créer un compte nominatif par contributeur** avec `--create-user` et
   `--name` depuis le compte de service, avec le même fichier SQLite. Réserver
   `--admin` aux personnes qui gèrent les contributions de l’ensemble du groupe.
   Communiquer l’URL HTTPS et les identifiants par un canal approprié. Les
   contributeurs accèdent à l’application dans leur navigateur.

```sh
.venv/bin/python apps/contributors/app.py --store /srv/corpus-lcb-ft/contributions.sqlite3 --create-user camille@example.org --name "Camille Durand"
.venv/bin/python apps/contributors/app.py --store /srv/corpus-lcb-ft/contributions.sqlite3 --public-origin https://corpus.example.org
```

Pour le pilote partagé, **le serveur Python et le fichier SQLite résident
sur le même serveur**. SQLite est un fichier utilisé par l’application. Il
contient les comptes, les dépôts, les avis et les propositions. En local,
l’application utilise par défaut
`artifacts/contributions/contributions.sqlite3`. L’option `--port` change le
port d’écoute.

Le serveur HTTP actuel convient aux essais et au pilote à accès restreint.
Pour une ouverture publique, prévoyez un serveur d’application de production.
[Documentation Python](https://docs.python.org/3.12/library/http.server.html)

L’onglet **Historique** affiche les contributions et leurs changements d’état
par date et par utilisateur. Les entrées antérieures aux comptes portent
la mention **Non renseigné**. Un contributeur peut retirer ou rétablir ses
propres contributions. Un administrateur peut aussi le faire pour les
contributions historiques et celles des autres comptes.

Le partage peut démarrer avec les dépôts au statut **Enregistré · traitement
non lancé**. L’ingestion des URL, la structuration, la génération et l’évaluation
restent gérées par le [pipeline existant](../../doc/aml-cft-pipeline.md).

## Atelier local Reasoning Foundry

### Configurer un compte personnel une seule fois

Depuis la racine du dépôt, remplacer l’adresse et le nom ci-dessous par les
vôtres. La commande `--create-user` demande de saisir et de confirmer le mot
de passe dans le terminal. Si le compte existe déjà dans cette base, passer
directement à la commande `--foundry-role` pour lui accorder l’accès interne.

```sh
RF_STORE=artifacts/contributions/foundry-demo.sqlite3
RF_EMAIL='camille@example.org'
.venv/bin/python apps/contributors/app.py --store "$RF_STORE" --create-user "$RF_EMAIL" --name "Camille Durand"
.venv/bin/python apps/contributors/app.py --store "$RF_STORE" --foundry-role "$RF_EMAIL" internal
```

### Lancer les 21 scénarios

À chaque lancement, utiliser la même base pour retrouver son compte et ses dépôts.
Depuis la racine du dépôt, exécuter cette commande puis laisser le terminal ouvert.

```sh
.venv/bin/python apps/contributors/app.py --store artifacts/contributions/foundry-demo.sqlite3 --foundry --port 8505
```

Ouvrir [Reasoning Foundry sur le port 8505](http://127.0.0.1:8505/?page=foundry)
et choisir **Se connecter**. Dans **Inventaire versionné**, choisir **Scénario**
sous **Type de fiche**. La liste **Fiche** contient les 21 scénarios. L’adresse
racine affichée par le serveur ouvre les 121 scénarios historiques. Depuis
cette page, l’onglet **Reasoning Foundry** mène au même inventaire.

### Atelier d’administration sur une copie temporaire

L’option `--foundry` ouvre le lot documentaire vérifié. Utiliser une copie SQLite
privée et conserver à côté du dépôt les manifestes, les éditions originales et
les reçus de calcul. Depuis la racine du dépôt, préparer une copie cohérente
avec l’API de sauvegarde de SQLite.

```sh
RF_WORK=$(mktemp -d)
export RF_WORK
.venv/bin/python - <<'PY'
from contextlib import closing
import os, sqlite3
from pathlib import Path
with closing(sqlite3.connect("file:artifacts/contributions/contributions.sqlite3?mode=ro", uri=True)) as source:
    with closing(sqlite3.connect(Path(os.environ["RF_WORK"]) / "atelier.sqlite")) as target:
        source.backup(target)
PY
.venv/bin/python apps/contributors/app.py --store "$RF_WORK/atelier.sqlite" --create-user responsable@example.invalid --name Responsable --admin
.venv/bin/python apps/contributors/app.py --store "$RF_WORK/atelier.sqlite" --foundry
```

Les administrateurs disposent de la consultation interne, de l’admission, de
l’autorisation, des opérations manuelles, de la revue propriétaire et de la
validation de versions internes. Pour un compte nominatif existant, accorder
`--foundry-role EMAIL internal` sur la copie et, selon le mandat, une habilitation
`expert` ou `independent_reviewer`. Les habilitations spécialisées sont
`admission`, `authorize`, `operator`, `owner` et `release`. Le serveur vérifie les
habilitations à chaque action. Les pièces jointes restent accessibles à leur
auteur et au responsable d’admission. Les sources URL attendent une capture
locale de la même édition et du même éditeur avant admission.

1. Ouvrir **Reasoning Foundry** en Démonstration. Filtrer les scénarios par
   typologie, ouvrir une trajectoire et suivre les passages, références,
   observations et jugements d’étape. Les 14 réservations, les limites du
   vérificateur et l’attente d’expertise restent visibles.
2. Ouvrir **Déposer une contribution**, viser la version exacte, préciser les
   droits et enregistrer. Dans **Historique**, filtrer sur Démonstration et
   ouvrir la ligne datée. Le fichier déposé est téléchargeable par les comptes
   habilités. Le catalogue historique reste accessible par ses onglets.
3. Pour exercer la Production, préparer le jeu fictif ci-dessous dans **une
   autre base SQLite**. Déposer le bulletin fictif, passer en Production,
   promouvoir le dépôt précis, puis l’admettre après examen du périmètre, de
   l’autorité, de la juridiction, de la confidentialité et des droits. Un dépôt
   direct en Production commence également par la qualification.
4. Sous **Autoriser une demande manuelle**, compléter les entrées, les sorties
   par identité et type, les opérations ordonnées, le motif, les exclusions,
   les limites et les revues attendues. Télécharger le paquet puis déclarer le
   lancement manuel. Après un aller-retour de mode, revérifier l’autorisation.
5. Importer le fichier JSON contenant `result` et `changes`. Ouvrir le résultat
   pour examiner les versions proposées et l’impact. Consigner les décisions
   par version. La validation interne requiert une habilitation distincte et
   crée une version immuable dans la copie. Le lien de base donne accès à
   l’inventaire antérieur. [Contrats et consigne opérateur](../../doc/reasoning-foundry.md#manual-contributors-operation)

```sh
.venv/bin/python examples/reasoning-foundry/replay.py "$RF_WORK/colis"
.venv/bin/python apps/contributors/app.py --store "$RF_WORK/colis.sqlite" --create-user colis@example.invalid --name "Responsable du test" --admin
.venv/bin/python apps/contributors/app.py --store "$RF_WORK/colis.sqlite" --foundry-fixture "$RF_WORK/colis"
```

**Reprise.** Arrêter le serveur local, sauvegarder SQLite via l’API ci-dessus,
puis rouvrir une copie avec le même catalogue et la même option de lancement.
Vérifier le mode, l’identifiant de base et le dernier événement de la demande.
La base contient les pièces déposées, les versions, les décisions, les droits
des comptes et la position courante. Les originaux documentaires épinglés
restent nécessaires. Un retour identique déjà reçu est signalé avant validation.
Un résultat divergent ou une base périmée demande une nouvelle qualification du
périmètre et une demande liée à la base courante. Pour un travail interrompu,
consigner `failed`, `blocked` ou `cancelled` via `execution` selon l’état de la
demande. Les versions et les erreurs de l’opérateur restent dans le dossier de
travail. Une demande exportée impose à l’opérateur de revérifier son mandat au
moment du lancement.
