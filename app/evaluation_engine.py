import os
import re
import json
import html
import difflib
import requests
from typing import Dict, Any, List, Tuple

CONNECTORS_BASIC = [
    "d'abord", "ensuite", "puis", "enfin", "donc", "mais", "parce que", "aussi", "et", "ou", "alors"
]

CONNECTORS_ADVANCED = [
    "tout d'abord", "premièrement", "deuxièmement", "de plus", "en outre", "d'ailleurs", "par ailleurs",
    "cependant", "néanmoins", "toutefois", "en revanche", "par conséquent", "ainsi",
    "c'est pourquoi", "en effet", "à mon avis", "selon moi", "d'après moi", "en ce qui me concerne",
    "afin de", "pour conclure", "en conclusion", "bien que", "malgré", "tandis que", "quant à"
]

ENGLISH_INTRUSION_WORDS = [
    "the", "and", "because", "actually", "really", "very", "good", "bad", "my", "is", "are",
    "work", "job", "office", "family", "hobbies", "future", "please", "sorry", "thank", "yes", "no"
]

# Pattern: (regex, category, correction, explanation_fr, explanation_en)
COMMON_FRENCH_ERROR_RULES: List[Tuple[str, str, str, str, str]] = [
    # Mixed time expressions ("il y a trois ans depuis je vis...")
    (r"\bil y a\s+(\d+|un|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|quelques)\s+(ans?|mois)\s+depuis(?:\s+que)?\s+", "grammaire", r"Cela fait \1 \2 que ",
     "Ne combinez jamais « il y a » et « depuis ». Utilisez « Cela fait [durée] que [verbe au présent] » ou « [verbe] depuis [durée] ».",
     "Never mix 'il y a' and 'depuis'. Use 'Cela fait ... ans que ...' or 'je vis ... depuis ... ans'."),
    (r"\bdepuis\s+(\d+|un|deux|trois|quatre|cinq|six|sept|huit|neuf|dix)\s+(ans?|mois)\s+il y a\b", "grammaire", r"depuis \1 \2",
     "N'ajoutez pas « il y a » avec « depuis » pour exprimer une durée qui continue.",
     "Do not combine 'depuis' with 'il y a' for an ongoing duration."),
    (r"\bje suis habiter\b", "grammaire", "j'habite",
     "Ne pas utiliser l'auxiliaire « être » avec un verbe au présent.",
     "Do not use the auxiliary 'être' with a present-tense verb."),
    (r"\bje suis vivre\b", "grammaire", "je vis",
     "Utilisez directement le présent « je vis » sans l'auxiliaire « être ».",
     "Use the present tense 'je vis' directly without 'être'."),
    (r"\bje suis travailler\b", "grammaire", "je travaille",
     "Ne pas utiliser « être » devant un verbe à l'infinitif au présent.",
     "Do not place 'être' before an infinitive to express present tense."),
    (r"\bje aime\b", "grammaire", "j'aime",
     "Élision obligatoire devant une voyelle : « j'aime ».",
     "Mandatory elision before a vowel: 'j'aime'."),
    (r"\bje habite\b", "grammaire", "j'habite",
     "Élision obligatoire devant un h muet : « j'habite ».",
     "Mandatory elision before silent h: 'j'habite'."),
    (r"\bde utiliser\b", "grammaire", "d'utiliser",
     "Élision obligatoire de « de » devant une voyelle : « d'utiliser ».",
     "Mandatory elision of 'de' before a vowel: 'd'utiliser'."),
    (r"\bde apprendre\b", "grammaire", "d'apprendre",
     "Élision obligatoire de « de » devant une voyelle : « d'apprendre ».",
     "Mandatory elision of 'de' before a vowel: 'd'apprendre'."),
    (r"\bde étudier\b", "grammaire", "d'étudier",
     "Élision obligatoire de « de » devant une voyelle : « d'étudier ».",
     "Mandatory elision of 'de' before a vowel: 'd'étudier'."),
    (r"\bque internet\b", "grammaire", "qu'internet",
     "Élision obligatoire de « que » devant la voyelle « i » : « qu'internet ».",
     "Mandatory elision of 'que' before a vowel: 'qu'internet'."),
    (r"\bque (il|elle|on|ils|elles)\b", "grammaire", r"qu'\1",
     "Élision obligatoire de « que » devant « il / elle / on ».",
     "Mandatory elision of 'que' before 'il/elle/on': use 'qu'il' / 'qu'elle' / 'qu'on'."),
    (r"\bsi il\b", "grammaire", "s'il",
     "Élision obligatoire : « si + il » devient « s'il ».",
     "Mandatory elision: 'si + il' becomes 's'il'."),
    (r"\bprocessus de travailler\b", "vocabulaire", "processus de travail",
     "Utilisez le nom « travail » plutôt que l'infinitif « travailler » après « processus de ».",
     "Use the noun 'travail' rather than the infinitive 'travailler' after 'processus de'."),
    (r"\bfaciliter des processus\b", "grammaire", "faciliter les processus",
     "Ici, on parle des processus en général : utilisez l'article défini « les processus ».",
     "Use the definite article 'les' for general processes: 'faciliter les processus'."),
    (r"\bmon nom est\b", "vocabulaire", "je m'appelle",
     "En français naturel, on dit « je m'appelle » plutôt que « mon nom est ».",
     "In natural French, say 'je m'appelle' rather than translating 'my name is'."),
    (r"\bj'ai habité\b(?=.*(?:actuellement|maintenant|en ce moment))", "grammaire", "j'habite",
     "Utilisez le présent pour une situation actuelle.",
     "Use the present tense for a current living situation."),
    (r"\b(?:à|en)\s+Canada\b", "grammaire", "au Canada",
     "« Canada » est un pays masculin : on utilise la préposition « au Canada ».",
     "'Canada' is a masculine country: use 'au Canada'."),
    (r"\b(?:en|dans)\s+(?:Montréal|Toronto|Vancouver|Québec|Ottawa|Brampton|Timmins)\b", "grammaire", "à (ville)",
     "Devant une ville, on utilise toujours la préposition « à » (à Montréal, à Toronto).",
     "Always use 'à' before city names (à Montréal, à Toronto)."),
    (r"\b(?:à|dans)\s+(?:Inde|France)\b", "grammaire", "en (pays féminin)",
     "Devant un pays féminin (Inde, France), on utilise « en » (en Inde, en France).",
     "Before feminine countries (Inde, France), use 'en' (en Inde, en France)."),
    (r"\bmon travail est beaucoup intéressant\b", "grammaire", "mon travail est très intéressant",
     "« Beaucoup » ne modifie pas directement un adjectif qualificatif ; utilisez « très ».",
     "'Beaucoup' cannot directly modify an adjective; use 'très'."),
    (r"\bbeaucoup\s+(bon|bien|important|importante|difficile|facile|intéressant|intéressante)\b", "grammaire", r"très \1",
     "Utilisez « très » (et non « beaucoup ») devant un adjectif ou adverbe.",
     "Use 'très' (not 'beaucoup') before an adjective or adverb."),
    (r"\bbeaucoup des\b", "grammaire", "beaucoup de",
     "Après l'adverbe de quantité « beaucoup », on utilise « de / d' » (sans « des »).",
     "After 'beaucoup', always use 'de / d'' instead of 'des'."),
    (r"\bles gens pense\b", "grammaire", "les gens pensent",
     "Le sujet « les gens » est toujours pluriel : « les gens pensent ».",
     "'Les gens' is always plural, so conjugate as 'les gens pensent'."),
    (r"\bje cherche pour\b", "grammaire", "je cherche",
     "Le verbe « chercher » est transitif direct (pas besoin de « pour »).",
     "'Chercher' already means 'to look for' — do not add 'pour'."),
    (r"\bécouter à la musique\b", "grammaire", "écouter de la musique",
     "« Écouter » est transitif direct ; dites « écouter de la musique » ou « écouter la musique ».",
     "'Écouter' takes no preposition 'à': say 'écouter de la musique'."),
    (r"\bje visite (mon ami|ma famille|mes parents|mes amis)\b", "vocabulaire", r"je rends visite à \1",
     "Pour une personne, on dit « rendre visite à » (on utilise « visiter » pour un lieu).",
     "Use 'rendre visite à' when visiting people ('visiter' is only for places)."),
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
    (r"\ben transports en commun\b", "vocabulaire", "en transport en commun",
     "L'expression désignant le mode de déplacement s'emploie au singulier : « en transport en commun ».",
     "When referring to the mode of transport, use the singular: 'en transport en commun'."),
    (r"\bla festival\b", "grammaire", "le festival",
     "« Festival » est un nom masculin ; il faut l'article « le ».",
     "'Festival' is masculine, so use the definite article 'le'."),
    (r"\bun atmosphère\b", "grammaire", "une atmosphère",
     "« Atmosphère » est un nom féminin ; on dit « une atmosphère ».",
     "'Atmosphère' is feminine, so use 'une atmosphère'."),
    (r"\bun question\b", "grammaire", "une question",
     "« Question » est un nom féminin : « une question ».",
     "'Question' is feminine: use 'une question'."),
    (r"\bdévelopper des nouvelles compétences\b", "grammaire", "développer de nouvelles compétences",
     "Devant un adjectif précédant un nom pluriel, « des » devient « de ».",
     "Before an adjective + plural noun, 'des' becomes 'de'."),
    (r"\bquel type d'activités sont proposées\b", "grammaire", "quel type d'activités est proposé",
     "Le noyau du sujet « quel type » est singulier.",
     "The head noun 'quel type' is singular."),
    (r"\bsur la place\b", "vocabulaire", "sur place",
     "L'expression correcte pour dire « à cet endroit » est « sur place ».",
     "The idiomatic expression meaning 'on site' is 'sur place'."),
    (r"\bj'ai allé\b", "grammaire", "je suis allé(e)",
     "Le verbe « aller » se conjugue avec l'auxiliaire « être » au passé composé.",
     "The verb 'aller' takes the auxiliary 'être' in the passé composé."),
    (r"\bj'ai venu\b", "grammaire", "je suis venu(e)",
     "Le verbe « venir » se conjugue avec « être » au passé composé.",
     "The verb 'venir' takes 'être' in the passé composé."),
    (r"\brepas faites maison\b", "grammaire", "repas faits maison",
     "Le participe passé s'accorde avec « repas » (masculin pluriel) → « faits ».",
     "The past participle agrees with 'repas' (masculine plural) → 'faits'."),
    (r"\bje visiterai à\b", "grammaire", "je visiterai",
     "Le verbe « visiter » est transitif direct (sans préposition « à »).",
     "The verb 'visiter' is directly transitive (no 'à')."),
    (r"\b(?:j'|j\s+)aime football\b", "grammaire", "j'aime le football",
     "Il manque l'élision et l'article défini « le » devant « football » : « j'aime le football ».",
     "Missing definite article 'le' before 'football' ('j'aime le football')."),
    (r"\b(?:j'|j\s+)aime sport\b", "grammaire", "j'aime le sport",
     "Il manque l'article défini « le » devant « sport » : « j'aime le sport ».",
     "Missing definite article 'le' before 'sport' ('j'aime le sport')."),
    (r"\b(?:j'|j\s+)aime musique\b", "grammaire", "j'aime la musique",
     "Il manque l'article défini « la » devant « musique » : « j'aime la musique ».",
     "Missing definite article 'la' before 'musique' ('j'aime la musique')."),
    (r"\b(?:j'|j\s+)aime lecture\b", "grammaire", "j'aime la lecture",
     "Il manque l'article défini « la » devant « lecture » : « j'aime la lecture ».",
     "Missing definite article 'la' before 'lecture' ('j'aime la lecture')."),
    (r"\b(?:j'|j\s+)ai (\d{1,2})\b(?!\s*ans\b)", "grammaire", r"j'ai \1 ans",
     "Pour indiquer l'âge en français, on ajoute toujours « ans » : « j'ai ... ans ».",
     "When stating age in French, always include 'ans' (e.g., 'j'ai 23 ans')."),
    (r"\bj\s+ai\b", "grammaire", "j'ai",
     "L'élision avec apostrophe est obligatoire : « j'ai ».",
     "Apostrophe elision is required: 'j'ai'."),
    (r"\bj\s+aime\b", "grammaire", "j'aime",
     "L'élision avec apostrophe est obligatoire : « j'aime ».",
     "Apostrophe elision is required: 'j'aime'."),
    (r"\bj\s+habite\b", "grammaire", "j'habite",
     "L'élision avec apostrophe est obligatoire : « j'habite ».",
     "Apostrophe elision is required: 'j'habite'."),
    (r"\bc\s+est\b", "grammaire", "c'est",
     "L'élision avec apostrophe est obligatoire : « c'est ».",
     "Apostrophe elision is required: 'c'est'."),
    (r"\bm\s+appelle\b", "grammaire", "m'appelle",
     "L'élision avec apostrophe est obligatoire : « m'appelle ».",
     "Apostrophe elision is required: 'm'appelle'."),
    (r"\bd\s+accord\b", "grammaire", "d'accord",
     "L'élision avec apostrophe est obligatoire : « d'accord ».",
     "Apostrophe elision is required: 'd'accord'."),
    (r"\bdans transport\b", "grammaire", "dans le transport",
     "Il faut l'article défini « le » : « dans le transport ».",
     "Use the definite article 'le': 'dans le transport'."),
    (r"\bapprendre français\b", "grammaire", "apprendre le français",
     "Il faut l'article défini « le » devant le nom de la langue : « apprendre le français ».",
     "Include the definite article 'le' before the language: 'apprendre le français'."),
    (r"\bde inde\b", "grammaire", "d'Inde",
     "Devant une voyelle, « de » s'élide en « d' » : « d'Inde ».",
     "Before a vowel, 'de' elides to 'd'': 'd'Inde'."),
    (r"\bje suis de (?:l')?inde\b", "vocabulaire", "je viens d'Inde",
     "Pour indiquer l'origine, l'expression naturelle est « je viens d'Inde ».",
     "To state your country of origin, say 'je viens d'Inde'."),
    (r"\bdans mon temps libre\b", "vocabulaire", "pendant mon temps libre",
     "On dit « pendant mon temps libre » (et non « dans »).",
     "Say 'pendant mon temps libre' rather than 'dans mon temps libre'."),
    (r"\bj'ai fini mon étude\b", "grammaire", "j'ai terminé mes études",
     "« Études » s'emploie généralement au pluriel et avec le verbe « terminer ».",
     "'Études' is normally plural and pairs better with 'terminer'."),
    (r"\bje veux\b", "vocabulaire", "je souhaite / j'aimerais",
     "Dans un entretien formel, « je souhaite » ou « j'aimerais » est plus poli que « je veux ».",
     "In a formal TCF interview, 'je souhaite' or 'j'aimerais' is more polite than 'je veux'."),
    (r"\bje suis bon\b", "vocabulaire", "je vais bien",
     "Pour répondre à « comment allez-vous ? », on dit « je vais bien » (et non « je suis bon »).",
     "To say you are doing well, say 'je vais bien' rather than 'je suis bon'."),
    (r"\b(?:euh|uh|um)[,\s]+(?:euh|uh|um)\b", "grammaire", "",
     "Les hésitations répétées (« euh ») perturbent la fluidité du discours.",
     "Repeated hesitation fillers ('euh') disrupt spoken fluency."),
    (r"\bvingt-seize\b", "vocabulaire", "seize / vingt-six",
     "Le nombre « vingt-seize » n'existe pas en français : dites « seize » (16) ou « vingt-six » (26).",
     "'Vingt-seize' does not exist in French: say 'seize' (16) or 'vingt-six' (26)."),
    (r"\bchoisi ce domaine actuellement\b", "vocabulaire", "choisi ce domaine",
     "Évitez « actuellement » après un choix passé (« j'ai choisi ce domaine ») sauf pour opposer deux périodes.",
     "Avoid 'actuellement' (currently) right after past 'j'ai choisi ce domaine' unless contrasting past vs. present."),
    (r"\bmon objectif était d'", "grammaire", "mon objectif est d'",
     "Si votre objectif professionnel est toujours valable aujourd'hui, utilisez le présent : « mon objectif est d'... ».",
     "When describing a goal you still hold today, use present tense: 'mon objectif est d'...'.") ,
    (r"\bmon objectif était de\b", "grammaire", "mon objectif est de",
     "Si votre objectif professionnel est toujours valable aujourd'hui, utilisez le présent : « mon objectif est de... ».",
     "When describing a goal you still hold today, use present tense: 'mon objectif est de...'."),
    (r"\bstable et durable\b", "vocabulaire", "stable et pérenne",
     "Pour un registre B2–C1 naturel sur le plan professionnel, « stable et pérenne » est plus idiomatique que « stable et durable ».",
     "For natural B2–C1 French when discussing career goals, 'stable et pérenne' is much more idiomatic than 'stable et durable'."),
    (r"\bje parlé\b", "grammaire", "j'ai parlé",
     "Le passé composé exige l'auxiliaire « avoir » : « j'ai parlé ».",
     "Passé composé requires the auxiliary verb 'ai': 'j'ai parlé'."),
]


def calculate_nclc(score_out_of_20: float) -> Tuple[int, str]:
    """Strict Official TCF Canada / NCLC Equivalence Chart aligned with FEI & Aims benchmark."""
    if score_out_of_20 < 4.0:
        return (2, "A1")
    elif score_out_of_20 < 6.0:
        return (4, "A2")
    elif score_out_of_20 < 8.0:
        return (5, "B1")
    elif score_out_of_20 < 10.0:
        return (6, "B1+")
    elif score_out_of_20 < 12.0:
        return (7, "B2")
    elif score_out_of_20 < 15.0:
        return (8, "B2+")
    elif score_out_of_20 < 18.0:
        return (9, "C1")
    else:
        return (10, "C2")


def _compute_word_diff_html(orig: str, corr: str) -> Tuple[str, str]:
    """Produces inline red/green HTML highlights comparing original vs corrected French word-by-word."""
    orig_tokens = re.findall(r"[^\s.,!?;:]+|[.,!?;:]", orig.strip())
    corr_tokens = re.findall(r"[^\s.,!?;:]+|[.,!?;:]", corr.strip())
    if not orig_tokens:
        return (html.escape(orig), html.escape(corr))

    matcher = difflib.SequenceMatcher(None, [t.lower() for t in orig_tokens], [t.lower() for t in corr_tokens])
    orig_parts: List[str] = []
    corr_parts: List[str] = []

    def _join_tokens(parts: List[str]) -> str:
        out = ""
        for p in parts:
            if p in {".", ",", "!", "?", ";", ":"} or p.startswith('<span') and any(p.endswith(f'>{ch}</span>') for ch in [".", ",", "!", "?"]):
                out += p
            elif not out:
                out = p
            else:
                out += " " + p
        return out

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for t in orig_tokens[i1:i2]:
                orig_parts.append(html.escape(t))
            for t in corr_tokens[j1:j2]:
                corr_parts.append(html.escape(t))
        elif tag in ("replace", "delete"):
            chunk_o_list = [t for t in orig_tokens[i1:i2] if t not in {".", ",", "!", "?", ";", ":"}]
            if chunk_o_list:
                orig_parts.append(
                    f'<span class="bg-red-200/80 text-red-900 px-1 rounded font-semibold">{html.escape(" ".join(chunk_o_list))}</span>'
                )
            if tag == "replace":
                chunk_c = " ".join(corr_tokens[j1:j2])
                if chunk_c:
                    corr_parts.append(
                        f'<span class="bg-emerald-200/80 text-emerald-900 px-1 rounded font-semibold">{html.escape(chunk_c)}</span>'
                    )
        elif tag == "insert":
            pure_words = [t for t in corr_tokens[j1:j2] if t not in {".", ",", "!", "?", ";", ":"}]
            if pure_words:
                corr_parts.append(
                    f'<span class="bg-emerald-200/80 text-emerald-900 px-1 rounded font-semibold">{html.escape(" ".join(pure_words))}</span>'
                )
            else:
                for p in corr_tokens[j1:j2]:
                    corr_parts.append(html.escape(p))

    return (_join_tokens(orig_parts), _join_tokens(corr_parts))


def _build_b2_c1_upgrade(corrected_str: str) -> str:
    """Produces a natural B2-C1 stylistic upgrade preserving the candidate's original meaning."""
    s = (corrected_str or "").strip()
    if not s:
        return ""
    up = s
    # Natural lexical & connector upgrades for B2-C1 register
    upgrades = [
        (r"\bj'habite au Canada\b", "je réside actuellement au Canada"),
        (r"\bje vis au Canada\b", "je réside au Canada"),
        (r"\bj'habite\b", "je réside"),
        (r"\bj'aime le football\b", "je me passionne notamment pour le football"),
        (r"\bj'aime le sport\b", "je pratique régulièrement des activités sportives"),
        (r"\bj'aime la musique\b", "j'apprécie particulièrement la musique"),
        (r"\bj'aime\b", "j'apprécie particulièrement"),
        (r"\bje travaille\b", "j'exerce une activité professionnelle"),
        (r"\bpour améliorer mon français\b", "afin de perfectionner ma maîtrise du français"),
        (r"\bpour apprendre\b", "afin d'acquérir"),
        (r"\bparce que\b", "étant donné que"),
        (r"\bmais\b", "toutefois,"),
        (r"\bje pense que\b", "à mon avis, il est indéniable que"),
        (r"\bc'est très important\b", "cela revêt une importance capitale"),
        (r"\bc'est très bien\b", "cela constitue un véritable atout"),
        (r"\bbeaucoup de\b", "de nombreux"),
        (r"\bil y a beaucoup de\b", "on constate la présence de nombreux"),
    ]
    for pat, rep in upgrades:
        up = re.sub(pat, rep, up, count=1, flags=re.IGNORECASE)

    # Prepend a natural B2 discourse connector if sentence doesn't start with one
    lower_up = up.lower()
    if not any(lower_up.startswith(c) for c in ["en effet", "à mon avis", "tout d'abord", "bonjour", "salut", "cela fait", "actuellement", "permettez"]):
        up = "En effet, " + up[0].lower() + up[1:]
    elif lower_up.startswith("bonjour,"):
        up = re.sub(r"^Bonjour,\s*", "Bonjour ! Permettez-moi de me présenter : ", up)

    up = up[0].upper() + up[1:] if len(up) > 1 else up.upper()
    if up[-1] not in ".!?":
        up += "."
    return up


def _build_pronunciation_and_vocab_coaching(text: str) -> Tuple[str, str]:
    """Generates targeted French pronunciation/liaison feedback and vocabulary enhancement tips."""
    lower = (text or "").lower()
    pron_tips = []
    vocab_tips = []

    if re.search(r"\b(deux|trois|six|dix|les|des|ces|mes|nos|vos|très)\s+[aeiouhéèêàâîôùy]", lower):
        pron_tips.append("Required liaison (/z/): link final '-s' or '-x' smoothly into the next vowel (e.g., 'trois ans' → [tʁwa.zɑ̃], 'très important' → [tʁɛ.zɛ̃.pɔʁ.tɑ̃]).")
    if re.search(r"\b(canada|ans|maintenant|pendant|français|important|temps)\b", lower):
        pron_tips.append("Nasal vowels (/ɑ̃/, /ɛ̃/): keep airflow resonant through mouth and nose without pronouncing a hard trailing 'n'.")
    if re.search(r"\b(aujourd'hui|je|veux|étudie|habite|travaille)\b", lower):
        pron_tips.append("Articulate muted endings cleanly ('-e' silent in 'habite', 'travaille') and keep 'u' [y] rounded.")
    if not pron_tips:
        pron_tips.append("Keep even syllable timing (French stress falls gently on the last syllable of each phrase) and smooth vowel-to-vowel liaisons.")

    if "j'habite" in lower or "je vis" in lower:
        vocab_tips.append("'je vis / j'habite' → B2: 'je réside / je suis installé(e)'")
    if "beaucoup" in lower or "très" in lower:
        vocab_tips.append("'beaucoup / très' → B2: 'considérablement / particulièrement / de nombreux'")
    if "je pense" in lower or "parce que" in lower:
        vocab_tips.append("'je pense / parce que' → B2: 'à mon avis / étant donné que / c'est la raison pour laquelle'")
    if not vocab_tips:
        vocab_tips.append("Enrich your response using B2 connectors such as 'd'une part / d'autre part', 'cependant', 'par conséquent', and 'afin de'.")

    return (" ".join(pron_tips[:2]), " • ".join(vocab_tips[:2]))


def _fetch_languagetool_french_matches(text: str, reserved_spans: List[Tuple[int, int]]) -> List[Tuple[int, int, str, str, str, str]]:
    """
    Calls LanguageTool's free public French NLP API (zero API key required) to detect genuine
    conjugation, gender/plural agreement, preposition, and spelling mistakes beyond static regexes.
    Returns list of (start, end, orig, corr, category, msg_fr). Silently returns [] on network/rate-limit failure.
    """
    if not text or len(text.strip()) < 6:
        return []
    try:
        resp = requests.post(
            "https://api.languagetool.org/v2/check",
            data={
                "language": "fr",
                "text": text,
                "disabledCategories": "TYPOGRAPHY,PUNCTUATION",
                "disabledRules": "FRENCH_WHITESPACE,WHITESPACE_RULE,UPPERCASE_SENTENCE_START,POINT_FINAL,APOS_TYP,HUNSPELL_RULE",
            },
            timeout=4,
        )
        if resp.status_code != 200:
            return []
        results = []
        for m in resp.json().get("matches", []):
            offset = m.get("offset")
            length = m.get("length")
            repls = m.get("replacements") or []
            if offset is None or not length or not repls:
                continue
            start, end = int(offset), int(offset) + int(length)
            if start < 0 or end > len(text):
                continue
            if any(not (end <= rs or start >= re_) for rs, re_ in reserved_spans):
                continue
            orig = text[start:end]
            corr = (repls[0].get("value") or "").strip()
            if not corr or orig.lower() == corr.lower():
                continue
            # Ignore punctuation-only or casing-only tweaks on speech transcripts
            if re.sub(r"[\s.,!?;:'\"-]", "", orig.lower()) == re.sub(r"[\s.,!?;:'\"-]", "", corr.lower()):
                continue
            cat_id = (m.get("rule", {}).get("category", {}).get("id") or "").upper()
            category = "vocabulaire" if "SEMANTICS" in cat_id or "TYPO" in cat_id else "grammaire"
            msg_fr = (m.get("message") or "").strip()
            results.append((start, end, orig, corr, category, msg_fr))
            reserved_spans.append((start, end))
            if len(results) >= 6:
                break
        return results
    except Exception:
        return []


def _analyze_turn_coaching(text: str) -> Dict[str, Any]:
    """
    Full coaching analysis for a turn or essay. Uses OpenAI GPT-4o, Google Gemini, or Groq Llama
    if configured, otherwise uses curated TCF rules + live LanguageTool French NLP + difflib highlights + B2-C1 upgrade.
    Never invents fake errors.
    """
    # Try LLM deep coaching first if API key is configured
    llm_res = _try_llm_turn_coaching(text)
    if llm_res:
        return llm_res

    errors: List[Dict[str, str]] = []
    matches_to_highlight: List[Tuple[int, int, str, str]] = []

    for pattern, category, correction, exp_fr, exp_en in COMMON_FRENCH_ERROR_RULES:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            orig = m.group(0)
            if any(not (m.end() <= s or m.start() >= e) for s, e, _, _ in matches_to_highlight):
                continue
            resolved_corr = m.expand(correction) if ("\\" in correction) else correction
            matches_to_highlight.append((m.start(), m.end(), orig, resolved_corr))
            errors.append({
                "category": category,
                "original": orig,
                "correction": resolved_corr if resolved_corr else "(à supprimer / remove)",
                "explanation": f"{exp_en} ({exp_fr})",
                "explanation_fr": exp_fr,
                "explanation_en": exp_en,
                "rule": category.capitalize()
            })

    # Detect non-French / English words mixed into candidate's French
    for eng in ENGLISH_INTRUSION_WORDS:
        for m in re.finditer(rf"\b{eng}\b", text, re.IGNORECASE):
            if any(not (m.end() <= s or m.start() >= e) for s, e, _, _ in matches_to_highlight):
                continue
            orig = m.group(0)
            matches_to_highlight.append((m.start(), m.end(), orig, "(en français)"))
            errors.append({
                "category": "vocabulaire",
                "original": orig,
                "correction": "(use French / en français)",
                "explanation": f"English word '{orig}' used in a French exam. — Mot anglais « {orig} » utilisé en français.",
                "explanation_fr": f"Mot anglais « {orig} » utilisé dans une épreuve de français.",
                "explanation_en": f"English word '{orig}' used in a French exam.",
                "rule": "Vocabulaire"
            })

    # Zero-key French NLP pass via LanguageTool for agreement, conjugation, gender, and accents
    reserved_spans = [(s, e) for s, e, _, _ in matches_to_highlight]
    for start, end, orig, corr, lt_cat, msg_fr in _fetch_languagetool_french_matches(text, reserved_spans):
        matches_to_highlight.append((start, end, orig, corr))
        errors.append({
            "category": lt_cat,
            "original": orig,
            "correction": corr,
            "explanation": f"{msg_fr} (Suggested: '{corr}')" if msg_fr else f"Use '{corr}' instead of '{orig}'.",
            "explanation_fr": msg_fr or f"Remplacez « {orig} » par « {corr} ».",
            "explanation_en": f"Use '{corr}' instead of '{orig}'. ({msg_fr})" if msg_fr else f"Use '{corr}' instead of '{orig}'.",
            "rule": lt_cat.capitalize()
        })

    matches_to_highlight.sort(key=lambda x: x[0])

    corr_text_parts = []
    last_idx = 0
    for start, end, orig, corr in matches_to_highlight:
        corr_text_parts.append(text[last_idx:start])
        if corr and not corr.startswith("("):
            corr_text_parts.append(corr)
        elif corr.startswith("("):
            corr_text_parts.append(orig)
        last_idx = end
    corr_text_parts.append(text[last_idx:])

    raw_corrected = "".join(corr_text_parts).strip()
    polished = _polish_french_text(raw_corrected)

    # Use precise word-level diff highlights so red & green highlight the exact changed words!
    if errors:
        orig_html_str, corr_html_str = _compute_word_diff_html(text.strip(), polished)
    else:
        orig_html_str = html.escape(text.strip())
        corr_html_str = html.escape(polished)

    pron_tip, vocab_tip = _build_pronunciation_and_vocab_coaching(polished)

    return {
        "errors": errors,
        "corrected_text": polished,
        "orig_html": orig_html_str,
        "corr_html": corr_html_str,
        "upgraded_b2_c1": _build_b2_c1_upgrade(polished),
        "pronunciation_tip": pron_tip,
        "vocabulary_upgrade": vocab_tip,
    }


def _analyze_text_errors(text: str) -> Tuple[List[Dict[str, str]], str, str, str]:
    """Backwards-compatible wrapper returning (errors, corrected_text, orig_html, corr_html)."""
    res = _analyze_turn_coaching(text)
    return (res["errors"], res["corrected_text"], res["orig_html"], res["corr_html"])


def _polish_french_text(txt: str) -> str:
    """Restores proper French capitalization, punctuation, and missing age units in raw STT output."""
    if not txt:
        return txt
    s = re.sub(r"\s+", " ", txt).strip()
    # Fix missing 'ans' after age: "j'ai 23" -> "j'ai 23 ans"
    s = re.sub(r"\b(j'ai\s+\d{1,2})\b(?!\s*ans\b)", r"\1 ans", s, flags=re.IGNORECASE)
    # Add comma after greetings
    s = re.sub(r"^(bonjour|salut|bonsoir|d'accord|oui|non|merci)\b(?!\s*[,!.?])", lambda m: m.group(1).capitalize() + ",", s, flags=re.IGNORECASE)
    # Break run-on speech clauses before independent sentence starters (unless preceded by conjunction or punctuation)
    s = re.sub(
        r"(\b(?:et|mais|ou|car|donc|que|puisque)\b|[.!?,])?\s+(?=(?:je m'appelle|j'habite|je viens|je travaille|j'étudie|pendant mon temps|concernant|aujourd'hui|pour l'avenir)\b)",
        lambda m: m.group(0) if m.group(1) else ". ",
        s,
        flags=re.IGNORECASE,
    )
    # Capitalize start and after periods
    s = s[0].upper() + s[1:] if len(s) > 1 else s.upper()
    s = re.sub(r"([.!?]\s+)([a-zà-ÿ])", lambda m: m.group(1) + m.group(2).upper(), s)
    if s[-1] not in ".!?":
        s += "."
    return s


def _try_llm_turn_coaching(text: str):
    """Uses OpenAI GPT-4o, Google Gemini, or Groq Llama (if configured in DB/env) for genuine strict French coaching."""
    try:
        from app.database import get_db
        conn = get_db()
        rows = conn.execute("SELECT key, value FROM settings WHERE key IN ('openai_api_key', 'gemini_api_key', 'groq_api_key')").fetchall()
        conn.close()
        kv = {r["key"]: (r["value"] or "").strip() for r in rows}
        openai_key = kv.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "").strip()
        gemini_key = kv.get("gemini_api_key") or os.getenv("GEMINI_API_KEY", "").strip()
        groq_key = kv.get("groq_api_key") or os.getenv("GROQ_API_KEY", "").strip()

        if len(openai_key) < 20 and len(gemini_key) < 15 and len(groq_key) < 20:
            return None

        prompt = (
            "Act as a strict, accurate French speaking coach and TCF Canada examiner.\n"
            f"Analyze this candidate French response: \"{text}\"\n\n"
            "Rules:\n"
            "- Never invent mistakes! Only report genuine grammar, pronunciation/liaison, vocabulary, or sentence structure mistakes. If the French is grammatically valid, return an empty errors array [].\n"
            "- Keep explanations brief and clear in English (plus French summary).\n"
            "- Provide 'corrected_text': minimal natural French correction preserving original meaning.\n"
            "- Provide 'upgraded_b2_c1': an upgraded B2-C1 version using natural vocabulary, advanced grammar, and connectors.\n"
            "- Provide 'pronunciation_tip': specific pronunciation/liaison/nasal guidance based on these words.\n"
            "- Provide 'vocabulary_upgrade': 1-2 higher-level vocabulary suggestions.\n\n"
            "Return ONLY valid JSON with keys:\n"
            "{\n"
            '  "corrected_text": "...",\n'
            '  "upgraded_b2_c1": "...",\n'
            '  "pronunciation_tip": "...",\n'
            '  "vocabulary_upgrade": "...",\n'
            '  "errors": [{"category": "grammaire|prononciation|vocabulaire|syntaxe", "original": "exact wrong words", "correction": "correct words", "explanation_en": "brief English explanation", "explanation_fr": "brève explication"}]\n'
            "}"
        )

        raw_content = None
        for api_url, key, model in [
            ("https://api.openai.com/v1/chat/completions", openai_key, "gpt-4o"),
            ("https://api.groq.com/openai/v1/chat/completions", groq_key, "llama-3.3-70b-versatile"),
        ]:
            if len(key) < 20 or raw_content:
                continue
            resp = requests.post(
                api_url,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.15, "max_tokens": 700},
                timeout=14
            )
            if resp.status_code == 200:
                raw_content = resp.json()["choices"][0]["message"]["content"].strip()

        if not raw_content and len(gemini_key) >= 15:
            resp = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}",
                headers={"Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.15, "maxOutputTokens": 700}},
                timeout=14
            )
            if resp.status_code == 200:
                raw_content = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

        if not raw_content:
            return None

        raw_content = re.sub(r"^```json\s*|\s*```$", "", raw_content).strip()
        parsed = json.loads(raw_content)
        corr_txt = (parsed.get("corrected_text") or text).strip()
        errs = []
        for e in parsed.get("errors", []):
            orig_p = e.get("original", "")
            corr_p = e.get("correction", "")
            exp_en = e.get("explanation_en", "")
            exp_fr = e.get("explanation_fr", "")
            errs.append({
                "category": e.get("category", "grammaire"),
                "original": orig_p,
                "correction": corr_p,
                "explanation": f"{exp_en} ({exp_fr})" if (exp_en and exp_fr) else (exp_en or exp_fr),
                "explanation_fr": exp_fr,
                "explanation_en": exp_en,
                "rule": (e.get("category") or "grammaire").capitalize()
            })

        orig_h, corr_h = _compute_word_diff_html(text.strip(), corr_txt) if errs else (html.escape(text.strip()), html.escape(corr_txt))
        p_fallback, v_fallback = _build_pronunciation_and_vocab_coaching(corr_txt)
        return {
            "errors": errs,
            "corrected_text": corr_txt,
            "orig_html": orig_h,
            "corr_html": corr_h,
            "upgraded_b2_c1": (parsed.get("upgraded_b2_c1") or _build_b2_c1_upgrade(corr_txt)).strip(),
            "pronunciation_tip": (parsed.get("pronunciation_tip") or p_fallback).strip(),
            "vocabulary_upgrade": (parsed.get("vocabulary_upgrade") or v_fallback).strip(),
        }
    except Exception:
        return None


def _rating_label(score_5: float, kind: str) -> str:
    if kind == "fluency":
        return "fluid" if score_5 >= 3.8 else ("hesitant" if score_5 >= 2.5 else "fragmented")
    if kind == "coherence":
        return "strong" if score_5 >= 3.8 else ("adequate" if score_5 >= 2.5 else "limited")
    if kind == "grammar":
        return "high" if score_5 >= 3.8 else ("moderate" if score_5 >= 2.5 else "limited")
    return "rich" if score_5 >= 3.8 else ("adequate" if score_5 >= 2.5 else "basic")


def _count_b2_markers(text_lower: str) -> int:
    """Counts genuine B2+ linguistic markers (advanced connectors, subjunctive, conditional, relative clauses)."""
    markers = 0
    if any(c in text_lower for c in CONNECTORS_ADVANCED):
        markers += 1
    if re.search(r"\b(cependant|néanmoins|toutefois|en revanche|par conséquent|bien que|malgré)\b", text_lower):
        markers += 1
    if re.search(r"\b(soit|fasse|puisse|faille|aille|sache)\b", text_lower):
        markers += 1
    if re.search(r"\b(j'aimerais|je voudrais|je souhaiterais|il faudrait|ce serait|pourrait|devrait)\b", text_lower):
        markers += 1
    if re.search(r"\b(dont|lequel|laquelle|lesquels|afin de|pour que)\b", text_lower):
        markers += 1
    if re.search(r"\b(par exemple|à titre d'exemple|notamment)\b", text_lower):
        markers += 1
    return markers


def evaluate_writing_submission(
    text: str,
    task_number: int,
    min_words: int,
    max_words: int,
    scenario: str = ""
) -> Dict[str, Any]:
    """Strict TCF Canada Expression Écrite grading."""
    words = [w for w in re.findall(r"\b[\w'’À-ÿ\-]+\b", text.strip())]
    word_count = len(words)
    sentences = [s for s in re.split(r"[.!?]+", text.strip()) if s.strip()]
    sentence_count = len(sentences)
    text_lower = text.lower()
    insufficient = word_count < 18

    basic_conn_count = sum(1 for c in CONNECTORS_BASIC if re.search(rf"\b{re.escape(c)}\b", text_lower))
    adv_conn_count = sum(1 for c in CONNECTORS_ADVANCED if c in text_lower)
    complex_structures = len(re.findall(r"\b(qui|que|dont|où|afin de|bien que|si\s+\w+|parce que|lorsque)\b", text_lower))
    b2_markers = _count_b2_markers(text_lower)

    unique_words = set(w.lower() for w in words)
    long_words = [w for w in unique_words if len(w) >= 7]
    lexical_ratio = len(unique_words) / max(1, word_count)

    coaching = _analyze_turn_coaching(text)
    errors = coaching["errors"]
    corrected_text = coaching["corrected_text"]
    orig_html = coaching["orig_html"]
    corr_html = coaching["corr_html"]

    # 1. Task Appropriateness (/5) — strict word-length gate
    if insufficient:
        task_app = 0.5
    elif min_words > 0 and word_count < min_words:
        ratio = word_count / min_words
        task_app = round(max(1.0, min(3.0, ratio * 3.0)), 1)
    elif max_words > 0 and word_count > (max_words + 25):
        task_app = 3.2
    else:
        task_app = 4.2 if sentence_count >= 5 else 3.5

    # 2. Linguistic Mastery (/5) — earned from A2 baseline (1.5), NOT 4.5 default
    ling_earned = 1.5
    if word_count >= 45:
        ling_earned += 0.5
    if len(long_words) >= 6 and lexical_ratio >= 0.55:
        ling_earned += 0.8
    elif len(long_words) >= 3:
        ling_earned += 0.4
    ling_earned += min(1.4, b2_markers * 0.35)
    ling_earned -= len(errors) * 0.45
    linguistic_mastery = round(max(1.0, min(5.0, ling_earned)), 1)

    # 3. Coherence & Structure (/5) — earned from connectors & paragraphs
    coh_earned = 1.0
    coh_earned += min(1.2, basic_conn_count * 0.3)
    coh_earned += min(1.8, adv_conn_count * 0.6)
    if sentence_count >= 5:
        coh_earned += 0.6
    elif sentence_count >= 3:
        coh_earned += 0.3
    coherence_struct = round(max(1.0, min(5.0, coh_earned)), 1)

    # 4. Written Fluency (/5)
    avg_sent_len = word_count / max(1, sentence_count)
    flu_earned = 1.2
    if avg_sent_len >= 12:
        flu_earned += 1.2
    elif avg_sent_len >= 8:
        flu_earned += 0.7
    flu_earned += min(1.6, complex_structures * 0.4)
    flu_earned -= len(errors) * 0.2
    written_fluency = round(max(1.0, min(5.0, flu_earned)), 1)

    raw_score = round(min(20.0, max(1.0, task_app + linguistic_mastery + coherence_struct + written_fluency)), 1)
    final_score = raw_score

    # Strict Band Caps (matching official TCF / Aims rules)
    cap_reason = "No ceiling applied"
    if insufficient:
        final_score = 0.0
        cap_reason = "Insufficient evidence (< 18 words)"
    elif min_words > 0 and word_count < int(min_words * 0.65):
        final_score = min(final_score, 5.5)
        cap_reason = f"A2 ceiling (<=5.5): word count {word_count} well below minimum {min_words}"
    elif min_words > 0 and word_count < min_words:
        final_score = min(final_score, 7.5)
        cap_reason = f"B1 ceiling (<=7.5): word count {word_count} below minimum {min_words}"
    elif b2_markers < 2:
        final_score = min(final_score, 9.5)
        cap_reason = f"B2 gate ceiling (<=9.5): only {b2_markers}/6 B2+ markers found"
    elif len(errors) >= 5:
        final_score = min(final_score, 10.0)
        cap_reason = f"Error ceiling (<=10.0): {len(errors)} confirmed errors"

    final_score = round(final_score, 1)
    nclc, cefr = calculate_nclc(final_score) if not insufficient else (0, "Éléments insuffisants / Insufficient evidence")

    fr_feedback = (
        f"Éléments insuffisants : seulement {word_count} mot(s) rédigé(s)."
        if insufficient else
        f"Production de {word_count} mots ({sentence_count} phrases). "
        f"{'Longueur conforme.' if word_count >= min_words else f'Longueur insuffisante (min. {min_words} mots).'} "
        f"{len(errors)} erreur(s) relevée(s), {adv_conn_count} connecteur(s) avancé(s). Niveau estimé : {cefr} (NCLC {nclc})."
    )
    en_feedback = (
        f"Insufficient evidence: only {word_count} word(s) written."
        if insufficient else
        f"Assessed at {cefr} (NCLC {nclc}, {final_score}/20) across {word_count} words and {sentence_count} sentences. "
        f"B2 markers found: {b2_markers}/6; confirmed errors: {len(errors)}. {cap_reason}."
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
            "Vocabulary range": _rating_label(linguistic_mastery, "vocab"),
            "Task relevance": "strong" if task_app >= 3.5 else ("adequate" if task_app >= 2.2 else "limited"),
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
            "Complex structures": complex_structures,
            "B2+ markers": f"{b2_markers}/6",
            "Calculation summary": f"Raw {raw_score}/20 → {cap_reason} → Final {final_score}/20"
        },
        "turns": [
            {
                "turn_number": 1,
                "examiner_prompt": scenario or f"Expression Écrite — Tâche {task_number}",
                "original_text": text,
                "highlighted_original_html": orig_html,
                "corrected_text": corrected_text,
                "highlighted_corrected_html": corr_html,
                "upgraded_b2_c1": coaching["upgraded_b2_c1"],
                "vocabulary_upgrade": coaching["vocabulary_upgrade"],
                "grammar_errors": sum(1 for e in errors if e["category"] == "grammaire"),
                "vocab_errors": sum(1 for e in errors if e["category"] in ("lexique", "vocabulaire")),
                "errors": errors
            }
        ],
        "french_summary": fr_feedback,
        "english_summary": en_feedback,
        "next_exercise_fr": "Rédigez une nouvelle version en développant vos phrases (12+ mots/phrase) avec au moins 3 connecteurs avancés.",
        "next_exercise_en": "Rewrite a version developing longer sentences (12+ words/sentence) with at least 3 advanced connectors."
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
    """
    Strict TCF Canada Expression Orale grading.
    Prevents beginners from receiving inflated B2/C1 scores!
    """
    student_turns_raw = [t for t in transcript if t.get("speaker") == "student"]
    full_student_text = " ".join(t.get("text", "") for t in student_turns_raw)
    words = [w for w in re.findall(r"\b[\w'’À-ÿ\-]+\b", full_student_text)]
    word_count = len(words)
    turn_count = len(student_turns_raw)
    avg_words_per_turn = word_count / max(1, turn_count)
    full_lower = full_student_text.lower()
    insufficient = word_count < 12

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
            coaching = _analyze_turn_coaching(txt)
            t_errors = coaching["errors"]
            t_corr_text = coaching["corrected_text"]
            t_orig_html = coaching["orig_html"]
            t_corr_html = coaching["corr_html"]
            all_errors.extend(t_errors)

            g_cnt = sum(1 for e in t_errors if e["category"] == "grammaire")
            v_cnt = sum(1 for e in t_errors if e["category"] in ("lexique", "vocabulaire"))
            filler_cnt = len(re.findall(r"\b(euh|uh|um)\b", txt, re.IGNORECASE))
            t_words = len(re.findall(r"\b[\w'’À-ÿ\-]+\b", txt))
            flu_pct = max(45, min(96, 85 + min(10, t_words // 6) - (filler_cnt * 5)))
            acc_pct = max(40, min(96, 92 - (len(t_errors) * 8)))
            pron_pct = max(55, min(95, 84 - (filler_cnt * 3) - (v_cnt * 4)))

            turn_cards.append({
                "turn_number": turn_idx,
                "examiner_prompt": last_examiner_text,
                "original_text": txt,
                "highlighted_original_html": t_orig_html,
                "corrected_text": t_corr_text,
                "highlighted_corrected_html": t_corr_html,
                "upgraded_b2_c1": coaching["upgraded_b2_c1"],
                "pronunciation_tip": coaching["pronunciation_tip"],
                "vocabulary_upgrade": coaching["vocabulary_upgrade"],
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

    # Strict linguistic indicators
    unique_words = set(w.lower() for w in words)
    long_words = [w for w in unique_words if len(w) >= 7]
    filler_total = len(re.findall(r"\b(euh|uh|um)\b", full_lower))
    basic_conn_found = sum(1 for c in CONNECTORS_BASIC if re.search(rf"\b{re.escape(c)}\b", full_lower))
    adv_conn_found = sum(1 for c in CONNECTORS_ADVANCED if c in full_lower)
    b2_markers = _count_b2_markers(full_lower)

    # Task 2 question count
    question_count = 0
    if task_number == 2:
        for t in student_turns_raw:
            txt_l = t.get("text", "").lower()
            if "?" in txt_l or re.search(r"\b(est-ce que|quel|quelle|quels|combien|quand|comment|où|pourquoi|pouvez-vous|peux-tu|avez-vous|y a-t-il)\b", txt_l):
                question_count += 1

    # 1. Task Appropriateness (/5) — earned by volume & task fulfilment
    if insufficient:
        task_app_5 = 0.5
    elif task_number == 2:
        task_app_5 = 4.2 if question_count >= 8 else (3.5 if question_count >= 6 else (2.5 if question_count >= 3 else 1.5))
    else:
        if word_count >= 130 and turn_count >= 3:
            task_app_5 = 4.2
        elif (word_count >= 60 and b2_markers >= 3) or (word_count >= 80 and turn_count >= 2):
            task_app_5 = 3.5
        elif word_count >= 40:
            task_app_5 = 2.2
        else:
            task_app_5 = 1.5

    # 2. Linguistic Mastery (/5) — earned strictly from vocabulary & B2 grammar, NOT 4.5 default!
    ling_earned = 1.2
    if word_count >= 50:
        ling_earned += 0.5
    if len(long_words) >= 8:
        ling_earned += 1.0
    elif len(long_words) >= 4:
        ling_earned += 0.5
    ling_earned += min(1.5, b2_markers * 0.35)
    ling_earned -= len(all_errors) * 0.45
    ling_5 = round(max(1.0, min(5.0, ling_earned)), 1)

    # 3. Coherence & Structure (/5)
    coh_earned = 1.0
    coh_earned += min(1.0, basic_conn_found * 0.25)
    coh_earned += min(1.6, adv_conn_found * 0.55)
    if avg_words_per_turn >= 25:
        coh_earned += 0.8
    elif avg_words_per_turn >= 14:
        coh_earned += 0.4
    coh_5 = round(max(1.0, min(5.0, coh_earned)), 1)

    # 4. Fluency (/5)
    wpm = (word_count / max(1, duration_seconds)) * 60
    flu_earned = 1.2
    if 75 <= wpm <= 145 and word_count >= 70:
        flu_earned += 1.8
    elif 45 <= wpm and word_count >= 45:
        flu_earned += 1.0
    elif word_count >= 25:
        flu_earned += 0.4
    if avg_words_per_turn >= 20:
        flu_earned += 0.8
    flu_earned -= filler_total * 0.2
    fluency_5 = round(max(1.0, min(5.0, flu_earned)), 1)

    # 5. Pronunciation (/5)
    pron_5 = round(max(1.5, min(4.8, 2.2 + (0.8 if word_count >= 60 else 0.0) + (0.8 if fluency_5 >= 3.2 else 0.0) - (filler_total * 0.15))), 1)

    raw_score = round(min(20.0, max(1.0, task_app_5 + ling_5 + coh_5 + fluency_5)), 1)
    final_score = raw_score

    # Strict Beginner / Intermediate / B2-Gate Caps
    cap_reason = "No ceiling applied"
    if insufficient:
        final_score = 0.0
        cap_reason = "Insufficient evidence (< 12 words)"
    elif word_count < 45 or avg_words_per_turn < 10:
        final_score = min(final_score, 5.5)
        cap_reason = f"A2 Beginner ceiling (<=5.5): {word_count} words ({avg_words_per_turn:.0f} words/turn)"
    elif task_number == 2 and question_count < 4:
        final_score = min(final_score, 5.5)
        cap_reason = f"Task 2 A2 ceiling (<=5.5): only {question_count} question(s) asked"
    elif (word_count < 90 and b2_markers < 3) or (task_number == 2 and question_count < 7):
        final_score = min(final_score, 7.5)
        cap_reason = f"B1 ceiling (<=7.5): {word_count} words"
    elif b2_markers < 2:
        final_score = min(final_score, 9.5)
        cap_reason = f"B2 gate ceiling (<=9.5): only {b2_markers}/6 B2+ markers found"
    elif len(all_errors) >= 5:
        final_score = min(final_score, 10.0)
        cap_reason = f"Error ceiling (<=10.0): {len(all_errors)} confirmed errors"

    final_score = round(final_score, 1)
    nclc, cefr = calculate_nclc(final_score) if not insufficient else (0, "Éléments insuffisants / Insufficient evidence")

    rule_check = [
        f"Tours de parole du candidat : {turn_count} ({avg_words_per_turn:.1f} mots/tour)",
        f"Mots analysés : {word_count}",
        f"Marqueurs B2+ détectés : {b2_markers}/6",
        f"Erreurs linguistiques confirmées : {len(all_errors)}",
        f"Calcul : Raw {raw_score}/20 → {cap_reason} → Final {final_score}/20 ({cefr})"
    ]
    if task_number == 2:
        rule_check.insert(1, f"Questions valides comptées (Tâche 2) : {question_count}")

    if insufficient:
        fr_summary = "Éléments insuffisants : l'échantillon oral est trop court pour attribuer un niveau NCLC fiable."
        en_summary = "Insufficient evidence: the spoken sample is too short to assign a reliable NCLC level."
    else:
        fr_summary = (
            f"Évaluation de la Tâche {task_number} : Le candidat a produit {word_count} mots sur {turn_count} tour(s) de parole "
            f"({avg_words_per_turn:.0f} mots/tour). {len(all_errors)} erreur(s) relevée(s), {b2_markers}/6 marqueur(s) B2+. "
            f"Niveau estimé : {cefr} (NCLC {nclc}, {final_score}/20)."
        )
        en_summary = (
            f"Task {task_number} Evaluation: Produced {word_count} words across {turn_count} speaking turn(s) "
            f"({avg_words_per_turn:.0f} words/turn). B2 markers: {b2_markers}/6; confirmed errors: {len(all_errors)}. "
            f"({cap_reason}). Assessed at {cefr} (NCLC {nclc}, {final_score}/20)."
        )

    elision_errs = sum(1 for e in all_errors if "élision" in (e.get("explanation_fr") or "").lower() or "liaison" in (e.get("explanation_fr") or "").lower())
    report_payload = {
        "module": "speaking",
        "task_number": task_number,
        "insufficient_evidence": insufficient,
        "raw_score": raw_score,
        "final_score": final_score,
        "cefr_level": cefr,
        "nclc_score": nclc,
        "performance_overview": {
            "Pronunciation": "strong" if pron_5 >= 3.8 else ("adequate" if pron_5 >= 2.6 else "limited"),
            "Fluency": _rating_label(fluency_5, "fluency"),
            "Intonation": "natural" if filler_total <= 2 and fluency_5 >= 2.8 else "hesitant",
            "Liaisons": "adequate" if elision_errs == 0 else "some errors",
            "Grammar control": _rating_label(ling_5, "grammar"),
            "Vocabulary range": _rating_label(ling_5, "vocab"),
            "Task relevance": "strong" if task_app_5 >= 3.5 else ("adequate" if task_app_5 >= 2.2 else "limited"),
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
        "next_exercise_fr": "Développez chaque réponse en 3 à 4 phrases complètes (qui, pourquoi, exemple concret) en évitant les hésitations « euh ».",
        "next_exercise_en": "Develop each answer into 3–4 full sentences (what, why, concrete example) while avoiding verbal fillers like 'euh'."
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
        "improved_version": improved_text or "Pratiquez la fluidité et développez davantage vos phrases.",
        "report_json": report_payload
    }
