# YouTube-to-Notes · Pipeline Hybride n8n

Le formulaire n8n prend une URL YouTube, affiche la fiche pour relecture et permet de télécharger un fichier `study_notes.md` à relire. L'utilisateur vérifie les termes, chiffres et formules à partir de la vidéo, puis archive ou écarte la fiche.

## Interface interactive

L’application affiche la vidéo et les notes côte à côte. Elle permet de passer de l’aperçu au Markdown, de copier le texte et de télécharger `study_notes.md`.

1. Lance n8n et le service de sous-titres avec `start.ps1`.
2. Dans n8n, importe `youtube_n8n_web_workflow.json` et sélectionne ton identifiant Gemini dans **Google Gemini Chat Model**. Publie **YouTube-to-Notes · Application web**.
3. Depuis le dossier du projet, lance `\.runtime\venv\Scripts\python.exe web/server.py` dans un autre terminal. Ouvre [l’interface locale](http://localhost:8766/).

Si n8n utilise un autre port, ajoute `--n8n-port 5679` à la commande Python, en adaptant le numéro. Pour régénérer l’export web après une évolution du workflow principal, exécute `python web/build_workflow.py`.

## Installation sur D:

Prévois Python 3.12 sur Windows x64. Depuis PowerShell, dans `D:\Automatisation` :

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\install.ps1
powershell.exe -ExecutionPolicy Bypass -File .\start.ps1
```

L'installation utilise n8n 2.10.4. Les paquets npm, le venv Python, les caches et les données n8n (dont SQLite et les identifiants locaux chiffrés par n8n) résident dans `.runtime`. Le script installe Node.js 22.16.0 en version portable sur D: et réutilise Python déjà présent. Le script lance le service Python sur `127.0.0.1:8765` et n8n sur `http://localhost:5678`. Laisse le terminal ouvert durant l'utilisation. Ctrl+C arrête la session.

Pour lancer n8n avec la commande équivalente via npx, démarre le service Python dans un premier terminal avec `.\.runtime\venv\Scripts\python.exe fetch_transcript.py --serve`. Dans un deuxième terminal, configure D: avant le lancement :

```powershell
$env:TEMP = "$PWD\.runtime\tmp"
$env:TMP = $env:TEMP
$env:Path = "$PWD\.runtime\node-v22.16.0-win-x64;$env:Path"
$env:npm_config_cache = "$PWD\.runtime\npm-cache"
$env:N8N_USER_FOLDER = "$PWD\.runtime"
$env:N8N_LISTEN_ADDRESS = '127.0.0.1'
$env:N8N_HOST = 'localhost'
npx.cmd --prefix "$PWD\.runtime" --no-install n8n
```

## Importation et clé API

1. Ouvre `http://localhost:5678` et crée ton compte propriétaire local si n8n le demande.
2. Ouvre **YouTube-to-Notes : Pipeline Hybride n8n** dans la liste des workflows. Si tu prépares une nouvelle instance, crée un workflow et utilise **⋯ → Import from File** avec `youtube_n8n_workflow.json`, puis enregistre.
3. Dans **Google Gemini Chat Model**, sélectionne ton identifiant **Google Gemini (PaLM) API** ou crée-le avec ta clé. Le workflow préconfigure `gemini-3.1-flash-lite` avec une température de 0,2, comme dans l’instance utilisée pour le test du formulaire. [Google AI Studio](https://aistudio.google.com/apikey) · [Gemini 3.1 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite).
4. Lance le workflow en mode test et ouvre l'URL de test affichée dans le nœud du formulaire. Soumets une vidéo avec des sous-titres, par exemple `https://www.youtube.com/watch?v=aircAruvnKk`.
5. Relis la synthèse sur la page **Aperçu de la fiche**. Clique sur **Télécharger study_notes.md** pour enregistrer le fichier. Tu peux ensuite le corriger dans VS Code avant de l’archiver. Pour un usage régulier, publie le workflow dans n8n et utilise son URL de production.

Groq est facultatif. Pour le sélectionner, remplace le sous-nœud Gemini par **Groq Chat Model** sur l'entrée **Model** de **Basic LLM Chain**. Crée un identifiant **Groq API** avec la clé de la [console Groq](https://console.groq.com/keys). Règle la température à 0,2. Le modèle `llama-3.3-70b-versatile` du guide reste réservé aux comptes Enterprise éligibles. Pour les offres Free et Developer, sélectionne `openai/gpt-oss-120b`, le modèle de remplacement indiqué par le fournisseur. [Calendrier de retrait des modèles Groq](https://console.groq.com/docs/deprecations).

## Fonctionnement et tests

```mermaid
flowchart TD
    A["Formulaire YouTube"] --> B["Validation de l’URL et extraction de l’ID"]
    B -->|URL valide| C["Récupération des sous-titres via Python"]
    B -->|URL invalide| E["Stop and Error"]
    C --> D{"Transcription de plus de 50 caractères"}
    D -->|Oui| F["Basic LLM Chain avec Gemini"]
    D -->|Non| E
    F --> G["Vérification de la réponse Markdown"]
    G --> H["Aperçu et relecture dans le navigateur"]
    H --> I["Téléchargement de study_notes.md"]
```

Le nœud **Code** valide l'URL et extrait son ID via des expressions régulières. Le nœud **HTTP Request** appelle le service Python local, qui récupère les sous-titres avec `youtube-transcript-api`. L'appel HTTP est effectué par le nœud dédié dans n8n. La piste française ou anglaise est privilégiée, puis une piste disponible est utilisée en repli. Un IF arrête les URL invalides. Un second IF exige plus de 50 caractères de transcription avant d'appeler Gemini. Après la synthèse, le workflow contrôle la réponse et les titres des sections avant de convertir le texte en fichier UTF-8. La page suivante affiche le Markdown dans le navigateur. Le bouton de téléchargement ouvre la dernière page, qui remet le fichier.

```powershell
.\.runtime\venv\Scripts\python.exe -m pytest -q
.\.runtime\venv\Scripts\python.exe fetch_transcript.py "https://youtu.be/aircAruvnKk"
Invoke-RestMethod http://127.0.0.1:8765/health
```

Pour le TP, mesure séparément le temps entre l'envoi du formulaire et le téléchargement, puis le temps de relecture. Vérifie une URL valide avec sous-titres, une URL invalide et une vidéo sans piste. Dans les deux derniers cas, le workflow doit passer par **Stop and Error** avant toute requête Gemini.

## Dépannage

| Symptôme | Vérification |
| --- | --- |
| URL invalide | Colle une URL YouTube complète (watch, shorts, embed, live ou youtu.be). |
| Sous-titres introuvables ou inaccessibles | Vérifie la piste CC dans YouTube. Les vidéos privées, les restrictions régionales et les blocages de YouTube peuvent empêcher la récupération. |
| Service Python inaccessible | Vérifie `/health` et `.runtime/transcript-error.log`. Le port 8765 doit être libre au lancement. |
| Port n8n occupé | Lance `powershell.exe -ExecutionPolicy Bypass -File .\start.ps1 -Port 5679` et ouvre `http://localhost:5679`. |
| 503 « Database is not ready! » | Au démarrage, attends que `http://localhost:5678/healthz/readiness` renvoie `{"status":"ok"}`, puis actualise l’éditeur. Le script de lancement laisse 30 secondes aux vérifications périodiques de SQLite. |
| 401/403 Gemini ou Groq | Vérifie l'identifiant sélectionné, la clé et son accès au modèle. |
| 429 ou contexte trop long | Vérifie le quota du fournisseur, puis réessaie ou teste une vidéo plus courte. |
| Le téléchargement échoue | Consulte le résultat du nœud **Validate Markdown** pendant un test manuel. Le workflow interrompt la conversion si le modèle signale une transcription insuffisante ou omet des sections. |
| Enregistrement sur C: | Déplace le dossier de téléchargement du navigateur vers D: ou active la sélection de l'emplacement pour chaque téléchargement. |

Le scénario de transfert du guide consiste à garder l'entrée YouTube et la récupération de sous-titres, puis à conserver les timestamps et à adapter le prompt et la sortie pour générer des chapitres et des textes promotionnels.
