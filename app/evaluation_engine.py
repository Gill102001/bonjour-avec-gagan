import re
import html
from typing import Dict, Any, List, Tuple

CONNECTORS_BASIC = [
    "d'abord", "ensuite", "puis", "enfin", "donc", "mais", "parce que", "aussi", "et", "ou"
]

CONNECTORS_ADVANCED = [
    "tout d'abord", "premièrement", "de plus", "en outre", "d'ailleurs", "par ailleurs",
    "cependant", "néanmoins", "toutefois", "en revanche", "par conséquent", "ainsi",
    "c'est pourquoi", "en effet", "à mon avis", "selon moi", "en ce qui me concerne",
    "afin de", "pour conclure", "en conclusion", "bien que", "malgré"
]

# Pattern: (regex, category, correction, explanation_fr, explanation_en)
COMMON_FRENCH_ERROR_RULES: List[Tuple[str, str, str, str, str]] = [
    (r"\bje suis habiter\b", "grammaire", "j'habite",
     "Ne pas utiliser l'auxiliaire « être » avec un verbe au présent.",
     "Do not use the auxiliary 'être' with a present-tense verb."),
    (r"\bj'ai habité\b(?=.*(?:actuellement|maintenant|en ce moment))", "grammaire", "j'habite",
     "Utilisez le présent pour une situation actuelle.",
     "Use the present tense for a current living situation."),
    (r"\bmon travail est beaucoup intéressant\b", "grammaire", "mon travail est très intéressant",
     "« Beaucoup » ne modifie pas directement un adjectif qualificatif ; utilisez « très ».",
     "'Beaucoup' cannot directly modify an adjective; use 'très'."),
    (r"\bj'aimeraos\b", "grammaire", "j'aimerais",
     "Le conditionnel présent de « aimer » s'écrit « j'aimerais ».",
     "The conditional present of 'aimer' is spelled 'j'aimerais'."),
    (r"\bcontinuer à améliorer\b", "grammaire", "continuer d'améliorer",
     "Après « continuer », on privilégie « de » devant une voyelle ou pour le style soutenu.",
     "After 'continuer', 'de' is preferred before a vowel or in formal style."),
    (r"\bde beaucoup de efforts\b", "grammaire", "beaucoup d'efforts",
     "On dit « beaucoup d'efforts » (sans « de » devant et avec élision devant voyelle).",
     "Use 'beaucoup d'efforts' (no 'de' before 'beaucoup', and elide 'de' before a vowel)."),
    (r"\b(?:un|une)\s+diplôme d'université\b", "grammaire", "un diplôme universitaire",
     "L'expression idiomatique est « un diplôme universitaire ».",
     "The standard French expression is 'un diplôme universitaire'."),
    (r"\bles transports en commun est\b", "grammaire", "les transports en commun sont",
     "Le sujet « les transports en commun » est pluriel ; le verbe doit être au pluriel (« sont »).",
     "The subject 'les transports en commun' is plural, so the verb must be 'sont'."),
    (r"\ben transports en commun\b", "lexique", "en transport en commun",
     "L'expression désignant le mode de déplacement s'emploie au singulier : « en transport en commun ».",
     "When referring to the mode of transport, use the singular: 'en transport en commun'."),
    (r"\bla festival\b", "grammaire", "le festival",
     "« Festival » est un nom masculin ; il faut l'article « le ».",
     "'Festival' is masculine, so use the definite article 'le'."),
    (r"\bun atmosphère\b", "grammaire", "une atmosphère",
     "« Atmosphère » est un nom féminin ; on dit « une atmosphère ».",
     "'Atmosphère' is feminine, so use 'une atmosphère'."),
    (r"\bdévelopper des nouvelles compétences\b", "grammaire", "développer de nouvelles compétences",
     "Devant un adjectif précédant un nom pluriel, « des » devient « de ».",
     "Before an adjective + plural noun, 'des' becomes 'de'."),
    (r"\bquel type d'activités sont proposées\b", "grammaire", "quel type d'activités est proposé",
     "Le noyau du sujet « quel type » est singulier.",
     "The head noun 'quel type' is singular."),
    (r"\bsur la place\b", "lexique", "sur place",
     "L'expression correcte pour dire « à cet endroit » est « sur place ».",
     "The idiomatic expression meaning 'on site' is 'sur place'."),
    (r"\bj'ai allé\b", "grammaire", "je suis allé(e)",
     "Le verbe « aller » se conjugue avec l'auxiliaire « être » au passé composé.",
     "The verb 'aller' takes the auxiliary 'être' in the passé composé."),
    (r"\brepas faites maison\b", "grammaire", "repas faits maison",
     "Le participe passé s'accorde avec « repas » (masculin pluriel) → « faits ».",
     "The past participle agrees with 'repas' (masculine plural) → 'faits'."),
    (r"\bje visiterai à\b", "grammaire", "je visiterai",
     "Le verbe « visiter » est transitif direct (sans préposition « à »).",
     "The verb 'visiter' is directly transitive (no 'à')."),
    (r"\b(?:euh,?\s*){2,}", "grammaire", "",
     "Les hésitations répétées (« euh ») nuisent à la fluidité du discours.",
     "Repeated hesitation fillers ('euh') disrupt spoken fluency."),
]


def calculate_nclc(score_out_of_20: float) -> Tuple[int, str]:
    """Official TCF Canada / NCLC Equivalence Chart."""
    if score_out_of_20 < 4:
        return (2, "A1")
    elif score_out_of_20 < 6:
        return (4, "A2")
    elif score_out_of_20 < 8:
        return (5, "B1")
    elif score_out_of_20 < 10:
        return (6, "B1+")
    elif score_out_of_20 < 12:
        return (7, "B2")
    elif score_out_of_20 < 15:
        return (8, "B2+")
    elif score_out_of_20 < 18:
        return (9, "C1")
    else:
        return (10, "C2")


def _analyze_text_errors(text: str) -> Tuple[List[Dict[str, str]], str, str, str]:
    """
    Finds confirmed errors in a candidate text and returns:
    (errors_list, corrected_text, highlighted_original_html, highlighted_corrected_html)
    """
    errors: List[Dict[str, str]] = []
    matches_to_highlight: List[Tuple[int, int, str, str]] = []

    for pattern, category, correction, exp_fr, exp_en in COMMON_FRENCH_ERROR_RULES:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            orig = m.group(0)
            # Avoid duplicate overlapping matches
            if any(not (m.end() <= s or m.start() >= e) for s, e, _, _ in matches_to_highlight):
                continue
            matches_to_highlight.append((m.start(), m.end(), orig, correction))
            errors.append({
                "category": category,
                "original": orig,
                "correction": correction if correction else "(à supprimer / remove)",
                "explanation": f"{exp_fr} — {exp_en}",
                "explanation_fr": exp_fr,
                "explanation_en": exp_en,
                "rule": category.capitalize()
            })

    matches_to_highlight.sort(key=lambda x: x[0])

    orig_html_parts = []
    corr_html_parts = []
    corr_text_parts = []
    last_idx = 0

    for start, end, orig, corr in matches_to_highlight:
        plain_chunk = text[last_idx:start]
        orig_html_parts.append(html.escape(plain_chunk))
        corr_html_parts.append(html.escape(plain_chunk))
        corr_text_parts.append(plain_chunk)

        orig_html_parts.append(
            f'<span class="bg-red-200/80 text-red-900 px-1 rounded font-semibold">{html.escape(orig)}</span>'
        )
        if corr:
            corr_html_parts.append(
                f'<span class="bg-emerald-200/80 text-emerald-900 px-1 rounded font-semibold">{html.escape(corr)}</span>'
            )
            corr_text_parts.append(corr)

        last_idx = end

    tail = text[last_idx:]
    orig_html_parts.append(html.escape(tail))
    corr_html_parts.append(html.escape(tail))
    corr_text_parts.append(tail)

    return (
        errors,
        "".join(corr_text_parts).strip(),
        "".join(orig_html_parts),
        "".join(corr_html_parts)
    )


def _rating_label(score_5: float, kind: str) -> str:
    if kind == "fluency":
        return "fluid" if score_5 >= 4.0 else ("hesitant" if score_5 >= 2.5 else "fragmented")
    if kind == "coherence":
        return "strong" if score_5 >= 4.0 else ("adequate" if score_5 >= 2.5 else "limited")
    if kind == "grammar":
        return "high" if score_5 >= 4.0 else ("moderate" if score_5 >= 2.5 else "limited")
    return "rich" if score_5 >= 4.0 else ("adequate" if score_5 >= 2.5 else "basic")


def evaluate_writing_submission(
    text: str,
    task_number: int,
    min_words: int,
    max_words: int,
    scenario: str = ""
) -> Dict[str, Any]:
    """Evaluates written French according to TCF Canada Expression Écrite grid & Aims-style report."""
    words = [w for w in re.findall(r"\b[\w'’À-ÿ\-]+\b", text.strip())]
    word_count = len(words)
    sentences = [s for s in re.split(r"[.!?]+", text.strip()) if s.strip()]
    sentence_count = len(sentences)
    text_lower = text.lower()

    basic_conn_count = sum(1 for c in CONNECTORS_BASIC if re.search(rf"\b{re.escape(c)}\b", text_lower))
    adv_conn_count = sum(1 for c in CONNECTORS_ADVANCED if c in text_lower)
    complex_structures = len(re.findall(r"\b(qui|que|dont|où|afin de|bien que|si\s+\w+|parce que|lorsque)\b", text_lower))

    errors, corrected_text, orig_html, corr_html = _analyze_text_errors(text)

    # 4 Criteria out of 5
    if min_words > 0 and word_count < min_words:
        task_app = max(1.5, round(4.0 * (word_count / min_words), 1))
    elif max_words > 0 and word_count > (max_words + 25):
        task_app = 3.5
    else:
        task_app = 4.5 if word_count >= min_words else 3.0

    linguistic_mastery = round(max(1.0, min(5.0, 4.5 - (len(errors) * 0.5))), 1)
    coherence_struct = round(min(5.0, 2.0 + (adv_conn_count * 0.6) + (basic_conn_count * 0.2)), 1)
    written_fluency = round(min(5.0, 2.0 + (complex_structures * 0.5) + (0.5 if sentence_count >= 4 else 0)), 1)

    raw_score = round(min(20.0, max(2.0, task_app + linguistic_mastery + coherence_struct + written_fluency)), 1)
    final_score = raw_score
    nclc, cefr = calculate_nclc(final_score)

    insufficient = word_count < 15

    fr_feedback = (
        f"Éléments insuffisants : seulement {word_count} mot(s) rédigé(s)."
        if insufficient else
        f"Production de {word_count} mots ({sentence_count} phrases). "
        f"{'Respect de la longueur demandée.' if min_words <= word_count <= (max_words or 999) else f'Attention à la consigne de longueur ({min_words}-{max_words} mots).'} "
        f"{len(errors)} erreur(s) linguistique(s) identifiée(s) et {adv_conn_count} connecteur(s) avancé(s) relevé(s)."
    )
    en_feedback = (
        f"Insufficient evidence: only {word_count} word(s) written."
        if insufficient else
        f"The response is assessed at {cefr} (NCLC {nclc}) with {word_count} words across {sentence_count} sentences. "
        f"Strengths: {'appropriate length and structure' if word_count >= min_words else 'clear attempt at task communication'}. "
        f"Weaknesses: {len(errors)} grammatical/lexical error(s) detected and {adv_conn_count} advanced connector(s) used, justifying {final_score}/20."
    )

    report_payload = {
        "module": "writing",
        "task_number": task_number,
        "insufficient_evidence": insufficient,
        "raw_score": raw_score,
        "final_score": final_score,
        "cefr_level": cefr,
        "nclc_score": nclc,
        "performance_overview": {
            "Fluency": _rating_label(written_fluency, "fluency"),
            "Coherence": _rating_label(coherence_struct, "coherence"),
            "Grammar control": _rating_label(linguistic_mastery, "grammar"),
            "Vocabulary range": _rating_label(linguistic_mastery, "vocab")
        },
        "criteria": [
            {"name": "Task Appropriateness", "score": task_app, "max": 5},
            {"name": "Linguistic Mastery", "score": linguistic_mastery, "max": 5},
            {"name": "Coherence and Structure", "score": coherence_struct, "max": 5},
            {"name": "Written Fluency", "score": written_fluency, "max": 5}
        ],
        "counts": {
            "Words": word_count,
            "Sentences": sentence_count,
            "Basic connectors": basic_conn_count,
            "Advanced connectors": adv_conn_count,
            "Complex structures": complex_structures
        },
        "turns": [
            {
                "turn_number": 1,
                "examiner_prompt": scenario or f"Expression Écrite — Tâche {task_number}",
                "original_text": text,
                "highlighted_original_html": orig_html,
                "corrected_text": corrected_text,
                "highlighted_corrected_html": corr_html,
                "grammar_errors": sum(1 for e in errors if e["category"] == "grammaire"),
                "vocab_errors": sum(1 for e in errors if e["category"] == "lexique"),
                "errors": errors
            }
        ],
        "french_summary": fr_feedback,
        "english_summary": en_feedback,
        "next_exercise_fr": "Rédigez une nouvelle version en intégrant au moins 3 connecteurs avancés (cependant, par conséquent, afin de).",
        "next_exercise_en": "Rewrite a version integrating at least 3 advanced connectors (cependant, par conséquent, afin de)."
    }

    return {
        "score_out_of_20": final_score,
        "cefr_level": cefr,
        "nclc_score": nclc,
        "word_count": word_count,
        "grammar_score": round(linguistic_mastery * 4, 1),
        "vocabulary_score": round(linguistic_mastery * 4, 1),
        "coherence_score": round(coherence_struct * 4, 1),
        "feedback_summary": f"{fr_feedback}\n\n{en_feedback}",
        "detailed_mistakes": errors,
        "improved_version": corrected_text,
        "report_json": report_payload
    }


def evaluate_speaking_transcript(
    transcript: List[Dict[str, Any]],
    task_number: int,
    duration_seconds: int = 120
) -> Dict[str, Any]:
    """Evaluates speaking candidate turns according to Bonjour avec Gagan & TCF Canada criteria."""
    student_turns_raw = [t for t in transcript if t.get("speaker") == "student"]
    full_student_text = " ".join(t.get("text", "") for t in student_turns_raw)
    words = [w for w in re.findall(r"\b[\w'’À-ÿ\-]+\b", full_student_text)]
    word_count = len(words)
    insufficient = word_count < 10

    # Build turn-by-turn analysis pairing each student turn with preceding examiner turn
    turn_cards = []
    all_errors = []
    conversation_table = []

    last_examiner_text = "Bonjour, bienvenue à l'épreuve orale du TCF Canada."
    turn_idx = 0

    for entry in transcript:
        spk = entry.get("speaker")
        txt = (entry.get("text") or "").strip()
        if not txt:
            continue

        if spk == "ai":
            last_examiner_text = txt
            conversation_table.append({
                "speaker": "Examinateur",
                "original": txt,
                "suggested_change": ""
            })
        elif spk == "student":
            turn_idx += 1
            t_errors, t_corr_text, t_orig_html, t_corr_html = _analyze_text_errors(txt)
            all_errors.extend(t_errors)

            g_cnt = sum(1 for e in t_errors if e["category"] == "grammaire")
            v_cnt = sum(1 for e in t_errors if e["category"] == "lexique")
            filler_cnt = len(re.findall(r"\b(euh|uh|um)\b", txt, re.IGNORECASE))
            t_words = len(re.findall(r"\b[\w'’À-ÿ\-]+\b", txt))
            flu_pct = max(60, min(98, 94 - (filler_cnt * 4)))
            acc_pct = max(55, min(98, 96 - (len(t_errors) * 5)))
            pron_pct = max(65, min(96, 88 - (filler_cnt * 2)))

            turn_cards.append({
                "turn_number": turn_idx,
                "examiner_prompt": last_examiner_text,
                "original_text": txt,
                "highlighted_original_html": t_orig_html,
                "corrected_text": t_corr_text,
                "highlighted_corrected_html": t_corr_html,
                "grammar_errors": g_cnt,
                "vocab_errors": v_cnt,
                "pronunciation_pct": pron_pct,
                "fluency_pct": flu_pct,
                "accuracy_pct": acc_pct,
                "errors": t_errors
            })

            if t_errors:
                reason = "; ".join(f"{e['original']} → {e['correction']}" for e in t_errors[:2])
                conversation_table.append({
                    "speaker": "Candidat",
                    "original": txt,
                    "suggested_change": f"{t_corr_text} ({reason})"
                })
            else:
                conversation_table.append({
                    "speaker": "Candidat",
                    "original": txt,
                    "suggested_change": ""
                })

    # Compute criterion scores out of 5
    wpm = (word_count / max(1, duration_seconds)) * 60
    fluency_5 = 4.0 if 70 <= wpm <= 135 else (3.0 if wpm >= 40 else 2.0)
    if insufficient:
        fluency_5 = 1.0

    task_app_5 = 4.0 if len(student_turns_raw) >= 3 else (3.0 if len(student_turns_raw) >= 1 else 1.0)
    ling_5 = round(max(1.5, min(5.0, 4.5 - (len(all_errors) * 0.4))), 1)
    coh_5 = round(min(5.0, 2.5 + (0.5 if word_count >= 50 else 0.0) + (0.5 if len(student_turns_raw) >= 3 else 0.0)), 1)
    pron_5 = round(max(2.0, min(5.0, 4.2 - (len(re.findall(r"\b(euh|uh)\b", full_student_text, re.IGNORECASE)) * 0.15))), 1)

    raw_score = round(min(20.0, max(2.0, task_app_5 + ling_5 + coh_5 + fluency_5)), 1)
    final_score = raw_score
    if insufficient:
        final_score = 0.0

    nclc, cefr = calculate_nclc(final_score) if not insufficient else (0, "Éléments insuffisants / Insufficient evidence")

    # Task Rule Check
    adv_conn_found = sum(1 for c in CONNECTORS_ADVANCED if c in full_student_text.lower())
    rule_check = [
        f"Tours de parole du candidat : {len(student_turns_raw)}",
        f"Mots analysés : {word_count}",
        f"Connecteurs B2+ détectés : {adv_conn_found}",
        f"Erreurs linguistiques confirmées : {len(all_errors)}",
        f"Calcul : {raw_score}/20 → {cefr}"
    ]

    if insufficient:
        fr_summary = "Éléments insuffisants : l'échantillon oral est trop court pour attribuer un niveau NCLC fiable."
        en_summary = "Insufficient evidence: the spoken sample is too short to assign a reliable NCLC level."
    else:
        fr_summary = (
            f"Évaluation de la Tâche {task_number} : Le candidat a produit {word_count} mots sur {len(student_turns_raw)} tour(s) de parole. "
            f"La communication répond aux attentes de la tâche avec {len(all_errors)} erreur(s) linguistique(s) relevée(s). "
            f"Niveau estimé pour cette tâche : {cefr} ({final_score}/20)."
        )
        en_summary = (
            f"Task {task_number} Evaluation: The candidate produced {word_count} words across {len(student_turns_raw)} speaking turn(s). "
            f"Task fulfilment is {'solid' if task_app_5 >= 3.5 else 'developing'} with {len(all_errors)} confirmed grammatical/lexical error(s). "
            f"Estimated task performance: {cefr} (NCLC {nclc}, {final_score}/20)."
        )

    report_payload = {
        "module": "speaking",
        "task_number": task_number,
        "insufficient_evidence": insufficient,
        "raw_score": raw_score,
        "final_score": final_score,
        "cefr_level": cefr,
        "nclc_score": nclc,
        "performance_overview": {
            "Fluency": _rating_label(fluency_5, "fluency"),
            "Coherence": _rating_label(coh_5, "coherence"),
            "Grammar control": _rating_label(ling_5, "grammar"),
            "Vocabulary range": _rating_label(ling_5, "vocab")
        },
        "criteria": [
            {"name": "Task Appropriateness", "score": task_app_5, "max": 5},
            {"name": "Linguistic Mastery", "score": ling_5, "max": 5},
            {"name": "Coherence and Structure", "score": coh_5, "max": 5},
            {"name": "Fluency", "score": fluency_5, "max": 5},
            {"name": "Pronunciation", "score": pron_5, "max": 5}
        ],
        "task_rule_check": rule_check,
        "turns": turn_cards,
        "conversation_table": conversation_table,
        "french_summary": fr_summary,
        "english_summary": en_summary,
        "next_exercise_fr": "Enregistrez à nouveau votre réponse en remplaçant les hésitations (« euh ») par une pause silencieuse brève et en ajoutant deux exemples concrets.",
        "next_exercise_en": "Re-record your response replacing verbal fillers ('euh') with a brief silent pause and adding two concrete examples."
    }

    improved_text = " ".join(tc["corrected_text"] for tc in turn_cards) if turn_cards else ""

    return {
        "score_out_of_20": final_score,
        "cefr_level": cefr,
        "nclc_score": nclc,
        "pronunciation_score": round(pron_5 * 4, 1),
        "grammar_score": round(ling_5 * 4, 1),
        "vocabulary_score": round(ling_5 * 4, 1),
        "fluency_score": round(fluency_5 * 4, 1),
        "feedback_summary": f"{fr_summary}\n\n{en_summary}",
        "detailed_mistakes": all_errors,
        "improved_version": improved_text or "Pratiquez la fluidité sans pauses prolongées.",
        "report_json": report_payload
    }
