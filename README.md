# RUNA H3 Studio V1

Branche `studio-v1` issue de `dasiwa-v1` au commit fe62893957da354ee0271cf81fcdf46abe50004b.
ComfyUI 0.46.0, CUDA 13.2, cache classique par défaut. Les six workflows précédents restent inchangés.

## RunPod

Après réussite de la construction Studio, dupliquer le template DaSiWa sous le nom **RUNA H3 Studio V1**. Choisir `ghcr.io/mikado364578/runa-h3-runpod:cuda132-studio-v1`. Garder la commande de démarrage vide, les accès au registre, les mots de passe et les ports existants (HTTP 8188, 8080, 8888 et TCP 22). Prévoir 200 Go ou plus selon les LoRA et les sorties. Ne pas interrompre un Pod de travail.

- Conserver COMFYUI_PASSWORD et FILEBROWSER_PASSWORD via les secrets RunPod, et les réglages Jupyter existants.
- RUNA_MODEL_PROFILE par défaut = dasiwa. Onze fichiers dont les neuf précédents, avec les deux Singularity V3, Qwen3VL 32B INT8, les VAE vidéo et audio, Turbo 8 étapes, TAEH3, le modèle latent 3D et RealESRGAN x2plus. Les autres profils restent disponibles. Le profil none désactive tous les téléchargements automatiques. Respecter les conditions et restrictions d’accès des modèles.
- CIVITAI_API_KEY doit utiliser le secret RunPod existant. Ne pas écrire de clé dans le dépôt. Civicomfy peut privilégier un compte déjà configuré.
- CIVITAI_LORA_IDS accepte une liste facultative d’identifiants de **versions** séparés par des virgules. Laisser vide pour ignorer cette étape. Seuls les poids LoRA compatibles Safetensors avec SHA256 sont acceptés. En cas de conflit, un préfixe numérique protège le fichier existant. Un échec est signalé dans le journal sans bloquer le démarrage. Sélectionner les LoRA téléchargés dans le graphe pour les activer.

## Upscale vidéo SeedVR2

Le profil par défaut dasiwa et le profil all téléchargent aussi le DiT 7B FP16 et le VAE FP16 de numz dans ComfyUI/models/SEEDVR2 (environ 17 Go supplémentaires, vérification SHA256). RUNA_MODEL_PROFILE=seedvr2 charge uniquement ces deux poids. Le profil none reste sans téléchargement au démarrage.

Sur un nouveau Pod Studio, ouvrir RUNA_SeedVR2_7B_FP16_Test, choisir une vidéo puis lancer Run. Le test traite les 49 premières images, petit côté 1080 px, avec sortie MP4 dans output/RUNA. Passer frame_load_cap à 0 pour un clip entier si la mémoire le permet. L’upscale H3 existant reste indépendant.

Le pack numz 2.5.24 et VideoHelperSuite sont inclus dans l’image. Une installation SeedVR2 déjà présente sur le volume est conservée. Si les trois nœuds restent rouges, vérifier la version existante et le journal d’import.

## Premier essai

Ouvrir RUNA_Dialogue_39_V2_32B dans le dossier des workflows. Choisir les trois images (visage, silhouette, tenue) et remplacer les répliques de démonstration. Démarrer avec un clip, Montage, sans correction ni upscale. Les LoRA restent communs à tous les clips. Passer de 2 à 3 clips pour contrôler AutoBypass. Les câbles restent visibles. Pour comparer les raccords, utiliser Aperçus + montage puis tester la correction à 0,55 sur 16 images. À 24 i/s et 15 s par clip, 3 clips donnent 42 s avec 39 images communes. Upscale facultatif ×1,3 avec verrouillage audio en seconde passe.

RUNA_H3_DaSiWa_02_Color conserve Director en REF2VA. La correction RVB expérimentale est désactivée. Ne l’activer que si les indices de raccord correspondent au journal (362 puis +357 par défaut). Certaines options avancées du graphe demandent des poids supplémentaires hors profil.

Au démarrage, les fichiers de Studio sont ajoutés sans écraser les fichiers existants. Sur un volume déjà utilisé, surveiller les messages « Existing file preserved ». Un volume vierge est recommandé pour valider l’image. Pour revenir en arrière, redéployer le template DaSiWa original avec son ancien espace de travail. Les sorties sur disque éphémère doivent être sauvegardées avant suppression du Pod.
