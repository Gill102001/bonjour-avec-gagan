import sqlite3
import json
from datetime import datetime
from app.config import DB_PATH, DEFAULT_EXAMINER_PROMPT

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Settings table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    # Users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        role TEXT NOT NULL DEFAULT 'student', -- 'student' or 'teacher_admin'
        target_nclc INTEGER DEFAULT 7,
        current_level TEXT DEFAULT 'B1',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Topics table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS topics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        module_type TEXT NOT NULL, -- 'speaking' or 'writing'
        task_number INTEGER NOT NULL, -- 1, 2, or 3
        title TEXT NOT NULL,
        week_number INTEGER DEFAULT 1,
        scenario TEXT, -- Context for Task 2 (role-play) or Task 3 (opinion documents)
        document_b TEXT, -- Optional 2nd document for Writing Task 3
        prep_time_seconds INTEGER DEFAULT 0,
        exam_time_seconds INTEGER NOT NULL,
        min_words INTEGER DEFAULT 0,
        max_words INTEGER DEFAULT 0,
        difficulty TEXT DEFAULT 'Intermédiaire (B1-B2)',
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Questions bank table (for speaking task 1 & follow-ups)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic_id INTEGER NOT NULL,
        category TEXT NOT NULL,
        question_french TEXT NOT NULL,
        follow_up_hints TEXT,
        order_num INTEGER DEFAULT 1,
        FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE
    )
    """)

    # Practice / Mock sessions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        mode TEXT NOT NULL DEFAULT 'practice', -- 'practice' or 'mock_exam'
        module_type TEXT NOT NULL, -- 'speaking' or 'writing'
        task_number INTEGER NOT NULL,
        topic_id INTEGER NOT NULL,
        duration_seconds INTEGER DEFAULT 0,
        audio_url TEXT,
        transcript_json TEXT, -- array of {speaker: 'ai'|'student', text: '...', timestamp: 12}
        text_submission TEXT,
        word_count INTEGER DEFAULT 0,
        status TEXT DEFAULT 'completed',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (topic_id) REFERENCES topics (id)
    )
    """)

    # Evaluations table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evaluations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL UNIQUE,
        cefr_level TEXT NOT NULL, -- A1, A2, B1, B2, C1, C2
        nclc_score INTEGER NOT NULL, -- 1 to 10
        score_out_of_20 REAL NOT NULL,
        pronunciation_score REAL DEFAULT 0, -- audio assessment
        grammar_score REAL DEFAULT 0,
        vocabulary_score REAL DEFAULT 0,
        fluency_score REAL DEFAULT 0,
        coherence_score REAL DEFAULT 0,
        feedback_summary TEXT,
        detailed_mistakes_json TEXT, -- array of {original, correction, explanation, rule}
        improved_version TEXT,
        teacher_notes TEXT,
        is_manually_adjusted INTEGER DEFAULT 0,
        report_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE
    )
    """)

    # Safe migration for existing databases
    try:
        cursor.execute("ALTER TABLE evaluations ADD COLUMN report_json TEXT")
    except sqlite3.OperationalError:
        pass

    conn.commit()

    # Pre-seed initial data if not present
    seed_initial_data(conn)
    conn.close()

def seed_initial_data(conn):
    cursor = conn.cursor()

    # 1. Default settings
    cursor.execute("SELECT COUNT(*) FROM settings")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO settings (key, value) VALUES (?, ?)", ("examiner_prompt", DEFAULT_EXAMINER_PROMPT))
        cursor.execute("INSERT INTO settings (key, value) VALUES (?, ?)", ("openai_api_key", ""))
        cursor.execute("INSERT INTO settings (key, value) VALUES (?, ?)", ("azure_speech_key", ""))
        cursor.execute("INSERT INTO settings (key, value) VALUES (?, ?)", ("silence_seconds", "25"))
    else:
        cursor.execute("UPDATE settings SET value = '25' WHERE key = 'silence_seconds' AND value = '15'")
        cursor.execute("UPDATE settings SET value = ? WHERE key = 'examiner_prompt'", (DEFAULT_EXAMINER_PROMPT,))

    # 2. Default users
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        # Teacher Admin
        cursor.execute("""
        INSERT INTO users (name, email, role, target_nclc, current_level)
        VALUES ('Professeur Gagan', 'gagan@bonjouravecgagan.com', 'teacher_admin', 10, 'C2')
        """)
        # Sample Student (Hitesh Sharma from Angrish Français sheet)
        cursor.execute("""
        INSERT INTO users (name, email, role, target_nclc, current_level)
        VALUES ('Hitesh Sharma', 'hitesh.sharma@example.com', 'student', 7, 'B1')
        """)

    # 3. Default Topics
    cursor.execute("SELECT COUNT(*) FROM topics")
    if cursor.fetchone()[0] == 0:
        # --- SPEAKING TASK 1 ---
        cursor.execute("""
        INSERT INTO topics (module_type, task_number, title, week_number, scenario, prep_time_seconds, exam_time_seconds, difficulty, is_active)
        VALUES ('speaking', 1, 'Entretien dirigé (Présentation personnelle & vie quotidienne)', 1, 
        'Entretien personnel avec l''examinateur. Répondez aux questions sur votre identité, votre travail, votre apprentissage du français, votre famille et vos projets.',
        0, 120, 'Niveau Débutant à Avancé (A1-C2)', 1)
        """)
        spk_task1_id = cursor.lastrowid

        # Insert 42 questions from the PDF
        questions_t1 = [
            # 01 IDENTITÉ ET LIEU DE VIE
            ("01 Identité et lieu de vie", "Pouvez-vous vous présenter en quelques phrases ?", "Réponse directe + un détail personnel + un exemple simple."),
            ("01 Identité et lieu de vie", "Comment vous appelez-vous et quel âge avez-vous ?", "Mentionnez votre nom, prénom et âge avec aisance."),
            ("01 Identité et lieu de vie", "D’où êtes-vous originaire ?", "Précisez votre pays et ville d'origine."),
            ("01 Identité et lieu de vie", "Depuis combien de temps vivez-vous au Canada ?", "Indiquez la durée et votre statut actuel."),
            ("01 Identité et lieu de vie", "Pourquoi avez-vous choisi de venir au Canada ?", "Expliquez deux raisons principales (études, carrière, qualité de vie)."),
            ("01 Identité et lieu de vie", "Où habitez-vous actuellement ?", "Décrivez brièvement votre quartier ou province."),
            ("01 Identité et lieu de vie", "Qu’aimez-vous le plus dans votre ville ?", "Donnez un exemple d'activité ou de lieu apprécié."),

            # 02 TRAVAIL OU ÉTUDES
            ("02 Travail ou études", "Que faites-vous dans la vie ?", "Présentez votre profession ou vos études actuelles."),
            ("02 Travail ou études", "Dans quel domaine travaillez-vous ou étudiez-vous ?", "Précisez le secteur d'activité."),
            ("02 Travail ou études", "Pourquoi avez-vous choisi ce métier ou ces études ?", "Partagez votre motivation et vos objectifs."),
            ("02 Travail ou études", "Qu’est-ce qui vous plaît le plus dans votre travail ou vos études ?", "Citez un aspect positif (les collègues, les défis, etc.)."),
            ("02 Travail ou études", "Comment se passe une journée normale pour vous ?", "Utilisez des connecteurs temporels (d'abord, ensuite, enfin)."),
            ("02 Travail ou études", "Quelles qualités sont importantes dans votre domaine ?", "Mentionnez 2 ou 3 compétences clés (patience, rigueur, écoute)."),
            ("02 Travail ou études", "Aimeriez-vous continuer vos études ? Pourquoi ?", "Exprimez une intention future avec justification."),

            # 03 MON APPRENTISSAGE DU FRANÇAIS
            ("03 Mon apprentissage du français", "Pourquoi apprenez-vous le français ?", "Parlez de votre projet TCF Canada et de l'intégration."),
            ("03 Mon apprentissage du français", "Depuis quand étudiez-vous le français ?", "Précisez la date de début et votre régularité."),
            ("03 Mon apprentissage du français", "Comment pratiquez-vous le français chaque jour ?", "Donnez des exemples concrets (podcasts, cours avec Gagan, lecture)."),
            ("03 Mon apprentissage du français", "Qu’est-ce qui est le plus difficile pour vous en français ?", "Soyez honnête (la prononciation, la conjugaison, etc.)."),
            ("03 Mon apprentissage du français", "Préférez-vous apprendre avec des vidéos ou des livres ? Pourquoi ?", "Comparez les deux méthodes et justifiez votre choix."),
            ("03 Mon apprentissage du français", "Avez-vous déjà parlé français au travail ou avec des amis ?", "Racontez une courte anecdote."),
            ("03 Mon apprentissage du français", "Comment le français pourrait-il vous aider à l’avenir ?", "Mentionnez les opportunités professionnelles au Canada."),

            # 04 MA FAMILLE
            ("04 Ma famille", "Combien de personnes y a-t-il dans votre famille ?", "Décrivez brièvement la composition de votre famille."),
            ("04 Ma famille", "Où habitent les membres de votre famille ?", "Précisez les pays ou villes de résidence."),
            ("04 Ma famille", "Êtes-vous proche de votre famille ?", "Décrivez votre relation affective et vos habitudes."),
            ("04 Ma famille", "Comment gardez-vous le contact avec vos proches ?", "Mentionnez les appels vidéo, WhatsApp, visites."),
            ("04 Ma famille", "À quelle fréquence parlez-vous à votre famille ?", "Utilisez des adverbes de fréquence (quotidiennement, chaque semaine)."),
            ("04 Ma famille", "Qu’aimez-vous faire quand vous êtes en famille ?", "Citez des loisirs partagés (repas, promenades)."),
            ("04 Ma famille", "Qui vous soutient le plus dans votre famille ? Pourquoi ?", "Mettez en valeur une personne spécifique."),

            # 05 MES LOISIRS ET MON QUOTIDIEN
            ("05 Mes loisirs et mon quotidien", "Que faites-vous pendant votre temps libre ?", "Parlez de vos passions et activités relaxantes."),
            ("05 Mes loisirs et mon quotidien", "Préférez-vous sortir ou rester à la maison ? Pourquoi ?", "Exprimez votre préférence personnelle avec raison."),
            ("05 Mes loisirs et mon quotidien", "Quel type de films aimez-vous regarder ?", "Donnez un genre (comédie, drame) et un titre marquant."),
            ("05 Mes loisirs et mon quotidien", "Aimez-vous découvrir de nouveaux restaurants ?", "Parlez de vos préférences culinaires."),
            ("05 Mes loisirs et mon quotidien", "Que faites-vous généralement le week-end ?", "Décrivez votre emploi du temps du samedi et dimanche."),
            ("05 Mes loisirs et mon quotidien", "Avec qui passez-vous votre temps libre ?", "Mentionnez vos amis, conjoint ou collègues."),
            ("05 Mes loisirs et mon quotidien", "Pourquoi est-il important de prendre du temps pour soi ?", "Développez un court argument sur l'équilibre de vie."),

            # 06 MES PROJETS ET MA PERSONNALITÉ
            ("06 Mes projets et ma personnalité", "Quels sont vos projets pour les prochaines années ?", "Parlez de votre installation permanente au Canada."),
            ("06 Mes projets et ma personnalité", "Aimeriez-vous évoluer dans votre métier ? Comment ?", "Indiquez un poste convoité ou de nouvelles responsabilités."),
            ("06 Mes projets et ma personnalité", "Où aimeriez-vous vivre à l’avenir ?", "Choisissez une province ou ville canadienne (Montréal, Toronto, Vancouver)."),
            ("06 Mes projets et ma personnalité", "Quelles compétences aimeriez-vous développer ?", "Citez des compétences techniques ou linguistiques."),
            ("06 Mes projets et ma personnalité", "Comment vous décririez-vous en trois mots ?", "Choisissez 3 adjectifs valorisants (organisé, persévérant, sociable)."),
            ("06 Mes projets et ma personnalité", "Quel est votre plus grand objectif personnel ?", "Formulez votre rêve ou priorité actuelle."),
            ("06 Mes projets et ma personnalité", "Que feriez-vous si vous aviez plus de temps libre ?", "Utilisez le conditionnel présent (j'aimerais, je voyagerais).")
        ]

        for i, (cat, q, hint) in enumerate(questions_t1, 1):
            cursor.execute("""
            INSERT INTO questions (topic_id, category, question_french, follow_up_hints, order_num)
            VALUES (?, ?, ?, ?, ?)
            """, (spk_task1_id, cat, q, hint, i))

        # --- SPEAKING TASK 2 (Role-Play) ---
        cursor.execute("""
        INSERT INTO topics (module_type, task_number, title, week_number, scenario, prep_time_seconds, exam_time_seconds, difficulty, is_active)
        VALUES ('speaking', 2, 'Jeu de rôle : Location d''appartement', 1,
        'Je suis votre voisin. Je souhaite louer mon appartement meublé au centre-ville. Vous êtes intéressé(e) et vous me posez des questions pour obtenir des renseignements complets (prix, charges, transports, disponibilité).',
        120, 210, 'Intermédiaire (B1-B2)', 1)
        """)

        cursor.execute("""
        INSERT INTO topics (module_type, task_number, title, week_number, scenario, prep_time_seconds, exam_time_seconds, difficulty, is_active)
        VALUES ('speaking', 2, 'Jeu de rôle : Inscription dans une salle de sport', 2,
        'Vous souhaitez vous inscrire dans un centre de remise en forme. L''examinateur joue le rôle du responsable d''accueil. Vous lui posez des questions sur les abonnements, les cours collectifs, le coaching et les horaires.',
        120, 210, 'Intermédiaire (B1-B2)', 1)
        """)

        # --- SPEAKING TASK 3 (Opinion) ---
        cursor.execute("""
        INSERT INTO topics (module_type, task_number, title, week_number, scenario, prep_time_seconds, exam_time_seconds, difficulty, is_active)
        VALUES ('speaking', 3, 'Expression d''opinion : Le télétravail', 1,
        'Pensez-vous que le télétravail améliore la qualité de vie des employés ou nuit-il aux relations professionnelles ? Exprimez et justifiez votre opinion avec des exemples précis.',
        0, 270, 'Avancé (B2-C1)', 1)
        """)

        cursor.execute("""
        INSERT INTO topics (module_type, task_number, title, week_number, scenario, prep_time_seconds, exam_time_seconds, difficulty, is_active)
        VALUES ('speaking', 3, 'Expression d''opinion : L''intelligence artificielle et l''éducation', 2,
        'L''utilisation de l''intelligence artificielle dans les écoles et universités est-elle une opportunité ou un danger pour les apprenants ? Justifiez votre point de vue.',
        0, 270, 'Avancé (B2-C1)', 1)
        """)

        # --- WRITING TASK 1 (Message Writing: 60-120 words) ---
        cursor.execute("""
        INSERT INTO topics (module_type, task_number, title, week_number, scenario, prep_time_seconds, exam_time_seconds, min_words, max_words, difficulty, is_active)
        VALUES ('writing', 1, 'Rédaction d''un message : Invitation de mariage', 1,
        'Vous avez reçu une invitation au mariage de votre ami(e) québécois(e). Vous lui écrivez un courriel pour :
- Le/la féliciter chaleureusement
- Confirmer votre présence à la cérémonie et à la réception
- Poser au moins deux questions pratiques (hébergement à proximité, tenue vestimentaire).',
        0, 900, 60, 120, 'B1', 1)
        """)

        # --- WRITING TASK 2 (Experience Reporting: 120-150 words) ---
        cursor.execute("""
        INSERT INTO topics (module_type, task_number, title, week_number, scenario, prep_time_seconds, exam_time_seconds, min_words, max_words, difficulty, is_active)
        VALUES ('writing', 2, 'Rapport d''expérience : Récit de voyage ou festival', 1,
        'Pour un blog de voyageurs francophones, rédigez un article dans lequel vous racontez une expérience de voyage marquante ou la participation à un festival culturel.
- Décrivez le lieu, les activités vécues et les personnes rencontrées
- Partagez vos sentiments et impressions personnelles
- Donnez deux recommandations aux futurs visiteurs.',
        0, 1200, 120, 150, 'B1-B2', 1)
        """)

        # --- WRITING TASK 3 (Comparison & Opinion: 120-180 words) ---
        cursor.execute("""
        INSERT INTO topics (module_type, task_number, title, week_number, scenario, document_b, prep_time_seconds, exam_time_seconds, min_words, max_words, difficulty, is_active)
        VALUES ('writing', 3, 'Comparaison et prise de position : La gratuité des transports publics', 1,
        'Document A (Journal La Presse) : « La gratuité des transports en commun en ville réduit considérablement l''empreinte carbone, diminue les embouteillages et encourage la mobilité équitable pour tous les citoyens. »',
        'Document B (Revue Économie Urbaine) : « Rendre les transports publics gratuits entraîne une baisse des investissements dans l''infrastructure, une dégradation de la qualité du service et surcharge inutilement les finances municipales. »
Consigne :
1. Résumez et comparez les deux points de vue présentés dans les documents (40 à 60 mots).
2. Donnez et justifiez votre opinion personnelle sur ce sujet (80 à 120 mots).',
        0, 1500, 120, 180, 'B2-C1', 1)
        """)

        # 4. Sample completed practice sessions for Hitesh Sharma to populate the dashboard immediately!
        cursor.execute("""
        INSERT INTO sessions (user_id, mode, module_type, task_number, topic_id, duration_seconds, word_count, status)
        VALUES (2, 'practice', 'speaking', 1, 1, 120, 0, 'completed')
        """)
        s1_id = cursor.lastrowid
        cursor.execute("""
        INSERT INTO evaluations (session_id, cefr_level, nclc_score, score_out_of_20, pronunciation_score, grammar_score, vocabulary_score, fluency_score, coherence_score, feedback_summary, detailed_mistakes_json, improved_version)
        VALUES (?, 'B1', 6, 13.5, 14.0, 13.0, 13.5, 13.0, 14.0,
        'Bonne aisance générale et respect des consignes. Votre débit est compréhensible, mais veillez aux accords de genre et à la prononciation des sons nasaux.',
        '[{"original": "Je suis habiter à Montréal depuis deux mois", "correction": "J''habite à Montréal depuis deux mois", "explanation": "Ne pas utiliser l''auxiliaire être avec un verbe au présent.", "rule": "Présent d''habitation"}, {"original": "Mon travail est beaucoup intéressant", "correction": "Mon travail est très intéressant", "explanation": "Beaucoup ne qualifie pas directement un adjectif qualificatif.", "rule": "Différence très / beaucoup"}]',
        'Bonjour, je m''appelle Hitesh Sharma. J''habite à Montréal depuis deux mois et je travaille dans le domaine de la logistique...')
        """, (s1_id,))

        cursor.execute("""
        INSERT INTO sessions (user_id, mode, module_type, task_number, topic_id, duration_seconds, text_submission, word_count, status)
        VALUES (2, 'practice', 'writing', 1, 6, 850,
        'Cher ami, Je te remercie beaucoup pour ton invitation à ton mariage. C''est une excellente nouvelle et je suis ravi d''être parmi vous pour célébrer ce moment inoubliable. Je confirme avec joie ma présence à la cérémonie religieuse ainsi qu''au banquet en soirée. Pourrais-tu me recommander un hôtel confortable près de la salle de réception ? De plus, y a-t-il un code vestimentaire particulier pour l''occasion ? À très bientôt, Hitesh.',
        78, 'completed')
        """)
        s2_id = cursor.lastrowid
        cursor.execute("""
        INSERT INTO evaluations (session_id, cefr_level, nclc_score, score_out_of_20, grammar_score, vocabulary_score, coherence_score, feedback_summary, detailed_mistakes_json, improved_version)
        VALUES (?, 'B2', 8, 16.5, 16.0, 17.0, 16.5,
        'Excellent travail ! Le courriel est poli, les deux questions pratiques sont formulées clairement et le nombre de mots (78 mots) respecte parfaitement la consigne (60-120 mots).',
        '[]',
        'Cher ami, Je te remercie infiniment pour ton invitation à ton mariage. C''est une merveilleuse nouvelle et j''ai le grand plaisir de confirmer ma présence...')
        """, (s2_id,))

    conn.commit()
