# Bonjour avec Gagan — Plateforme IA de Préparation au TCF Canada 🍁

Plateforme web d'entraînement officielle et interactive pour l'**Expression Orale** et l'**Expression Écrite** du **TCF Canada** (Objectif NCLC 7+ pour l'Immigration / Entrée Express Canada).

---

## 🌟 Fonctionnalités Clés

### 1. Expression Orale (Interactive AI Examiner)
* **Tâche 1 (Entretien Dirigé - 2 min)** : L'examinateur IA pose des questions issues directement de la banque du professeur (42 questions actives préchargées : Identité, Travail, Français, Famille, Loisirs, Projets).
* **Tâche 2 (Jeu de Rôle - 2 min prép + 3m30)** : Scénario interactif où le candidat pose des questions spontanées et l'examinateur IA répond fidèlement dans son rôle sans accaparer la parole.
* **Tâche 3 (Expression d'Opinion - 4m30)** : Débat argumenté avec l'examinateur IA.
* **Détection Automatique de Silence (25 secondes)** : Si l'étudiant reste silencieux 25 secondes, l'IA intervient pour le relancer avec bienveillance.
* **Visualiseur Audio & Waveform en Temps Réel** : Visualisation continue du micro du candidat.
* **Évaluation Phonétique & NCLC** : Score sur 20, niveau CEFR (A1-C2), NCLC (1-10), repérage des erreurs et version améliorée.

### 2. Expression Écrite
* **Tâche 1 (Message/Courriel : 60–120 mots)**
* **Tâche 2 (Récit d'Expérience : 120–150 mots)**
* **Tâche 3 (Comparaison & Prise de Position : 120–180 mots avec Document A & B)**
* **Compteur de mots dynamique** avec indicateur de respect des bornes officielles.
* **Sauvegarde automatique** du texte en cours de rédaction.
* **Barre d'insertion rapide des caractères accentués français** (`é, è, ê, à, â, ç, î, ô, ù, œ, « »`).

### 3. Espace Enseignant / Admin CMS (Pour Professeur Gagandeep Kaur)
* **Changement de Sujet Hebdomadaire en 1 Clic** : Créez, activez/désactivez ou supprimez des sujets semaine par semaine sans toucher au code.
* **Gestionnaire de Banque de Questions** : Ajoutez des questions une par une ou collez des listes entières par lot.
* **Personnalisation du Prompt de l'IA & Clé OpenAI** : Modifiez le comportement et la sévérité de l'examinateur directement depuis l'interface.
* **Révision Manuelle des Notes & Feedback Privé** : Réécoutez les enregistrements des étudiants et envoyez un feedback privé visible uniquement par l'étudiant concerné.

### 4. Tableau de Bord Candidat
* Graphique d'évolution des scores et niveaux NCLC dans le temps (Chart.js).
* Radar des compétences (Prononciation, Grammaire, Vocabulaire, Aisance, Cohérence).
* Historique des sessions et réécoute des fichiers audio.
* Bibliothèque des fautes récurrentes à corriger.

---

## 🚀 Démarrage Rapide

### 1. Lancement en Local :
```bash
python run.py
```
Ouvrez ensuite votre navigateur sur : **`http://localhost:8000`**

### Pages & Accès :
* **Connexion / Inscription :** `http://localhost:8000/login`
* **Accueil / Sélection des Modes :** `http://localhost:8000/`
* **Salle d'Épreuve Orale (Micro en direct) :** `http://localhost:8000/speaking`
* **Salle d'Épreuve Écrite (Compteur de mots) :** `http://localhost:8000/writing`
* **Tableau de Bord Candidat :** `http://localhost:8000/dashboard`
* **Espace Enseignant (CMS Hebdomadaire) :** `http://localhost:8000/admin` (Identifiant : `admin` ou `gagan@bonjouravecgagan.com` — mot de passe initial modifiable dans *Instructions de l'IA / Paramètres*)
* **Health Check (Render) :** `/health`

---

## 🌐 Déploiement en Ligne (Pour Mettre le Site Live)

### Option 1 : Déploiement sur Render.com
1. Poussez vos commits sur GitHub (`main`).
2. Sur [Render.com](https://render.com), créez un **Web Service** lié au dépôt :
   * **Runtime :** Python
   * **Build Command :** `pip install -r requirements.txt`
   * **Start Command :** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   * **Health Check Path :** `/health`
3. Ajoutez vos variables d'environnement si vous utilisez une clé OpenAI payante (`OPENAI_API_KEY`) ou configurez-la dans l'Espace Professeur.
