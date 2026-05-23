# Décision Architecturale : Claim Check Pattern (RabbitMQ)

## 1. Le Problème (Goulot d'étranglement)
Dans le flux initial, l'API Gateway recevait l'image/PDF de l'ordonnance, l'encodait en Base64 (augmentant sa taille de 30%), puis l'injectait directement dans le corps d'un message RabbitMQ envoyé au service `ai-ocr-service`.

RabbitMQ est conçu pour traiter des milliers de petits événements à la seconde (quelques Ko). L'injection de messages massifs (5 à 10 Mo) provoquait :
- Une saturation critique de la RAM du Message Broker.
- Un fort risque d'OOM (Out Of Memory) en cas de pics de trafic (Burst).

## 2. Décision Technique : Le "Claim Check Pattern"
Nous avons implémenté le pattern de type "Ticket de vestiaire" (Claim Check).
Au lieu d'envoyer la donnée brute dans le bus de message, on la dépose dans un stockage partagé et on n'envoie que sa référence spatiale.

**Mise en œuvre :**
1. L'API Gateway sauvegarde le fichier binaire brut avec un identifiant unique (UUID) dans le volume Docker partagé `/shared_payloads/`.
2. L'API Gateway publie sur RabbitMQ un événement hyper-léger contenant un "ticket" (`"file_path": "/shared_payloads/UUID.pdf"`).
3. Le service `ai-ocr-service` lit le message, utilise le ticket pour retrouver le fichier sur le disque partagé, et l'analyse.

## 3. Hygiène de la Donnée (Privacy by Design)
Pour respecter le principe architectural du "Zero Clear Data" (aucune donnée médicale n'est conservée en clair), le `ai-ocr-service` utilise un bloc `finally` de Python pour déclencher la suppression physique du fichier (`os.remove()`) dès que l'analyse OCR est terminée (qu'elle soit en succès ou en erreur).
Le volume partagé reste donc vide 99% du temps, agissant comme un tampon (Buffer) ultra-sécurisé.
