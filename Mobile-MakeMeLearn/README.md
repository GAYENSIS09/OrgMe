<div align="center">
  <img src="app/src/main/res/mipmap-xxxhdpi/ic_launcher_round.png" alt="Logo OrgMe" width="112" />
  <h1>OrgMe — application Android</h1>
  <p><strong>Le compagnon mobile qui transforme un objectif d'apprentissage en parcours planifié, suivi et adaptable.</strong></p>
</div>

> Ce module contient uniquement l'application Android. La vision produit, l'architecture complète et le démarrage du backend sont décrits dans le [README racine](../README.md).

---

## Rôle du module

L'application ne contient pas la logique agentique. Elle est le **plan client** :

- elle rend le parcours lisible (objectifs, modules, activités, ressources) ;
- elle affiche le planning et les révisions proposées ;
- elle permet de converser avec les agents et d'approuver les actions sensibles ;
- elle conserve la session et les préférences sur l'appareil ;
- elle reçoit les notifications et les rappels.

Le backend reste la source de vérité. Les dates, identifiants et énumérations sont échangés au format ISO ; l'interface les traduit au bord de l'écran, sans modifier les données envoyées au serveur.

---

## Architecture

```text
Compose UI
    ↓
MakeMeLearnViewModel  ── StateFlow / UiState
    ↓
Repository
    ├── Retrofit + Moshi + OkHttp  →  API OrgMe
    ├── DataStore Preferences      →  session, préférences, challenge OIDC
    └── Notifications Android      →  rappels et messages
```

| Dossier | Rôle |
|---|---|
| `data/network/` | Client HTTP, configuration du serveur, intercepteurs |
| `data/repository/` | Appels API et mapping des erreurs |
| `data/model/` | Modèles échangés avec le backend |
| `data/preferences/` | Session, token, préférences et challenge OIDC |
| `ui/screens/` | Accueil, Assistant, Planning, Apprentissage, Profil, Authentification |
| `ui/components/` | Composants éditoriaux, graphiques, agenda, Markdown |
| `ui/theme/` | Palette papier/terracotta, typographies, thème clair et sombre |
| `ui/viewmodel/` | État unique de l'écran et orchestration des appels |
| `notifications/` | Canal de notifications et affichage local |

---

## Écrans

| Écran | Contenu |
|---|---|
| **Accueil** | Élan de la semaine, objectifs actifs, prochaines séances, notifications |
| **Assistant** | Conversation avec les agents, streaming, approbations HITL |
| **Planning** | Agenda lisible, vue horaire complémentaire, révisions proposées |
| **Apprentissage** | Parcours, modules, ressources, progression et maîtrise |
| **Profil** | Compte, session, préférences, rappels et couleurs |
| **Authentification** | OIDC ou dev login, selon la configuration du backend |

---

## Connexion au backend

L'application utilise une seule constante pour l'adresse du serveur :

```kotlin
// data/network/DynamicServerClient.kt
const val DEFAULT_BASE_URL = "http://10.0.2.2:8000/"
```

| Contexte | Valeur |
|---|---|
| Émulateur Android | `http://10.0.2.2:8000/` |
| Téléphone sur le réseau local | `http://ADRESSE_IP_DE_LA_MACHINE:8000/` |
| Téléphone via tunnel | `https://votre-domaine.ngrok-free.dev/` |

L'adresse n'est pas exposée comme un champ utilisateur : c'est une décision de configuration. Pour changer d'environnement, modifiez la constante puis reconstruisez l'APK.

### Authentification

Deux parcours sont supportés :

1. **OIDC Authorization Code + PKCE** — recommandé. Le deep link de retour est `com.aistudio.makemelearn.xkrmqp:/oauth2redirect`.
2. **Dev login par e-mail** — uniquement si le backend est en `APP_ENV=development` et `OIDC_DEV_LOGIN=true`. Il crée ou retrouve un utilisateur sans mot de passe et ne doit jamais être activé en production.

Une URL publique de tunnel expose l'API à toute personne qui la connaît. Pour un usage réel, activez OIDC et désactivez le dev login.

---

## Construire l'application

**Prérequis :** Android Studio récent, JDK compatible, SDK Android 36.

```powershell
cd Mobile-MakeMeLearn
gradle :app:assembleDebug
```

Ou ouvrir le dossier dans Android Studio, puis **Run**.

L'APK de debug est généré ici :

```text
app/build/outputs/apk/debug/app-debug.apk
```

Le projet utilise Gradle 9.3.1, AGP 9.1.1, Kotlin 2.4.21, Jetpack Compose et Material 3. Le wrapper Gradle n'est pas versionné dans ce module : utilisez Gradle 9.3.1+ ou Android Studio.

---

## Identité visuelle

L'application reprend l'identité éditoriale d'OrgMe : papier chaud, encre espresso, terracotta pour l'action, sauge pour la progression, or pour l'attention.

| Rôle | Couleur |
|---|---|
| Fond papier | `#E5D9C7` |
| Carte vélin | `#EDE3D2` |
| Encre | `#191512` |
| Terracotta | `#B0491E` |
| Sauge | `#47634E` |
| Or | `#9E6418` |
| Espresso | `#120E0C` |

Les typographies embarquées sont `Fraunces` pour les titres, `Instrument Sans` pour le corps et `JetBrains Mono` pour les chiffres et le code.

**Règle.** Une couleur ne décore jamais un état qu'elle ne signifie pas. Le terracotta indique l'action ou l'identité ; la sauge indique la progression ; l'or indique l'attention.

---

## Conventions d'interface

- **Dates et horaires** : dates en français, horodatages convertis dans le fuseau de l'événement ou de l'appareil, sélecteurs natifs Material 3. Aucun champ utilisateur ne demande une date ISO.
- **États et catégories** : les enums backend sont associés à des libellés compréhensibles et à un ton visuel cohérent. Les formulaires proposent des choix explicites plutôt qu'un champ texte libre.
- **Planning** : sur téléphone, l'agenda lisible est prioritaire ; la grille horaire reste une vue complémentaire. Une séance présente d'abord son titre, son jour, son horaire et ses ressources.
- **Ressources** : les images ont un aperçu ; les autres fichiers affichent leur type, leur nom et leur taille. Les statuts d'analyse sont traduits et les erreurs restent visibles.
- **Contenu et états** : le Markdown des réponses passe par un rendu commun. Les vues distinguent chargement, erreur, liste vide et contenu, avec une action explicite lorsque c'est possible.
- **Navigation** : les destinations partagent des cibles tactiles accessibles, des libellés persistants et une hiérarchie qui ne masque pas le contenu.

---

## Tests et vérification

```powershell
cd Mobile-MakeMeLearn
gradle :app:testDebugUnitTest
gradle :app:assembleDebug
```

Vérifier ensuite que l'APK se lance sur un émulateur ou un appareil, que l'écran de connexion atteint bien le backend configuré, et que les cinq destinations se chargent sans erreur réseau.

---

## Documentation liée

| Document | Contenu |
|---|---|
| [README racine](../README.md) | Produit, architecture complète, backend, démarrage |
| [README backend](../Agentic-MakeMeLearn/README.md) | Agents, mémoire, sécurité, API |
| [Diagrammes](../uml/README.md) | Sources PlantUML et rendus SVG |
