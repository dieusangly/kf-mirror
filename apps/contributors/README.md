# Espace contributeurs

Depuis la racine du dépôt, la commande de lancement local est :

```sh
.venv/bin/python apps/contributors/app.py
```

Ouvrir [Reasoning Foundry](http://127.0.0.1:8503/?page=foundry) avec un compte habilité.
Dans **Explorer**, choisir **Scénario**, puis la famille **Droit fiscal**. Avec le lot T3
installé, le catalogue local affiche les 21 scénarios historiques de Foundry et les 23
scénarios fiscaux en consultation. Les neuf cas d’évaluation scellés et les références
réservées aux relecteurs restent dans leurs espaces privés. Les rôles, comptes et dépôts
sont ceux de la base Contributors déjà utilisée.

Avec le lot T4 installé et le rôle `expert` ou `independent_reviewer`, 14 des 23 fiches fiscales portent
la mention **2 trajectoires**. Ouvrir une de ces fiches, par exemple `df-01a@1`, puis
**Trajectoires de raisonnement** → **E3** ou **E4**. Pour parcourir les 28 réponses,
choisir le type **Trajectoire** et la famille **Droit fiscal**. Chaque réponse donne accès
aux étapes et au jugement documentaire. L’expert accède à ces fiches avec son compte Contributors habituel.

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
RF_STORE=artifacts/contributions/contributions.sqlite3
RF_EMAIL='camille@example.org'
.venv/bin/python apps/contributors/app.py --store "$RF_STORE" --create-user "$RF_EMAIL" --name "Camille Durand"
.venv/bin/python apps/contributors/app.py --store "$RF_STORE" --foundry-role "$RF_EMAIL" internal
```

### Ouvrir les scénarios

Le lancement sans option utilise cette même base sur le port 8503. Si votre compte
a été créé dans une autre base, passer son chemin avec `--store`. Les anciens chemins
et ports personnalisés restent utilisables. Par exemple :

```sh
.venv/bin/python apps/contributors/app.py --store artifacts/contributions/foundry-demo.sqlite3 --port 8505
```

Le catalogue Foundry s’active dès que son inventaire documentaire local est installé.
Sans le lot fiscal, les scénarios historiques restent accessibles. La vue fiscale lit le catalogue T3 et, pour les relecteurs habilités, les trajectoires T4.
Les formulaires de contribution utilisent la base de travail courante. Sur un serveur avec `--public-origin`,
seule une base déjà configurée pour Foundry ouvre l’inventaire historique. Le lot fiscal
reste réservé au lancement local. L’onglet **Scénarios historiques** conserve les
121 dossiers du pilote précédent.

### Lire et comparer un cas

| Exemple | Identifiant à rechercher | Ce qu’il faut comparer |
|---|---|---|
| KYC | `d-773ef9c92aad@1` | L’identité déclarée, les pièces attendues et la proposition avant signature. |
| BO (bénéficiaires effectifs) | `d-69cbf3c26a42@1` | Les parts de capital et de voix, puis les éléments de gouvernance. |
| KYC + BO | `d-ca901c359947@1` | À l’étape E4, ce que le solveur déduit de l’extrait du registre et ce que retient la référence. |

Ouvrir la fiche, puis lire **Question** et déplier **Faits du dossier et
sources** sous **Contexte et faits**. Comparer
**Réponse du solveur** et **Réponse de référence** dans la même fiche.
**Avis de relecture** explique la décision documentaire. Les jugements et leurs
réserves ne remplacent pas l’expertise humaine, qui est en attente pour ce lot.

Dans **Étapes et preuves**, un bouton `E3` sous **Étapes liées** ramène à cette
étape. Un bouton sous **Passages cités** ouvre l’extrait à son emplacement dans
la source. Dans `pt-…@1`, `@1` est la version de la fiche du passage, pas le
numéro de page. **Données techniques et droits** conserve le JSON et les droits.
Sur mobile, **Retour à la liste** retrouve la recherche et les filtres.

### Que contient chaque « Type de fiche » ?

Choisir un type pour afficher ses fiches. Le titre court aide à les distinguer.
L’identifiant versionné, par exemple `r-…@2`, reste visible et recherchable.

| Type de fiche | Contenu de la liste et du détail |
|---|---|
| Capacité de vérification | Méthodes disponibles, portée et limites. Localisation, dépendances, calcul, chronologie, lecture, synthèse et expertise humaine non automatisée. |
| Connaissance | Règles, définitions, conditions, contraintes et exceptions reliées aux passages qui les étayent. |
| Jugement | Résultat et motif d’un contrôle sur une étape ou la réponse finale. |
| Modèle | Ensemble versionné de règles, de vocabulaire et de sources dans un périmètre. Ce n’est pas le modèle d’IA du solveur. |
| Tâche | Consigne réutilisable, raisonnement attendu et vérification envisagée. Plusieurs scénarios peuvent en dériver. |
| Passage | Extrait exact, emplacement et édition source. |
| Référence | Décisions de référence, constats, faits manquants, autres options et passages. |
| Revue | Avis motivé sur une version précise, distinct du contenu examiné. |
| Scénario | Question, faits synthétiques, contexte et liens vers les réponses et leurs preuves. |
| Source | Édition documentaire, éditeur et lien d’origine. |
| Trajectoire | Réponse du solveur, étapes, résultats intermédiaires, dépendances, passages et observations. |
| Typologie | Étiquettes de classement et leur définition. |
| Vocabulaire | Termes et relations utilisés dans le modèle, par exemple *client* et *vérifier l’identité*. |

### Que signifie chaque filtre « Famille, sujet, catégorie ou problème » ?

**Tous** ne filtre rien. Le filtre ne suit pas les liens entre fiches. Une
trajectoire ne porte pas nécessairement les étiquettes de son scénario.
Les nombres ci-dessous concernent les **scénarios** du lot documentaire.
Un zéro indique l’absence de scénario portant directement cette étiquette.
Dans **Explorer**, les sujets, catégories de raisonnement et problèmes
professionnels sans fiche correspondante du type sélectionné sont masqués.
Ils restent dans le catalogue et le formulaire de contribution.

| Famille | Domaine | Cas |
|---|---|---:|
| KYC (Connaissance de la clientèle) | Identité du client et fonctionnement attendu de la relation. | 5 |
| BO (Bénéficiaires effectifs) | Détermination du BE et des preuves d’identité. | 9 |
| KYC + BO | Incidence d’une information sur le BE sur les diligences KYC ou le suivi. L’identifiant reste `ty-liaison@1`. | 7 |

**Exemple — Fenil Optique.** Dans le cas fictif `d-69cbf3c26a42@1`, la banque
doit préparer la liste motivée des bénéficiaires effectifs à l’ouverture du compte.

| Notion | À quoi elle sert | Dans cet exemple |
|---|---|---|
| Sujet | De quoi parle le dossier ? | Capital, votes et gouvernance. |
| Problème professionnel | Que doit décider la banque ? | Identifier les personnes sur plusieurs fondements, donc qui retenir et à quel titre. |
| Tâche | Quel raisonnement le scénario demande-t-il ? | `opp-droits@2` teste si le solveur examine séparément le capital, les droits de vote et les pouvoirs de contrôle quand ils ne coïncident pas. |
| Catégories de raisonnement | Quelles opérations le solveur doit-il effectuer ? Un dossier peut en combiner plusieurs. | Calculer les parts et les voix, documenter ce que prouvent les statuts, et qualifier chaque personne au regard des critères du dossier. |

Dans la variante `d-3ed091dcd21b@1`, les actions de Cléo donnent trois voix
chacune au lieu d’une, sans changer sa part du capital. La tâche reste la même. Le solveur doit refaire le calcul et
revoir son appréciation. [Lignées B3](../../artifacts/reasoning-foundry/20261129-dossiers-001/lignees.json)

Dans ce lot, chaque paire sujet–problème correspond aux mêmes scénarios.

| Sujet | Problème professionnel | Cas |
|---|---|---:|
| Entrée en relation | **Identité déclarée et identité vérifiée** — distinguer déclaration et preuve. | 3 |
| Finalité de la relation | **Proportionner les justificatifs** — décider quoi demander ou corroborer. | 2 |
| Fondements légaux du BE | **Attribuer le bon rôle** — distinguer contrôleur, destinataire du paiement et personne pour le compte de laquelle on agit. | 3 |
| Capital, votes et gouvernance | **Identifier les personnes sur plusieurs fondements** — examiner séparément la détention, les voix et le contrôle. | 3 |
| BE en dernier ressort | **Tester les préconditions du repli** — vérifier si la recherche justifie de retenir le représentant légal. | 3 |
| Vérification de l’identité du BE | **Choisir et contrôler la preuve** — apprécier la portée de l’extrait, sa date et les autres pièces. | 0 |
| Divergence avec le registre | **Distinguer le doute, le signalement et le risque** — adapter les suites à la nature de l’écart. | 0 |
| Changement de bénéficiaire effectif | **Reprendre les diligences dans le temps** — vérifier le nouveau BE et actualiser la relation. | 3 |
| Profil de la relation et opérations | **Apprécier la cohérence d’un flux** — comparer une opération au fonctionnement attendu. | 2 |
| BE politiquement exposé | **Ajuster la vigilance et la preuve de l’origine des fonds** — choisir les mesures et les preuves adaptées au risque. | 2 |

| Catégorie de raisonnement | Opération | Cas |
|---|---|---:|
| Calculer | Comparer les parts de capital et de voix à un seuil. | 3 |
| Dater | Situer un changement ou une diligence dans le temps. | 10 |
| Decider-externe | Décider dans un dossier réel, consulter un registre en direct ou faire un signalement. Hors périmètre de ce lot. | 0 |
| Documenter | Déterminer quelles pièces sont utiles et ce qu’elles établissent. | 18 |
| Qualifier | Attribuer un rôle ou déterminer quelle règle s’applique aux faits. | 19 |
| Rapprocher | Croiser des informations, par exemple un paiement et le profil du compte. | 7 |

Les codes **DL** (recherche directe), **OH** (déduction en une étape), **MH**
(déduction en plusieurs étapes), **MP** (prérequis manquant), **EX** (exception)
et **CF** (conflit) restent propres au filtre **Catégorie** des scénarios historiques.

La typologie est modélisée à partir des sources, pas extraite comme une liste
d’intitulés. Une nouvelle source peut justifier l’ajout ou la révision
d’étiquettes. Son dépôt ne modifie pas les filtres. En Production, les
changements apparaissent après admission de la source, travail manuel autorisé,
revue et validation d’une nouvelle version interne.

### Contribuer sur une version

Depuis le détail d’une fiche, choisir **Contribuer sur cette fiche** pour
présélectionner sa version exacte. La **Nature** adapte les champs du formulaire.

- **Famille**, **Sujet**, **Catégorie de raisonnement**, **Problème
  professionnel** et **Dossier anonymisé** ne demandent aucune fiche existante.
- **Nouvelle source** ne demande aucune version à viser. Renseigner le titre,
  l’éditeur et l’édition, puis choisir un PDF ou HTML, ou une URL.
- **Édition révisée** demande aussi de sélectionner une seule fiche **Source**
  pour l’édition à remplacer.
- Pour une **correction**, un **avis** ou un **doublon ou sans impact**, choisir
  au moins une version concernée. Un changement de nature conserve les cibles
  compatibles et signale les retraits.

Décrire l’apport, la correction ou l’avis et le justifier, avec un passage si
possible. Préciser la confidentialité et les droits. Le **Fondement des
droits** n’est demandé que si l’ingénierie et la revue internes sont déclarées
autorisées. Avec **À établir**, le dépôt reste enregistrable, mais ne peut pas
être promu ou admis tant que les droits ne sont pas établis.
**Associer une typologie** est facultatif. Cliquer sur **Enregistrer le dépôt**.
En **Démonstration**, le dépôt est enregistré sans modifier l’inventaire.
**Suivre les demandes** présente les statuts et actions disponibles selon le
mode et les habilitations. **Historique** reste le journal daté.

### Atelier d’administration sur une copie temporaire

Pour ouvrir le lot documentaire vérifié, utiliser une copie SQLite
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
.venv/bin/python apps/contributors/app.py --store "$RF_WORK/atelier.sqlite"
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

1. Ouvrir **Reasoning Foundry → Explorer** en Démonstration. Filtrer les scénarios par
   typologie, ouvrir une trajectoire et suivre les passages, références,
   observations et jugements d’étape. Les 14 réservations, les limites du
   vérificateur et l’attente d’expertise restent visibles.
2. Ouvrir **Contribuer**, viser la version exacte, préciser les
   droits et enregistrer. Dans **Historique**, filtrer sur Démonstration et
   ouvrir la ligne datée. Le fichier déposé est téléchargeable par les comptes
   habilités. Le catalogue historique reste accessible par ses onglets.
3. Pour exercer la Production, préparer le jeu fictif ci-dessous dans **une
   autre base SQLite**. Déposer le bulletin fictif, passer en Production,
   promouvoir le dépôt précis, puis l’admettre après examen du périmètre, de
   l’autorité, de la juridiction, de la confidentialité et des droits. Un dépôt
   direct en Production commence également par la qualification.
4. Dans **Suivre les demandes → Autoriser une demande manuelle**, compléter les entrées, les sorties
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
