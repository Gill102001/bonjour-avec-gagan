import os
import json
import random
import requests
from typing import Dict, Any, List
from app.config import DEFAULT_EXAMINER_PROMPT
from app.database import get_db

def get_examiner_settings() -> Dict[str, str]:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    rows = cursor.fetchall()
    conn.close()
    return {row["key"]: row["value"] for row in rows}

def generate_examiner_reply(
    topic_id: int,
    task_number: int,
    conversation_history: List[Dict[str, Any]],
    student_latest_text: str,
    is_silence_prompt: bool = False
) -> Dict[str, Any]:
    """Generates the next examiner question or role-play response."""
    settings = get_examiner_settings()
    openai_key = settings.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "")

    # Fetch Topic & Question details from DB
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (topic_id,))
    topic = cursor.fetchone()

    cursor.execute("SELECT * FROM questions WHERE topic_id = ? ORDER BY order_num ASC", (topic_id,))
    questions = cursor.fetchall()
    conn.close()

    if not topic:
        return {"reply": "Bonjour, pouvez-vous vous présenter en quelques phrases ?", "status": "active"}

    # If it's a silence prompt after 15 seconds:
    if is_silence_prompt:
        silence_responses = [
            "Prenez votre temps pour réfléchir. Souhaitez-vous que je répète la question ?",
            "Je vous écoute. N'hésitez pas à poursuivre votre idée ou à donner un exemple concret.",
            "Prenez une grande respiration. Que souhaitez-vous ajouter à ce propos ?",
            "Voulez-vous que nous abordions un autre aspect de cette question ?"
        ]
        return {"reply": random.choice(silence_responses), "status": "active", "is_relance": True}

    # If OpenAI API Key is configured and valid, call GPT-4o
    if openai_key and len(openai_key) > 20:
        try:
            return call_openai_examiner(openai_key, topic, questions, conversation_history, student_latest_text, settings)
        except Exception as e:
            print(f"OpenAI API call failed, falling back to local examiner engine: {e}")

    # Intelligent Local TCF Canada Examiner Engine (Fallback & Instant Zero-Cost)
    return run_local_tcf_engine(topic, questions, conversation_history, student_latest_text)

def call_openai_examiner(
    api_key: str,
    topic: Any,
    questions: List[Any],
    history: List[Dict[str, Any]],
    student_text: str,
    settings: Dict[str, str]
) -> Dict[str, Any]:
    system_prompt = settings.get("examiner_prompt", DEFAULT_EXAMINER_PROMPT)
    
    task_num = topic["task_number"]
    topic_title = topic["title"]
    scenario = topic["scenario"] or ""

    q_list_text = "\n".join([f"- {q['question_french']}" for q in questions])

    task_instructions = f"""
CONTEXTE DE L'ÉPREUVE :
Module : Expression Orale - TÂCHE {task_num} : {topic_title}
Scénario ou thématique : {scenario}
Banque de questions de référence du professeur :
{q_list_text}

RÈGLES SPÉCIFIQUES :
- Tâche 1 (Entretien dirigé) : Pose UNE question à la fois. Si l'étudiant répond, réagis brièvement ('Très bien', 'Je vois') et pose une relance ou la question suivante.
- Tâche 2 (Jeu de rôle) : Reste STRICTEMENT dans le personnage ({scenario}). Réponds aux questions posées par le candidat de façon naturelle, concise et cohérente. Ne prends pas le contrôle de la conversation.
- Tâche 3 (Opinion) : Écoute le candidat. Ne donne pas la réponse. Pose des questions de relance ('Pourquoi pensez-vous cela ?', 'Quels sont les inconvénients ?').
- Limite ta réponse à 1 à 2 phrases courtes maximum à l'oral.
"""

    messages = [
        {"role": "system", "content": f"{system_prompt}\n\n{task_instructions}"}
    ]

    for h in history[-8:]: # Keep last 8 turns for context
        role = "assistant" if h.get("speaker") == "ai" else "user"
        messages.append({"role": role, "content": h.get("text", "")})

    messages.append({"role": "user", "content": student_text})

    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": "gpt-4o",
            "messages": messages,
            "max_tokens": 150,
            "temperature": 0.7
        },
        timeout=15
    )

    if response.status_code == 200:
        data = response.json()
        reply_text = data["choices"][0]["message"]["content"].strip()
        return {"reply": reply_text, "status": "active"}
    else:
        raise Exception(f"OpenAI error: {response.text}")

def run_local_tcf_engine(topic: Any, questions: List[Any], history: List[Dict[str, Any]], student_text: str) -> Dict[str, Any]:
    task_num = topic["task_number"]
    ai_turns = [h for h in history if h.get("speaker") == "ai"]
    turn_count = len(ai_turns)

    # TASK 1: Entretien dirigé (Personal Interview)
    if task_num == 1:
        if not questions:
            fallback_qs = [
                "Bonjour, pouvez-vous vous présenter en quelques phrases ?",
                "D'où êtes-vous originaire et depuis combien de temps vivez-vous au Canada ?",
                "Que faites-vous dans la vie ? Travaillez-vous ou étudiez-vous ?",
                "Pourquoi avez-vous choisi d'apprendre le français ?",
                "Parlez-moi de votre famille ou de vos loisirs préférés le week-end.",
                "Quels sont vos projets professionnels pour les prochaines années au Canada ?"
            ]
            idx = min(turn_count, len(fallback_qs) - 1)
            reply = fallback_qs[idx]
        else:
            # Pick next question from teacher's uploaded question bank!
            # E.g. 42 questions from the PDF
            q_index = turn_count % len(questions)
            next_q = questions[q_index]["question_french"]

            transitions = [
                "D'accord, c'est très bien. Dites-moi maintenant :",
                "Je comprends tout à fait. Continuons :",
                "Très intéressant. Et à ce sujet :",
                "Merci pour cette précision. Autre question :",
                "C'est noté. Passons au point suivant :"
            ]

            if turn_count == 0:
                reply = f"Bonjour, bienvenue à l'épreuve d'expression orale. {next_q}"
            else:
                prefix = random.choice(transitions)
                reply = f"{prefix} {next_q}"

        return {"reply": reply, "status": "active"}

    # TASK 2: Jeu de rôle (Interactive Role-Play)
    elif task_num == 2:
        student_text_lower = student_text.lower()
        scenario = topic["scenario"] or ""

        # The student asks questions, AI responds as the character (Apartment owner, Gym receptionist, etc.)
        if "loyer" in student_text_lower or "prix" in student_text_lower or "coûte" in student_text_lower or "combien" in student_text_lower:
            reply = "Le montant est de 1 250 dollars canadiens par mois, tout compris."
        elif "électricité" in student_text_lower or "charge" in student_text_lower or "chauffage" in student_text_lower or "eau" in student_text_lower:
            reply = "Le chauffage et l'eau chaude sont inclus dans le bail. En revanche, l'électricité et internet sont à la charge du locataire."
        elif "meublé" in student_text_lower or "meuble" in student_text_lower:
            reply = "Oui, l'appartement est entièrement meublé : il y a un canapé, un lit double, une table avec quatre chaises et tous les électroménagers."
        elif "disponible" in student_text_lower or "quand" in student_text_lower or "date" in student_text_lower:
            reply = "Le logement est libre immédiatement à partir du premier du mois prochain."
        elif "transport" in student_text_lower or "métro" in student_text_lower or "bus" in student_text_lower:
            reply = "La station de métro la plus proche est à seulement cinq minutes à pied, et deux lignes d'autobus passent juste au coin de la rue."
        elif "animaux" in student_text_lower or "chien" in student_text_lower or "chat" in student_text_lower:
            reply = "Les petits animaux calmes comme les chats sont tolérés, mais les gros chiens ne sont pas acceptés dans l'immeuble."
        elif "stationnement" in student_text_lower or "parking" in student_text_lower or "voiture" in student_text_lower:
            reply = "Une place de stationnement intérieure chauffée est disponible pour 100 dollars de plus par mois."
        else:
            neutral_answers = [
                "Oui, absolument. C'est une excellente question, avez-vous d'autres précisions que vous aimeriez connaître ?",
                "Tout à fait, nous pouvons nous arranger pour les modalités de visite. Que souhaitez-vous savoir d'autre ?",
                "C'est possible sous certaines conditions. Avez-vous une autre question à me poser ?"
            ]
            reply = random.choice(neutral_answers)

        return {"reply": reply, "status": "active"}

    # TASK 3: Expression d'opinion
    else:
        # Opinion follow-up prompts
        follow_ups = [
            "C'est un point de vue intéressant. Pourquoi pensez-vous cela concrètement ?",
            "Pouvez-vous illustrer votre argument avec un exemple précis tiré de votre expérience personnelle ou professionnelle ?",
            "Certaines personnes affirment pourtant le contraire. Quels sont selon vous les principaux inconvénients ou limites de cette approche ?",
            "Selon vous, comment cette situation pourrait-elle évoluer au cours des dix prochaines années au Canada ?",
            "En conclusion, quelle solution préconiseriez-vous pour concilier ces deux aspects ?"
        ]
        idx = min(turn_count, len(follow_ups) - 1)
        reply = follow_ups[idx]
        return {"reply": reply, "status": "active"}
