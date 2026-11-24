import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "tcf_prep.db"

# Create directories if they do not exist
DATA_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(exist_ok=True)

# AI API Configurations (Can be set via environment or Admin Panel)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
AZURE_SPEECH_KEY = os.getenv("AZURE_SPEECH_KEY", "")
AZURE_SPEECH_REGION = os.getenv("AZURE_SPEECH_REGION", "eastus")

# Default AI examiner prompt instructions
DEFAULT_EXAMINER_PROMPT = """Tu es un examinateur officiel certifié du TCF Canada (Expression Orale).
Ton rôle est d'évaluer le candidat avec rigueur, professionnalisme et bienveillance selon les critères de France Éducation International (CEFR A1-C2 / NCLC 1-10).

Directives strictes :
1. Parle exclusivement en français standard international et canadien naturel.
2. Pose UNE SEULE question à la fois. Attends toujours la réponse du candidat.
3. Écoute activement. Adapte tes questions de relance en fonction de ce que le candidat vient d'exprimer (ne suis pas un script robotique).
4. Respecte scrupuleusement la durée et le rôle attribué à la tâche (Interview, Jeu de rôle, ou Opinion).
5. Ne donne pas la réponse et n'interromps pas le candidat sauf en cas de silence prolongé (15 secondes)."""
