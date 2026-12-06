# Diagrammes

Les diagrammes affichés dans le README racine sont des sources **Excalidraw** avec un rendu **SVG**.

| Diagramme | Source éditable | Rendu |
|---|---|---|
| Architecture | [`architecture.excalidraw`](architecture.excalidraw) | [`architecture.svg`](architecture.svg) |
| Cycle d'un run | [`run-lifecycle.excalidraw`](run-lifecycle.excalidraw) | [`run-lifecycle.svg`](run-lifecycle.svg) |
| Planification | [`scheduling.excalidraw`](scheduling.excalidraw) | [`scheduling.svg`](scheduling.svg) |

## Convention

- Le fichier `.excalidraw` est la **source** : ouvrez-le sur [excalidraw.com](https://excalidraw.com) (Fichier → Ouvrir) ou dans l'extension Excalidraw de VS Code.
- Le fichier `.svg` est le **rendu** affiché par GitHub. Après une modification dans Excalidraw : *Export image → SVG*, puis remplacez le fichier.
- Pour repartir de zéro, `build_diagrams.py` régénère les deux versions à partir d'une description en Python :

```powershell
python docs/diagrams/build_diagrams.py
```

Le SVG généré par le script est volontairement propre et lisible ; Excalidraw applique son style « main levée » quand vous éditez la source.
