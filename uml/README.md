# Diagrammes OrgMe (v4 unifié)

Les diagrammes v1/v2/v3 ont été supprimés après unification. La source canonique est [`docs/architecture/orgme-v4-fdd.md`](../docs/architecture/orgme-v4-fdd.md). Les 17 vues PlantUML sont dans `uml/unified/`, les rendus SVG+PNG dans `uml/render/unified/`.

## Index des 17 vues

| Vue | Source | Rendu SVG |
|---|---|---|
| Cas d'utilisation — cœur | `unified/UseCases-v4-coeur.wsd` | `render/unified/UseCases-v4-coeur.svg` |
| Cas d'utilisation — accès | `unified/UseCases-v4-acces.wsd` | `render/unified/UseCases-v4-acces.svg` |
| Cas d'utilisation — apprentissage | `unified/UseCases-v4-apprentissage.wsd` | `render/unified/UseCases-v4-apprentissage.svg` |
| Cas d'utilisation — intelligence | `unified/UseCases-v4-intelligence.wsd` | `render/unified/UseCases-v4-intelligence.svg` |
| Cas d'utilisation — social | `unified/UseCases-v4-social.wsd` | `render/unified/UseCases-v4-social.svg` |
| Classes — parcours | `unified/Classes-v4-parcours.wsd` | `render/unified/Classes-v4-parcours.svg` |
| Classes — ressources | `unified/Classes-v4-ressources.wsd` | `render/unified/Classes-v4-ressources.svg` |
| Classes — maîtrise | `unified/Classes-v4-maitrise.wsd` | `render/unified/Classes-v4-maitrise.svg` |
| Classes — agents | `unified/Classes-v4-agents.wsd` | `render/unified/Classes-v4-agents.svg` |
| Classes — continuité | `unified/Classes-v4-continuite.wsd` | `render/unified/Classes-v4-continuite.svg` |
| Classes — social | `unified/Classes-v4-social.wsd` | `render/unified/Classes-v4-social.svg` |
| Composants | `unified/Components-v4.wsd` | `render/unified/Components-v4.svg` |
| Séquence — créer parcours | `unified/Sequence-v4-creer-parcours.wsd` | `render/unified/Sequence-v4-creer-parcours.svg` |
| Séquence — replanifier | `unified/Sequence-v4-replanifier.wsd` | `render/unified/Sequence-v4-replanifier.svg` |
| Séquence — sync hors-ligne | `unified/Sequence-v4-sync-hors-ligne.wsd` | `render/unified/Sequence-v4-sync-hors-ligne.svg` |
| Séquence — recherche profonde | `unified/Sequence-v4-recherche-profonde.wsd` | `render/unified/Sequence-v4-recherche-profonde.svg` |
| État — parcours | `unified/Etat-v4-parcours.wsd` | `render/unified/Etat-v4-parcours.svg` |

## Règles de modélisation

- Libellés français, une idée par vue, relations étiquetées par intention.
- Pas de rôle d'agent comme acteur externe, pas de « Planificateur de séances », pas de relation générique `uses`, pas de détail d'UI dans les classes de domaine.
- Les rendus sont générés ; ne pas les éditer à la main.

## Rendu

```powershell
$jar = "C:\Users\ROG ZEPHYRUS G14\AppData\Local\Temp\opencode\plantuml.jar"
java -jar $jar -tsvg -o "$PWD\uml\render\unified" (Get-ChildItem uml\unified -Filter *.wsd | ForEach-Object FullName)
java -jar $jar -tpng -o "$PWD\uml\render\unified" (Get-ChildItem uml\unified -Filter *.wsd | ForEach-Object FullName)
```