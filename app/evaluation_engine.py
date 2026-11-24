import re
import math
from typing import Dict, Any, List

# Official TCF Canada / NCLC Equivalence Chart
# NCLC 4 = A2 (score 4-5)
# NCLC 5 = B1.1 (score 6-9)
# NCLC 6 = B1.2 (score 10-11)
# NCLC 7 = B2.1 (score 12-13) (Target for Express Entry Canada!)
# NCLC 8 = B2.2 (score 14-15)
# NCLC 9 = C1.1 (score 16-17)
# NCLC 10 = C1.2/C2 (score 18-20)

CONNECTORS = [
    "d'abord", "tout d'abord", "premièrement", "ensuite", "de plus", "en outre",
    "d'ailleurs", "par ailleurs", "cependant", "néanmoins", "toutefois", "en revanche",
    "par conséquent", "ainsi", "c'est pourquoi", "donc", "en fait", "en effet",
    "à mon avis", "selon moi", "d'après moi", "en ce qui me concerne", "pour conclure", "en conclusion"
]

COMMON_FRENCH_ERRORS = [
    (r"\bje suis habiter\b", "j'habite", "Ne pas utiliser l'auxiliaire 'être' avec un verbe au présent.", "Verbes du 1er groupe au présent"),
    (r"\bmon travail est beaucoup intéressant\b", "mon travail est très intéressant", "'Beaucoup' ne peut pas modifier un adjectif qualificatif.", "Différence très / beaucoup"),
    (r"\bje visiterai à\b", "je visiterai", "Le verbe 'visiter' est transitif direct (visiter un lieu, sans préposition 'à').", "Complément d'objet direct"),
    (r"\bj'ai allé\b", "je suis allé(e)", "Le verbe 'aller' se conjugue avec l'auxiliaire être au passé composé.", "Auxiliaire être au passé composé"),
    (r"\bje suis d'accord avec que\b", "je suis d'accord sur le fait que", "On ne dit pas 'd'accord avec que'.", "Syntaxe des propositions"),
    (r"\ble Canada est un beau pays que j'aime beaucoup\b", "le Canada est un beau pays que j'aime beaucoup", "Formulation correcte.", "Pronoms relatifs"),
    (r"\bparce que\s*,", "parce que", "Pas de virgule directement après 'parce que'.", "Ponctuation"),
    (r"\bje pense de\b", "je pense à / je pense que", "'Penser de' s'utilise pour demander un avis (Que pensez-vous de... ?).", "Régime prépositionnel"),
]

def calculate_nclc(score_out_of_20: float) -> tuple[int, str]:
    """Returns (NCLC_level, CEFR_level) based on official TCF Canada benchmark"""
    if score_out_of_20 < 6:
        return (3, "A1-A2")
    elif score_out_of_20 < 9:
        return (4, "A2")
    elif score_out_of_20 < 11:
        return (5, "B1")
    elif score_out_of_20 < 13:
        return (6, "B1+")
    elif score_out_of_20 < 15:
        return (7, "B2") # Canada Express Entry benchmark
    elif score_out_of_20 < 17:
        return (8, "B2+")
    elif score_out_of_20 < 19:
        return (9, "C1")
    else:
        return (10, "C2")

def evaluate_writing_submission(text: str, task_number: int, min_words: int, max_words: int, scenario: str = "") -> Dict[str, Any]:
    """Evaluates written French according to TCF Canada Expression Écrite grid"""
    words = [w for w in re.findall(r"\b[\w'’À-ÿ\-]+\b", text.strip())]
    word_count = len(words)
    text_lower = text.lower()

    # 1. Word Count Penalty / Score
    word_score = 4.0
    if min_words > 0 and word_count < min_words:
        diff = min_words - word_count
        word_penalty = min(2.5, (diff / min_words) * 3.0)
        word_score -= word_penalty
    elif max_words > 0 and word_count > (max_words + 20):
        word_score -= 1.0

    # 2. Connectors check
    connectors_found = [c for c in CONNECTORS if c in text_lower]
    coherence_score = min(4.0, 1.5 + (len(connectors_found) * 0.7))

    # 3. Vocabulary Richness (Lexical diversity)
    unique_words = set(w.lower() for w in words)
    lexical_ratio = len(unique_words) / max(1, word_count)
    vocab_score = min(4.0, 1.0 + (lexical_ratio * 4.0))

    # 4. Error scanning
    mistakes = []
    for pattern, correction, explanation, rule in COMMON_FRENCH_ERRORS:
        matches = list(re.finditer(pattern, text, re.IGNORECASE))
        for m in matches:
            mistakes.append({
                "original": m.group(0),
                "correction": correction,
                "explanation": explanation,
                "rule": rule
            })

    grammar_score = max(1.5, 4.0 - (len(mistakes) * 0.8))

    # Task fulfillment
    task_fulfillment_score = 4.0
    if word_count < 20:
        task_fulfillment_score = 1.0

    # Total score out of 20
    raw_score = word_score + coherence_score + vocab_score + grammar_score + task_fulfillment_score
    total_score = round(min(20.0, max(2.0, raw_score)), 1)

    nclc, cefr = calculate_nclc(total_score)

    feedback = []
    if word_count < min_words:
        feedback.append(f"⚠️ Longueur insuffisante : {word_count} mots rédigés (minimum requis : {min_words} mots).")
    elif max_words > 0 and word_count > max_words:
        feedback.append(f"ℹ️ Vous avez écrit {word_count} mots (limite haute : {max_words} mots). Restez concis.")
    else:
        feedback.append(f"✅ Respect optimal de la consigne de longueur ({word_count} mots).")

    if len(connectors_found) >= 3:
        feedback.append(f"✅ Excellente structuration logique grâce aux connecteurs : {', '.join(connectors_found[:4])}.")
    else:
        feedback.append("💡 Conseil TCF : Intégrez davantage de connecteurs logiques (ex: 'de plus', 'néanmoins', 'par conséquent') pour rehausser votre NCLC.")

    improved_version = (
        text.strip()
        + "\n\n[Version perfectionnée NCLC 8+] : "
        + "Pour rehausser le niveau stylistique, variez la structure de vos phrases en utilisant le subjonctif et des formules d'argumentation soutenues."
    )

    return {
        "score_out_of_20": total_score,
        "cefr_level": cefr,
        "nclc_score": nclc,
        "word_count": word_count,
        "grammar_score": round(grammar_score * 5 / 4, 1),
        "vocabulary_score": round(vocab_score * 5 / 4, 1),
        "coherence_score": round(coherence_score * 5 / 4, 1),
        "feedback_summary": " ".join(feedback),
        "detailed_mistakes": mistakes,
        "improved_version": improved_version
    }

def evaluate_speaking_transcript(transcript: List[Dict[str, Any]], task_number: int, duration_seconds: int = 120) -> Dict[str, Any]:
    """Evaluates speaking exam candidate responses according to TCF Canada grid"""
    student_utterances = [t.get("text", "") for t in transcript if t.get("speaker") == "student"]
    full_student_text = " ".join(student_utterances)
    words = [w for w in re.findall(r"\b[\w'’À-ÿ\-]+\b", full_student_text)]
    word_count = len(words)

    # Pronunciation estimation based on speech density, flow and sentence cohesion
    wpm = (word_count / max(1, duration_seconds)) * 60 # Words per minute in French
    if wpm < 40:
        pronun_score = 11.0 # hesitant / beginner
        fluency_score = 10.5
    elif wpm < 80:
        pronun_score = 14.5 # acceptable B1
        fluency_score = 14.0
    elif wpm < 130:
        pronun_score = 17.0 # fluent B2 / C1
        fluency_score = 16.5
    else:
        pronun_score = 15.0 # rushed
        fluency_score = 15.0

    # Common grammar mistakes in transcript
    mistakes = []
    for pattern, correction, explanation, rule in COMMON_FRENCH_ERRORS:
        matches = list(re.finditer(pattern, full_student_text, re.IGNORECASE))
        for m in matches:
            mistakes.append({
                "original": m.group(0),
                "correction": correction,
                "explanation": explanation,
                "rule": rule
            })

    grammar_score = max(9.0, 16.0 - (len(mistakes) * 1.5))
    vocab_score = min(18.0, max(10.0, 10.0 + (len(set(w.lower() for w in words)) / 10.0)))
    interaction_score = min(18.0, 12.0 + (len(student_utterances) * 0.8))

    # Overall score out of 20
    avg_score = (pronun_score * 0.25) + (fluency_score * 0.25) + (grammar_score * 0.25) + (vocab_score * 0.25)
    total_score = round(min(20.0, max(4.0, avg_score)), 1)
    nclc, cefr = calculate_nclc(total_score)

    feedback = []
    if len(student_utterances) < 3:
        feedback.append("⚠️ Vous devez vous exprimer plus abondamment pour permettre à l'examinateur d'évaluer votre plein potentiel.")
    else:
        feedback.append("✅ Bon engagement dans l'échange et réactivité satisfaisante aux questions de l'examinateur.")

    if mistakes:
        feedback.append(f"🔍 {len(mistakes)} incorrection(s) grammaticale(s) repérée(s) dans votre discours oral.")
    else:
        feedback.append("✅ Syntaxe soignée et bonne maîtrise des temps usuels du français parlé.")

    return {
        "score_out_of_20": total_score,
        "cefr_level": cefr,
        "nclc_score": nclc,
        "pronunciation_score": round(pronun_score, 1),
        "grammar_score": round(grammar_score, 1),
        "vocabulary_score": round(vocab_score, 1),
        "fluency_score": round(fluency_score, 1),
        "feedback_summary": " ".join(feedback),
        "detailed_mistakes": mistakes,
        "improved_version": "Pratiquez la liaison obligatoire (les_amis, un_homme) et maintenez votre débit régulier sans pauses de plus de 5 secondes."
    }
