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
    """Generates the next examiner question or role-play response following Bonjour avec Gagan's official scripts."""
    settings = get_examiner_settings()
    openai_key = (settings.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "")).strip()
    gemini_key = (settings.get("gemini_api_key") or os.getenv("GEMINI_API_KEY", "")).strip()
    groq_key = (settings.get("groq_api_key") or os.getenv("GROQ_API_KEY", "")).strip()

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (topic_id,))
    topic = cursor.fetchone()

    cursor.execute("SELECT * FROM questions WHERE topic_id = ? ORDER BY order_num ASC", (topic_id,))
    questions = cursor.fetchall()
    conn.close()

    if not topic:
        return {
            "reply": "Bonjour. Bienvenue dans la première partie. Nous allons faire connaissance pendant deux minutes. Pour commencer, pouvez-vous vous présenter en quelques phrases ?",
            "status": "active"
        }

    # Unclear / inaudible speech check: ask student to repeat in French instead of guessing
    if not is_silence_prompt and student_latest_text is not None:
        cleaned_txt = student_latest_text.strip().lower()
        ai_turns_so_far = [h for h in conversation_history if h.get("speaker") == "ai"]
        if len(ai_turns_so_far) > 0 and cleaned_txt in {"", "...", "euh", "uh", "um", "hmm", "[inaudible]", "inaudible"}:
            return {
                "reply": "Pardon, je n'ai pas bien saisi votre réponse. Pouvez-vous répéter plus clairement, s'il vous plaît ?",
                "status": "active"
            }

    # More-than-25-seconds silence rule
    if is_silence_prompt:
        if task_number == 3:
            topic_title = topic["title"] or "ce sujet"
            if any(h.get("speaker") == "student" for h in conversation_history):
                silence_responses = [
                    "Pouvez-vous développer votre idée avec un exemple concret ?",
                    "Pourquoi pensez-vous cela ? Pouvez-vous préciser votre point de vue ?",
                    "Quels sont, selon vous, les principaux avantages ou inconvénients de cette situation ?"
                ]
            else:
                silence_responses = [
                    f"Pour commencer, quelle est votre première réaction face à cette question sur {topic_title} ?",
                    "Êtes-vous plutôt d'accord ou en désaccord avec cette idée ? Pourquoi ?"
                ]
        elif task_number == 2:
            silence_responses = [
                "Je vous écoute. Avez-vous d'autres questions à me poser ?",
                "Souhaitez-vous d'autres renseignements à ce sujet ?"
            ]
        else:
            silence_responses = [
                "Prenez votre temps. Souhaitez-vous que je répète la question ?",
                "Je vous écoute. Pouvez-vous m'en dire un peu plus ?"
            ]
        return {"reply": random.choice(silence_responses), "status": "active", "is_relance": True}

    # Prefer OpenAI GPT-4o, Gemini, or Groq Llama-3.3-70b when configured
    if openai_key and len(openai_key) > 20:
        try:
            return _call_openai_compatible_examiner(
                openai_key, topic, questions, conversation_history, student_latest_text, settings,
                api_url="https://api.openai.com/v1/chat/completions", model="gpt-4o"
            )
        except Exception as e:
            print(f"OpenAI API call failed, trying next provider: {e}")

    if gemini_key and len(gemini_key) > 15:
        try:
            return call_gemini_examiner(gemini_key, topic, questions, conversation_history, student_latest_text, settings)
        except Exception as e:
            print(f"Gemini API call failed, trying next provider: {e}")

    if groq_key and len(groq_key) > 20:
        try:
            return _call_openai_compatible_examiner(
                groq_key, topic, questions, conversation_history, student_latest_text, settings,
                api_url="https://api.groq.com/openai/v1/chat/completions", model="llama-3.3-70b-versatile"
            )
        except Exception as e:
            print(f"Groq API call failed, falling back to local examiner: {e}")

    return run_local_tcf_engine(topic, questions, conversation_history, student_latest_text)


def transcribe_audio_bytes_with_whisper(audio_bytes: bytes, filename: str = "turn.webm") -> str:
    """Uses OpenAI Whisper (whisper-1) or Groq Whisper (whisper-large-v3) to recover exact French speech."""
    try:
        if not audio_bytes or len(audio_bytes) < 400:
            return ""
        settings = get_examiner_settings()
        openai_key = (settings.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "")).strip()
        groq_key = (settings.get("groq_api_key") or os.getenv("GROQ_API_KEY", "")).strip()

        providers = []
        if len(openai_key) >= 20:
            providers.append(("https://api.openai.com/v1/audio/transcriptions", openai_key, "whisper-1"))
        if len(groq_key) >= 20:
            providers.append(("https://api.groq.com/openai/v1/audio/transcriptions", groq_key, "whisper-large-v3"))

        for url, key, model in providers:
            resp = requests.post(
                url,
                headers={"Authorization": f"Bearer {key}"},
                files={"file": (filename or "turn.webm", audio_bytes, "audio/webm")},
                data={"model": model, "language": "fr"},
                timeout=20
            )
            if resp.status_code == 200:
                txt = (resp.json().get("text") or "").strip()
                if txt:
                    return txt
    except Exception as e:
        print(f"Whisper transcription skipped: {e}")
    return ""


def transcribe_audio_with_whisper(audio_path) -> str:
    """Uses configured Whisper API to recover exact spoken French transcript from a saved file."""
    try:
        if not audio_path or not audio_path.exists():
            return ""
        return transcribe_audio_bytes_with_whisper(audio_path.read_bytes(), filename=audio_path.name)
    except Exception as e:
        print(f"Whisper transcription skipped: {e}")
    return ""

def _build_examiner_task_instructions(topic: Any, questions: List[Any]) -> str:
    task_num = topic["task_number"]
    topic_title = topic["title"]
    scenario = topic["scenario"] or ""
    q_list_text = "\n".join([f"- {q['question_french']}" for q in questions])
    return f"""
CURRENT EXAM TASK:
Module: Expression Orale - Tâche {task_num}: {topic_title}
Scenario / Topic: {scenario}
Teacher's Question Bank:
{q_list_text}

STRICT RULES:
- Tâche 1: Ask ONE question at a time from the teacher's bank. Skip information already provided by the candidate. Ask at most one short follow-up when a detail deserves exploration, then move to the next teacher question.
- Tâche 2: Stay strictly in character ({scenario}). Answer the candidate's question in 1 or 2 natural sentences. Use tu with a close friend, vous with a landlord/receptionist/formal contact. Never take over the conversation.
- Tâche 3: Listen without interrupting. Give the student the floor. Only ask a short open follow-up if needed.
- Always respond ONLY in French during the simulation. Never give corrections or scores during the simulation.
- If the student's message is unclear or unintelligible, politely ask them to repeat in French rather than guessing.
"""


def _call_openai_compatible_examiner(
    api_key: str,
    topic: Any,
    questions: List[Any],
    history: List[Dict[str, Any]],
    student_text: str,
    settings: Dict[str, str],
    api_url: str = "https://api.openai.com/v1/chat/completions",
    model: str = "gpt-4o",
) -> Dict[str, Any]:
    system_prompt = settings.get("examiner_prompt", DEFAULT_EXAMINER_PROMPT)
    task_instructions = _build_examiner_task_instructions(topic, questions)

    messages = [
        {"role": "system", "content": f"{system_prompt}\n\n{task_instructions}"}
    ]

    for h in history[-10:]:
        role = "assistant" if h.get("speaker") == "ai" else "user"
        messages.append({"role": role, "content": h.get("text", "")})

    if student_text:
        messages.append({"role": "user", "content": student_text})
    else:
        messages.append({"role": "user", "content": "[Start this task with the exact scripted opening greeting and instructions in French.]"})

    response = requests.post(
        api_url,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "messages": messages,
            "max_tokens": 180,
            "temperature": 0.65
        },
        timeout=15
    )

    if response.status_code == 200:
        data = response.json()
        reply_text = data["choices"][0]["message"]["content"].strip()
        return {"reply": reply_text, "status": "active"}
    raise Exception(f"LLM API error ({model}): {response.text}")


def call_openai_examiner(
    api_key: str,
    topic: Any,
    questions: List[Any],
    history: List[Dict[str, Any]],
    student_text: str,
    settings: Dict[str, str]
) -> Dict[str, Any]:
    return _call_openai_compatible_examiner(api_key, topic, questions, history, student_text, settings)

def call_gemini_examiner(
    api_key: str,
    topic: Any,
    questions: List[Any],
    history: List[Dict[str, Any]],
    student_text: str,
    settings: Dict[str, str]
) -> Dict[str, Any]:
    system_prompt = settings.get("examiner_prompt", DEFAULT_EXAMINER_PROMPT)
    task_instructions = _build_examiner_task_instructions(topic, questions)

    conv_lines = []
    for h in history[-10:]:
        lbl = "Examinateur" if h.get("speaker") == "ai" else "Candidat"
        conv_lines.append(f"{lbl}: {h.get('text', '')}")
    if student_text:
        conv_lines.append(f"Candidat: {student_text}")
    else:
        conv_lines.append("Candidat: [Start this task with the exact scripted opening greeting and instructions in French.]")

    full_prompt = f"{system_prompt}\n\n{task_instructions}\n\nConversation so far:\n" + "\n".join(conv_lines) + "\n\nRespond ONLY as the French examiner in 1-2 natural French sentences:"

    resp = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}",
        headers={"Content-Type": "application/json"},
        json={
            "contents": [{"parts": [{"text": full_prompt}]}],
            "generationConfig": {"temperature": 0.6, "maxOutputTokens": 180}
        },
        timeout=15
    )
    if resp.status_code == 200:
        data = resp.json()
        reply_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        return {"reply": reply_text, "status": "active"}
    raise Exception(f"Gemini error: {resp.text}")

def run_local_tcf_engine(topic: Any, questions: List[Any], history: List[Dict[str, Any]], student_text: str) -> Dict[str, Any]:
    task_num = topic["task_number"]
    ai_turns = [h for h in history if h.get("speaker") == "ai"]
    student_turns = [h for h in history if h.get("speaker") == "student"]
    turn_count = len(ai_turns)
    student_lower = (student_text or "").lower()
    all_student_lower = " ".join([(h.get("text") or "").lower() for h in student_turns] + [student_lower])
    all_ai_lower = " ".join((h.get("text") or "").lower() for h in ai_turns)

    # Handle clarification/repetition requests
    if any(p in student_lower for p in ["répéter", "repeter", "pas compris", "pouvez-vous répéter", "comment ?", "pardon"]):
        if ai_turns:
            return {"reply": f"Bien sûr. Je répète ma question : {ai_turns[-1]['text']}", "status": "active"}

    # TASK 1: Guided interview · 2 minutes · No preparation
    if task_num == 1:
        if turn_count == 0:
            return {
                "reply": "Bonjour. Bienvenue dans la première partie. Nous allons faire connaissance pendant deux minutes. Pour commencer, pouvez-vous vous présenter en quelques phrases ?",
                "status": "active"
            }

        # Context-aware French reaction + 1 short natural follow-up when warranted
        last_ai = ai_turns[-1]["text"].lower() if ai_turns else ""
        already_followed_up = any(k in last_ai for k in ["responsabilités", "pourquoi", "qu'est-ce qui vous plaît", "quel quartier"])

        ack = random.choice(["Très bien.", "Je vois.", "C'est intéressant.", "D'accord, merci."])
        if any(w in student_lower for w in ["canada", "montréal", "toronto", "ottawa", "québec", "vancouver", "brampton"]):
            ack = "C'est très bien."
        elif any(w in student_lower for w in ["travaille", "entreprise", "ingénieur", "informatique", "enseignant", "infirmier", "commerce", "poste"]):
            ack = "Très bien, c'est un domaine intéressant."

        if not already_followed_up:
            if any(w in student_lower for w in ["travaille", "entreprise", "métier", "poste", "emploi", "transport", "société"]) and "responsabilités" not in all_ai_lower:
                return {"reply": f"{ack} Quelles sont vos principales responsabilités dans votre travail ?", "status": "active"}
            if any(w in student_lower for w in ["étudie", "université", "diplôme", "gestion", "études", "domaine"]) and "choisi ce domaine" not in all_ai_lower:
                return {"reply": f"{ack} Pourquoi avez-vous choisi ce domaine en particulier ?", "status": "active"}
            if any(w in student_lower for w in ["sport", "musique", "lecture", "voyager", "cuisine", "cinéma"]) and "souvent" not in all_ai_lower and "fréquence" not in all_ai_lower:
                return {"reply": f"{ack} À quelle fréquence pratiquez-vous cette activité ?", "status": "active"}

        # Detect topics already answered by candidate so we never ask redundant questions
        topic_done = {
            "présenter": True,
            "originaire": any(w in all_student_lower for w in ["viens d", "originaire", "né à", "née à", "depuis"]),
            "canada": any(w in all_student_lower for w in ["canada", "montréal", "toronto", "québec", "ottawa", "ans que je"]),
            "travail": any(w in all_student_lower for w in ["travaille", "emploi", "métier", "poste", "ingénieur", "étudie", "étudiant"]),
            "français": any(w in all_student_lower for w in ["apprends le français", "tcf", "immigration", "carrière"]),
            "temps libre": any(w in all_student_lower for w in ["temps libre", "loisir", "sport", "football", "musique", "lecture", "weekend"]),
            "projet": any(w in all_student_lower for w in ["objectif", "projet", "avenir", "prochaines années", "souhaite"]),
        }

        if questions:
            available_qs = [q["question_french"] for q in questions[1:]] if len(questions) > 1 else [q["question_french"] for q in questions]
            unasked = [q for q in available_qs if q.lower()[:28] not in all_ai_lower]
            # Prefer questions not already covered by candidate's previous turn
            fresh = [
                q for q in unasked
                if not any(k in q.lower() and done for k, done in topic_done.items())
            ]
            pool = fresh or unasked or available_qs
            return {"reply": f"{ack} {pool[0]}", "status": "active"}

        fallback_bank = [
            ("originaire", "D'où êtes-vous originaire et depuis combien de temps vivez-vous ici ?"),
            ("travail", "Que faites-vous actuellement dans la vie : travaillez-vous ou faites-vous des études ?"),
            ("français", "Pour quelles raisons principales avez-vous décidé d'apprendre le français ?"),
            ("temps libre", "Quelles activités aimez-vous faire pendant votre temps libre ou le week-end ?"),
            ("projet", "Quels sont vos projets personnels ou professionnels pour les prochaines années ?"),
        ]
        for key, q_text in fallback_bank:
            if not topic_done.get(key) and q_text.lower()[:24] not in all_ai_lower:
                return {"reply": f"{ack} {q_text}", "status": "active"}
        return {"reply": f"{ack} Pouvez-vous me parler d'un souvenir marquant ou d'un voyage récent ?", "status": "active"}

    # TASK 2: Candidate-led role-play · 2 min prep + 3m30s dialogue
    elif task_num == 2:
        scenario = topic["scenario"] or ""
        sc_lower = scenario.lower()
        is_friend = any(w in sc_lower for w in ["ami", "amie", "collègue", "copain", "copine"])

        if turn_count == 0:
            return {
                "reply": f"Bonjour. Bienvenue dans la deuxième partie. Nous allons jouer une situation de la vie quotidienne. {scenario} Vous posez les questions pour obtenir des renseignements. Vous avez deux minutes pour préparer vos questions. Vous pouvez prendre des notes.",
                "status": "prep"
            }

        if any(w in student_lower for w in ["loyer", "prix", "coûte", "coute", "combien", "tarif", "budget", "payer", "frais"]):
            if is_friend:
                reply = "L'entrée coûte 45 dollars pour la journée, ou 95 dollars pour tout le week-end, avec une réduction étudiante de 15 %."
            elif any(w in sc_lower for w in ["cours", "formation", "école", "sport", "club", "gym"]):
                reply = "L'inscription coûte 65 dollars par mois, sans frais de dossier si vous vous inscrivez avant vendredi."
            else:
                reply = "Le tarif est de 1 250 dollars canadiens par mois, et un dépôt de garantie d'un mois est demandé à la signature."
        elif any(w in student_lower for w in ["électricité", "charge", "chauffage", "eau", "internet", "inclus", "compris", "équipement"]):
            reply = "Le chauffage et l'eau chaude sont inclus, mais l'électricité et Internet restent à votre charge." if not is_friend else "Oui, tout le matériel de base est fourni sur place, tu n'as rien besoin d'apporter !"
        elif any(w in student_lower for w in ["meublé", "meuble", "chambre", "taille", "surface", "pièce", "bruit", "calme", "quartier"]):
            reply = "C'est un logement lumineux de 48 mètres carrés dans une rue calme, partiellement meublé avec cuisine équipée." if not is_friend else "Le lieu est vraiment spacieux et très convivial, avec une ambiance super agréable !"
        elif any(w in student_lower for w in ["disponible", "quand", "date", "horaire", "heure", "ouvert", "jour", "durée"]):
            reply = "Nous sommes disponibles du lundi au samedi de 9 h à 19 h, et les places commencent dès le premier du mois prochain." if not is_friend else "Ça commence samedi à 10 h et ça dure jusqu'à 18 h, donc on a largement le temps !"
        elif any(w in student_lower for w in ["transport", "métro", "bus", "stationnement", "parking", "adresse", "où", "situé"]):
            reply = "C'est situé à cinq minutes à pied de la station de métro centrale, avec un stationnement gratuit juste derrière le bâtiment."
        elif any(w in student_lower for w in ["inscription", "inscrire", "réserver", "documents", "papier", "dossier", "visite", "visiter", "condition"]):
            reply = "Pour réserver ou organiser une visite, il suffit d'une pièce d'identité et d'un justificatif de domicile ou d'emploi." if not is_friend else "Tu peux réserver directement en ligne en deux minutes avec juste ton nom et ton courriel !"
        elif any(w in student_lower for w in ["annuler", "remboursement", "modifier", "changement", "garantie"]):
            reply = "Vous pouvez annuler ou modifier sans frais jusqu'à 48 heures à l'avance." if not is_friend else "Pas d'inquiétude, tu peux annuler gratuitement jusqu'à deux jours avant !"
        elif any(w in student_lower for w in ["merci", "au revoir", "bonne journée", "à bientôt"]):
            reply = "Avec plaisir ! Dis-moi si tu veux qu'on y aille ensemble." if is_friend else "Je vous en prie, ce fut un plaisir de vous renseigner. Bonne journée !"
        elif any(w in student_lower for w in ["bonjour", "salut", "ça va", "allô", "allo"]):
            reply = "Salut ! Oui ça va super ! Dis-moi, qu'est-ce que tu veux savoir exactement ?" if is_friend else "Bonjour ! Oui, très bien merci. Je vous écoute, quelles sont vos questions ?"
        else:
            reply = "Oui, c'est tout à fait possible. Avez-vous d'autres précisions à me demander ?" if not is_friend else "Oui, bien sûr ! Tu veux savoir autre chose sur l'organisation ?"

        return {"reply": reply, "status": "active"}

    # TASK 3: Expression of an opinion · 4m30s · No preparation
    else:
        if turn_count == 0:
            scenario_q = topic["scenario"] or topic["title"]
            prompt_q = scenario_q if "?" in scenario_q else f"{scenario_q} Êtes-vous d'accord avec cette affirmation ?"
            return {
                "reply": f"Bonjour. Bienvenue dans la troisième et dernière partie. Je vais vous proposer un sujet. Vous allez donner votre point de vue et l'expliquer à l'aide de raisons et d'exemples. {prompt_q} Vous avez quatre minutes trente. Je vous écoute.",
                "status": "active"
            }

        # Theme-aware examiner counter-arguments & probes so debate feels responsive
        if any(w in student_lower for w in ["télétravail", "maison", "distance", "ordinateur", "technologie", "ia", "internet", "écran"]):
            themed = "C'est un argument intéressant. Mais ne pensez-vous pas que cette tendance risque aussi de créer de l'isolement social ou de réduire la communication humaine ?"
        elif any(w in student_lower for w in ["argent", "coût", "cher", "économie", "salaire", "budget", "prix"]):
            themed = "Vous évoquez l'aspect financier, ce qui est pertinent. Selon vous, comment les gouvernements ou les entreprises pourraient-ils rendre cette solution plus accessible à tous ?"
        elif any(w in student_lower for w in ["environnement", "pollution", "transport", "voiture", "écologie", "climat"]):
            themed = "Effectivement, l'impact écologique est majeur. Pourtant, beaucoup de gens hésitent encore à changer leurs habitudes : comment les convaincre concrètement ?"
        elif any(w in student_lower for w in ["école", "éducation", "étudiant", "jeunes", "enfant", "apprendre"]):
            themed = "C'est un point de vue nuancé. Pourriez-vous illustrer votre idée par un exemple concret tiré de l'expérience scolaire ou universitaire ?"
        else:
            themed = None

        if themed and themed.lower()[:30] not in all_ai_lower:
            return {"reply": themed, "status": "active"}

        follow_ups = [
            "Merci pour cette explication. Pouvez-vous donner un exemple concret de la vie quotidienne pour appuyer votre point de vue ?",
            "D'un autre côté, quels seraient selon vous les principaux inconvénients ou limites de cette situation ?",
            "Et à long terme, pensez-vous que cette évolution aura plutôt un effet positif sur notre société ? Pourquoi ?"
        ]
        for fu in follow_ups:
            if fu.lower()[:28] not in all_ai_lower:
                return {"reply": fu, "status": "active"}
        return {"reply": "Merci beaucoup. Souhaitez-vous ajouter un dernier argument pour conclure votre réflexion ?", "status": "active"}
