# Décision Architecturale : Gestion de l'Écriture Manuscrite avec EasyOCR

## 1. Constat : L'échec des approches classiques et LLM sur la cursivité
Dans les précédentes itérations, l'analyse des ordonnances manuscrites (spécifiquement les médicaments écrits en police cursive bleue comme "Ibuprofen") a mis en évidence deux défaillances critiques :

1. **Tesseract OCR (Approche Classique) :** Malgré l'utilisation du paramètre `PSM 3` (Page Segmentation Mode automatique) et l'ajout de la langue anglaise, Tesseract est resté fondamentalement incapable de déchiffrer l'écriture manuscrite. Il s'agit d'un moteur historique pensé pour les caractères d'imprimerie.
2. **LLaVA / Moondream (Vision LLMs) :** Lorsqu'ils sont exécutés sur CPU, ces modèles multimodaux de plusieurs gigaoctets (7B pour LLaVA) sont extrêmement lents (plus de 120 secondes par requête). Cette lenteur déclenchait un `TimeoutError` au niveau de l'API et de RabbitMQ, bloquant indéfiniment l'interface utilisateur. De plus, les petits modèles (ex: 3B) souffraient d'hallucinations récurrentes.

## 2. Décision Technique : Intégration d'EasyOCR
Plutôt que d'intégrer des modèles GGUF lourds (comme `trocr-large`) via Ollama, nous avons pivoté vers **EasyOCR**.

- **Réseau de neurones spécialisé :** EasyOCR utilise le Deep Learning (CRAFT pour la détection de texte, et CRNN/ResNet pour la reconnaissance) spécifiquement entraîné pour le texte manuscrit et les environnements visuels complexes (textes *in the wild*).
- **Légèreté et Rapidité :** Les modèles téléchargés pèsent moins de 100 Mo et s'exécutent en 1 à 3 secondes sur CPU, évitant ainsi tout problème de Timeout.
- **Smart Routing :** Le `SmartRouterAnalyzer` a été reconfiguré pour utiliser `EasyOCRAnalyzer` en tant que moteur principal, conservant l'IA Générative (Ollama) uniquement comme fallback profond.

## 3. Défi DevOps : Droits d'Accès Docker
L'intégration d'EasyOCR a soulevé un défi de sécurité système au sein du conteneur Docker.
Lors de son premier lancement, EasyOCR télécharge automatiquement ses poids d'apprentissage. Par défaut, il tente de les stocker dans le dossier utilisateur courant (`~/.EasyOCR`). 
Cependant, notre `ai-ocr-service` s'exécute avec l'utilisateur système `medchain`, qui ne possède pas de répertoire personnel (dossier `/nonexistent`). Cela déclenchait une erreur bloquante `PermissionError: [Errno 13]`.

**Solution :**
Nous avons forcé explicitement les variables d'environnement lors de l'instanciation de l'objet `easyocr.Reader` :
- `model_storage_directory='/app/.EasyOCR'`
- `user_network_directory='/app/.EasyOCR/user_network'`
Le dossier de travail `/app` étant la propriété de l'utilisateur `medchain` (via `RUN chown`), l'initialisation a pu se terminer avec succès.

## 4. Synergie avec RapidFuzz
La détection manuscrite reste probabiliste. Si EasyOCR extrait "Ibuprofen" (orthographe anglaise), notre algorithme `RapidFuzz` (via `extract_medications_from_text`) analyse cette chaîne avec `fuzz.partial_ratio`. 
Grâce à notre tolérance configurée à `70%`, la chaîne "Ibuprofen" est dynamiquement normalisée avec la molécule officielle "Ibuprofene", garantissant l'intégrité de la transaction blockchain.
