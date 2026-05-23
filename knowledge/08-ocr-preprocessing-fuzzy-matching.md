# Décision Architecturale : Pre-Processing et Fuzzy Matching (OCR)

## 1. Contexte : OCR et Écriture Manuscrite
La lecture d'ordonnances (spécialement celles manuscrites par des médecins) est l'un des plus grands défis de l'analyse documentaire. L'approche classique (Tesseract) présente d'énormes difficultés face à la cursivité. L'approche multimodale (Ollama / LLaVA) est excellente car elle utilise un contexte visuel et sémantique plus large, mais elle n'est pas à l'abri d'hallucinations ou de fautes de frappes (ex: "Am0xiciline").

Suite à l'analyse de modèles développés par la communauté (ex: Kaggle), nous avons décidé d'emprunter des techniques hybrides pour consolider nos deux moteurs.

## 2. Décisions Techniques

### 2.1. Nettoyage d'image avec OpenCV (Fallback Uniquement)
Nous avons implémenté un traitement avec OpenCV dans le module `image_preprocessing.py`.
- **Techniques :** Conversion niveaux de gris, Filtre Bilatéral (bruit) et Seuillage Adaptatif (Binarisation texte noir / fond blanc).
- **Cible :** `TesseractAnalyzer`.
- **Pourquoi pas Ollama ?** Les modèles de vision multimodaux sont entraînés sur des images naturelles en couleur. Binariser agressivement une image détruit des nuances que le LLM utilise pour deviner le contexte. OpenCV reste l'apanage des moteurs traditionnels stricts comme Tesseract.

### 2.2. Garde-fou avec RapidFuzz (Ollama + Tesseract)
Nous avons implémenté la librairie C++ ultra-rapide `rapidfuzz` dans le module `text_correction.py`.
- **Technique :** Nous utilisons un vocabulaire médical mocké (`MEDICATIONS_VOCAB`) contenant les médicaments courants. Si l'IA trouve "Paracntamo1", la distance de Levenshtein (token_set_ratio) identifiera que la correspondance est à 85% "Paracetamol". Si le score dépasse 70, le nom de la molécule est écrasé et normalisé.
- **Cible :** `OllamaAnalyzer` (sur le JSON de sortie) et `TesseractAnalyzer` (sur le texte brut extrait).

## 3. Conséquences et Évolutions Futures
- **Fiabilité accrue** : L'IA ne peut plus injecter de fausses molécules sur la blockchain si elles sont censées faire partie d'une base connue (pour peu qu'on rende le score plus restrictif).
- **Prochaine étape** : Il faudra remplacer la liste "en dur" `MEDICATIONS_VOCAB` par un appel asynchrone (ou une base Redis locale) connectée à la vraie base de données publique des médicaments.
