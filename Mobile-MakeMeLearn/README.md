<div align="center">
<img width="1200" height="475" alt="GHBanner" src="https://ai.google.dev/static/site-assets/images/share-ais-513315318.png" />
</div>

# Run and deploy your AI Studio app

This contains everything you need to run your app locally.

View your app in AI Studio: https://ai.studio/apps/1b4aeba2-dd86-45e8-855e-f1dcfe03e929

## Run Locally

**Prerequisites:**  [Android Studio](https://developer.android.com/studio)


1. Open Android Studio
2. Select **Open** and choose the directory containing this project
3. Allow Android Studio to fix any incompatibilities as it imports the project.
4. Create a file named `.env` in the project directory and set `GEMINI_API_KEY` in that file to your Gemini API key (see `.env.example` for an example)
5. Remove this line from the app's `build.gradle.kts` file: `signingConfig = signingConfigs.getByName("debugConfig")`
6. Run the app on an emulator or physical device
7. If you have already published your app in AI Studio, please [request upload key reset](https://support.google.com/googleplay/android-developer/answer/9842756#zippy=%2Crequest-an-upload-key-reset) in Google Play Console.

## Conventions de representation mobile

L'API reste la source de verite : les valeurs ISO, identifiants et enums sont conserves dans les modeles et convertis au bord de l'interface, sans modifier les donnees envoyees au serveur.

- **Dates et horaires** : les dates sont presentees en francais, les horodatages sont convertis dans le fuseau de l'evenement ou de l'appareil, et les formulaires utilisent les selecteurs natifs Material 3. Aucun champ utilisateur ne demande de saisir une date ISO.
- **Etats et categories** : les enums backend sont associes a des libelles compréhensibles et a un ton visuel coherent. Les formulaires proposent des choix explicites plutot qu'un champ texte libre.
- **Planning** : sur telephone, l'agenda lisible est prioritaire; la grille horaire reste disponible comme vue complementaire. Une seance presente d'abord son titre, son jour, son horaire et ses ressources associees.
- **Ressources** : les images ont un apercu visuel; les autres fichiers affichent leur type, leur nom et leur taille. Les statuts d'analyse sont traduits et les erreurs restent visibles.
- **Contenu et etats** : le Markdown des reponses passe par un rendu commun. Les vues distinguent chargement, erreur, liste vide et contenu, avec une action explicite lorsque c'est possible.
- **Navigation** : les destinations partagent des cibles tactiles accessibles, des libelles persistants et une hierarchie visuelle qui ne masque pas le contenu.

Ces choix affinent l'identite editoriale existante (papier, typographie et accents) sans faire passer l'ornement avant la lisibilite.
