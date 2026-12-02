// Internationalization (i18n) Engine - French / English Toggle for Bonjour avec Gagan

const translations = {
    fr: {
        // Navigation
        nav_home: "Accueil",
        nav_speaking: "Expression Orale",
        nav_writing: "Expression Écrite",
        nav_dashboard: "Tableau de bord",
        nav_teacher: "Espace Professeur",
        nav_tag: "TCF Canada IA",
        
        // Home
        hero_tag: "🇨🇦 Objectif Immigration Canada (Express Entry NCLC 7+)",
        hero_title: "Maîtrisez l'Expression Orale & Écrite du TCF Canada",
        hero_desc: "Entraînez-vous avec notre examinateur IA francophone en direct, bénéficiez d'une analyse phonétique audio avancée et suivez vos progrès hebdomadaires en temps réel.",
        btn_practice_mode: "Mode Entraînement (Libre)",
        btn_mock_mode: "Mode Examen Blanc (Chronométré)",
        stat_questions: "Questions Tâche 1 Actives",
        stat_questions_sub: "Banque mise à jour chaque semaine",
        stat_silence: "Détection de Silence",
        stat_silence_sub: "Relance naturelle par l'examinateur",
        stat_grading: "Notation Officielle",
        stat_grading_sub: "Équivalence CEFR A1 à C2 sur 20 points",
        stat_eval: "Double Évaluation",
        stat_eval_sub: "Prononciation & Correction grammaticale",
        modules_title: "Modules de Préparation au TCF Canada",
        modules_desc: "Sélectionnez une épreuve pour commencer immédiatement votre simulation.",
        mod_spk_title: "Expression Orale",
        mod_spk_desc: "Interaction vocale bidirectionnelle en direct avec l'examinateur IA. Analyse audio et évaluation de la prononciation.",
        mod_spk_t1: "Tâche 1 : Entretien Dirigé (2 min)",
        mod_spk_t1_desc: "Entretien personnel : parcours, travail, loisirs, famille et projets d'avenir.",
        mod_spk_t2: "Tâche 2 : Jeu de Rôle Interactif (2 min prép + 3m30)",
        mod_spk_t2_desc: "Jeu de rôle : le candidat pose des questions spontanées selon la situation.",
        mod_spk_t3: "Tâche 3 : Expression d'Opinion (4m30)",
        mod_spk_t3_desc: "Exprimez et justifiez votre point de vue sur une question de société.",
        mod_wrt_title: "Expression Écrite",
        mod_wrt_desc: "Simulateur officiel avec compteur de mots en direct, sauvegarde automatique et correction grammaticale IA.",
        mod_wrt_t1: "Tâche 1 : Message ou Courriel (60 à 120 mots)",
        mod_wrt_t1_desc: "Message ou courriel : invitation, demande de renseignements ou remerciements.",
        mod_wrt_t2: "Tâche 2 : Récit d'Expérience (120 à 150 mots)",
        mod_wrt_t2_desc: "Récit d'expérience : article ou lettre racontant un voyage ou un événement.",
        mod_wrt_t3: "Tâche 3 : Comparaison & Opinion (120 à 180 mots)",
        mod_wrt_t3_desc: "Comparaison de deux documents suivie d'une prise de position personnelle.",
        btn_launch_speaking: "Lancer l'Épreuve Orale →",
        btn_launch_writing: "Lancer l'Épreuve Écrite →",

        // Speaking
        speaking_task_label: "Épreuve :",
        speaking_task1: "Tâche 1 (Interview)",
        speaking_task2: "Tâche 2 (Jeu de rôle)",
        speaking_task3: "Tâche 3 (Opinion)",
        speaking_mode_practice: "Mode Entraînement",
        speaking_mode_exam: "Mode Examen Blanc (Chronométré)",
        speaking_prep_label: "Préparation :",
        speaking_examiner_name: "Examinateur Officiel IA",
        speaking_status_waiting: "En attente de démarrage...",
        speaking_silence_label: "Silence :",
        speaking_mic_off: "Microphone en pause",
        btn_start_exam: "Démarrer l'Épreuve",
        btn_pause: "Pause",
        btn_resume: "Reprendre",
        btn_finish_grade: "Terminer & Noter",
        transcript_title: "Transcription en direct",
        transcript_feed_placeholder: "La transcription de vos échanges oraux avec l'examinateur s'affichera ici en temps réel.",
        voice_detected_label: "Votre voix détectée :",
        mic_active_label: "Micro actif",
        mic_listening_placeholder: "Parlez dans votre micro...",
        text_fallback_placeholder: "Saisir votre réponse si micro inactif...",
        btn_send: "Envoyer",

        // Writing
        writing_wtab1: "Tâche 1 (Message : 60-120m)",
        writing_wtab2: "Tâche 2 (Récit : 120-150m)",
        writing_wtab3: "Tâche 3 (Opinion : 120-180m)",
        writing_autosave: "Sauvegarde automatique",
        writing_word_req: "Consigne de longueur :",
        writing_accents_label: "Caractères français :",
        writing_editor_placeholder: "Rédigez votre réponse ici en français...",
        btn_submit_writing: "Soumettre pour Évaluation IA",

        // Dashboard
        dash_candidate_tag: "Candidat TCF Canada",
        dash_target_tag: "Objectif Visé",
        dash_current_tag: "Niveau Actuel Estimé",
        dash_total_tests: "Total Séances Réalisées",
        dash_speaking_tests: "Épreuves Orales",
        dash_writing_tests: "Épreuves Écrites",
        dash_avg_score: "Moyenne Globale",
        dash_modules_hub: "Vos Épreuves TCF Canada (Progression & Lancement Rapide)",
        dash_progress_title: "Évolution du Score & du NCLC",
        dash_skills_title: "Profil de Compétences TCF",
        dash_frequent_mistakes: "Erreurs Fréquemment Répétées",
        dash_teacher_recom: "Feedback de Gagandeep Kaur (Professeure)",
        dash_history_title: "Historique des Sessions & Enregistrements",

        // Admin CMS
        admin_portal_tag: "Tableau de Bord Pédagogique",
        admin_title: "Espace Professeur : Bonjour avec Gagan",
        admin_desc: "Gérez vos banques de questions hebdomadaires, ajustez les scénarios d'examen et personnalisez les consignes de l'examinateur IA sans toucher au code.",
        btn_new_topic: "Créer un Nouveau Sujet",
        admin_tab_topics: "Banque de Sujets & Questions",
        admin_tab_prompts: "Instructions de l'IA (Prompt)",
        admin_tab_evals: "Notes & Corrections Étudiants",
        admin_tab_students: "Comptes Étudiants",
        admin_filter_module: "Filtrer par module :",
        admin_all_modules: "Tous les modules",
        admin_prompt_title: "Personnalisation des Instructions de l'Examinateur IA",
        admin_prompt_desc: "Ces instructions guident le comportement conversationnel, la politesse et la sévérité de l'examinateur IA pour les épreuves orales.",
        admin_prompt_label: "Consigne Système (System Prompt) :",
        admin_silence_label: "Délai avant relance en cas de silence (secondes) :",
        admin_openai_label: "Clé API OpenAI (Optionnelle) :",
        admin_prompt_save: "Enregistrer les paramètres de l'IA",
        btn_add_questions: "Ajouter Questions",
        btn_delete: "Supprimer",
        btn_logout: "Déconnexion",

        // Login & Signup Page
        login_page_subtitle: "Plateforme de préparation TCF Canada • Connectez-vous ou créez un compte étudiant",
        tab_signin: "Connexion",
        tab_signup: "Créer un compte",
        login_email_label: "Courriel (ou « admin »)",
        login_email_placeholder: "votre@email.com ou admin",
        login_password_label: "Mot de passe",
        login_single_device: "Sécurité : 1 seul appareil actif par compte (Téléphone, PC ou Laptop). Une nouvelle connexion déconnecte l'appareil précédent.",
        login_admin_box_title: "Accès Enseignant (Gagandeep Kaur) :",
        login_admin_id_label: "ID :",
        login_admin_or: "ou",
        login_admin_pw_label: "Mot de passe :",
        login_btn_submit: "Se Connecter",
        reg_name_label: "Nom complet",
        reg_name_placeholder: "Ex : Simranjeet Kaur",
        reg_email_label: "Courriel",
        reg_email_placeholder: "etudiant@exemple.com",
        reg_pw_label: "Mot de passe",
        reg_pw_placeholder: "Min. 4 car.",
        reg_nclc_label: "Objectif NCLC",
        reg_btn_submit: "Créer mon compte étudiant",
        reg_pw_hint: "Min. 6 car., 1 Majuscule (A-Z), 1 Chiffre (0-9) et 1 Symbole (@, #, !)",
        lp_badge: "TCF Canada • Préparation par Bonjour avec Gagan",
        lp_h1_part1: "Votre parcours vers ",
        lp_h1_spk: "l'oral",
        lp_h1_wrt: "l'écrit",
        lp_h1_and: " et les ",
        lp_h1_mock: "examens blancs.",
        lp_sub: "Une plateforme unique pour pratiquer de façon structurée, obtenir un feedback détaillé et suivre vos progrès TCF Canada.",
        lp_pill_spk: "Expression Orale",
        lp_pill_wrt: "Expression Écrite",
        lp_pill_mock: "Examens Blancs",
        lp_f1_t: "Entraînement structuré",
        lp_f1_d: "Pratiquez les trois tâches d'expression orale et écrite.",
        lp_f2_t: "Transformez les retours en progrès",
        lp_f2_d: "Consultez des corrections détaillées après chaque essai.",
        lp_f3_t: "Suivez votre progression",
        lp_f3_d: "Visualisez votre historique et votre niveau NCLC.",
        lp_secure_tag: "ACCÈS SÉCURISÉ APPRENANT",
        lp_welcome: "Bon retour"
    },
    en: {
        // Navigation
        nav_home: "Home",
        nav_speaking: "Speaking Exam",
        nav_writing: "Writing Exam",
        nav_dashboard: "Dashboard",
        nav_teacher: "Teacher Space",
        nav_tag: "TCF Canada AI",

        // Home
        hero_tag: "🇨🇦 Target Canada Immigration (Express Entry NCLC 7+)",
        hero_title: "Master TCF Canada Speaking & Writing with AI",
        hero_desc: "Practice with our live French-speaking AI examiner, receive advanced acoustic phonetic pronunciation scoring, and track your weekly Canadian French progress in real time.",
        btn_practice_mode: "Practice Mode (Untimed)",
        btn_mock_mode: "Mock Exam Mode (Timed)",
        stat_questions: "Active Task 1 Questions",
        stat_questions_sub: "Question bank updated weekly",
        stat_silence: "Silence Detection",
        stat_silence_sub: "Natural AI follow-up after 25s",
        stat_grading: "Official Benchmark",
        stat_grading_sub: "CEFR A1–C2 / NCLC 1–10 on 20 pts",
        stat_eval: "Dual Evaluation",
        stat_eval_sub: "Audio Pronunciation & Grammar",
        modules_title: "TCF Canada Preparation Modules",
        modules_desc: "Select an exam component to begin your live simulation immediately.",
        mod_spk_title: "Speaking (Expression Orale)",
        mod_spk_desc: "Live two-way voice interaction with the AI French examiner. Audio analysis and pronunciation scoring.",
        mod_spk_t1: "Task 1: Personal Interview (2 min)",
        mod_spk_t1_desc: "Personal interview: background, work, hobbies, family and future plans.",
        mod_spk_t2: "Task 2: Interactive Role-Play (2 min prep + 3m30)",
        mod_spk_t2_desc: "Interactive Role-Play: Candidate asks spontaneous questions in character.",
        mod_spk_t3: "Task 3: Expression of Opinion (4m30)",
        mod_spk_t3_desc: "Express and justify your personal stance on a societal question.",
        mod_wrt_title: "Writing (Expression Écrite)",
        mod_wrt_desc: "Official exam simulator with live word counter, auto-save and AI grammatical review.",
        mod_wrt_t1: "Task 1: Message or Email (60–120 words)",
        mod_wrt_t1_desc: "Message/Email: Invitation, enquiry, booking or appreciation.",
        mod_wrt_t2: "Task 2: Experience Report (120–150 words)",
        mod_wrt_t2_desc: "Experience report: Article or letter recounting a journey or event.",
        mod_wrt_t3: "Task 3: Comparison & Opinion (120–180 words)",
        mod_wrt_t3_desc: "Comparison of two documents followed by personal opinion.",
        btn_launch_speaking: "Start Speaking Test →",
        btn_launch_writing: "Start Writing Test →",

        // Speaking
        speaking_task_label: "Task:",
        speaking_task1: "Task 1 (Interview)",
        speaking_task2: "Task 2 (Role-Play)",
        speaking_task3: "Task 3 (Opinion)",
        speaking_mode_practice: "Practice Mode",
        speaking_mode_exam: "Mock Exam Mode (Timed)",
        speaking_prep_label: "Preparation:",
        speaking_examiner_name: "Official AI Examiner",
        speaking_status_waiting: "Ready to start...",
        speaking_silence_label: "Silence:",
        speaking_mic_off: "Microphone paused",
        btn_start_exam: "Start Speaking Test",
        btn_pause: "Pause",
        btn_resume: "Resume",
        btn_finish_grade: "Finish & Grade Test",
        transcript_title: "Live Conversation Transcript",
        transcript_feed_placeholder: "Live transcript of your French dialogue with the examiner will appear here.",
        voice_detected_label: "Detected Candidate Speech:",
        mic_active_label: "Mic Active",
        mic_listening_placeholder: "Speak into your microphone...",
        text_fallback_placeholder: "Type your answer if microphone is unavailable...",
        btn_send: "Send",

        // Writing
        writing_wtab1: "Task 1 (Message: 60–120 words)",
        writing_wtab2: "Task 2 (Report: 120–150 words)",
        writing_wtab3: "Task 3 (Opinion: 120–180 words)",
        writing_autosave: "Auto-saved",
        writing_word_req: "Word limit requirements:",
        writing_accents_label: "French Accents:",
        writing_editor_placeholder: "Write your French essay here...",
        btn_submit_writing: "Submit for AI Evaluation",

        // Dashboard
        dash_candidate_tag: "TCF Canada Candidate",
        dash_target_tag: "Target Level",
        dash_current_tag: "Estimated Current Level",
        dash_total_tests: "Total Tests Completed",
        dash_speaking_tests: "Speaking Tests",
        dash_writing_tests: "Writing Tests",
        dash_avg_score: "Overall Average",
        dash_modules_hub: "Your TCF Canada Modules (Progress & Quick Start)",
        dash_progress_title: "Score & NCLC Evolution",
        dash_skills_title: "TCF Skills Profile",
        dash_frequent_mistakes: "Frequently Repeated Mistakes",
        dash_teacher_recom: "Feedback from Gagandeep Kaur (Teacher)",
        dash_history_title: "Practice History & Audio Recordings",

        // Admin CMS
        admin_portal_tag: "Teacher Academic Portal",
        admin_title: "Teacher Space: Bonjour avec Gagan",
        admin_desc: "Manage weekly question banks, update exam role-play scenarios, and customize AI examiner behavior without writing a single line of code.",
        btn_new_topic: "Create New Topic",
        admin_tab_topics: "Topic & Question Banks",
        admin_tab_prompts: "AI Instructions (Prompt)",
        admin_tab_evals: "Student Scores & Reviews",
        admin_tab_students: "Student Accounts",
        admin_filter_module: "Filter by module:",
        admin_all_modules: "All Modules",
        admin_prompt_title: "Customize AI Examiner Instructions",
        admin_prompt_desc: "These instructions guide the AI examiner's behavior, tone, and grading rules during speaking tests.",
        admin_prompt_label: "System Prompt:",
        admin_silence_label: "Silence threshold before AI follow-up (seconds):",
        admin_openai_label: "OpenAI API Key (Optional):",
        admin_prompt_save: "Save AI Settings",
        btn_add_questions: "Add Questions",
        btn_delete: "Delete",
        btn_logout: "Log Out",

        // Login & Signup Page
        login_page_subtitle: "TCF Canada Preparation Platform • Sign in or create a student account",
        tab_signin: "Sign In",
        tab_signup: "Create Account",
        login_email_label: "Email (or \"admin\")",
        login_email_placeholder: "your@email.com or admin",
        login_password_label: "Password",
        login_single_device: "Security: Only 1 active device allowed per account (Phone, PC, or Laptop). Logging in elsewhere will sign out the previous device.",
        login_admin_box_title: "Teacher Access (Gagandeep Kaur):",
        login_admin_id_label: "ID:",
        login_admin_or: "or",
        login_admin_pw_label: "Password:",
        login_btn_submit: "Sign In",
        reg_name_label: "Full Name",
        reg_name_placeholder: "Ex: Simranjeet Kaur",
        reg_email_label: "Email Address",
        reg_email_placeholder: "student@example.com",
        reg_pw_label: "Password",
        reg_pw_placeholder: "Min. 4 chars",
        reg_nclc_label: "Target NCLC",
        reg_btn_submit: "Create Student Account",
        reg_pw_hint: "Min. 6 chars, 1 Uppercase (A-Z), 1 Number (0-9) & 1 Symbol (@, #, !)",
        lp_badge: "TCF Canada • Preparation by Bonjour avec Gagan",
        lp_h1_part1: "Your path through ",
        lp_h1_spk: "speaking",
        lp_h1_wrt: "writing",
        lp_h1_and: ", and ",
        lp_h1_mock: "full mock tests.",
        lp_sub: "One platform for structured practice, detailed feedback, progress tracking, and exam-style simulations.",
        lp_pill_spk: "Speaking",
        lp_pill_wrt: "Writing",
        lp_pill_mock: "Mock tests",
        lp_f1_t: "Train with structure",
        lp_f1_d: "Practice all three speaking and writing tasks.",
        lp_f2_t: "Turn feedback into progress",
        lp_f2_d: "Review detailed guidance after every attempt.",
        lp_f3_t: "See your momentum",
        lp_f3_d: "Follow your practice history and readiness.",
        lp_secure_tag: "SECURE LEARNER ACCESS",
        lp_welcome: "Welcome back"
    }
};

let currentLang = localStorage.getItem('tcf_lang') || 'fr';

function setLanguage(lang) {
    currentLang = lang;
    localStorage.setItem('tcf_lang', lang);

    // Update toggle button visuals
    const btnFr = document.getElementById('lang-btn-fr');
    const btnEn = document.getElementById('lang-btn-en');
    if (btnFr && btnEn) {
        if (lang === 'fr') {
            btnFr.className = "px-2 py-0.5 rounded text-xs font-bold bg-white shadow-sm text-brand-900 border border-slate-200";
            btnEn.className = "px-2 py-0.5 rounded text-xs font-semibold text-slate-500 hover:text-slate-800";
        } else {
            btnEn.className = "px-2 py-0.5 rounded text-xs font-bold bg-white shadow-sm text-brand-900 border border-slate-200";
            btnFr.className = "px-2 py-0.5 rounded text-xs font-semibold text-slate-500 hover:text-slate-800";
        }
    }

    // Apply translations to all elements with data-i18n
    const dict = translations[lang] || translations.fr;
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (dict[key]) {
            el.innerText = dict[key];
        }
    });

    // Placeholders
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        if (dict[key]) {
            el.setAttribute('placeholder', dict[key]);
        }
    });

    // Re-render dynamic page sections if present
    if (typeof renderAdminTopics === 'function') renderAdminTopics();
    if (typeof loadAdminStudents === 'function' && !document.getElementById('section-students')?.classList.contains('hidden')) loadAdminStudents();
    if (typeof loadDashboardData === 'function') loadDashboardData();
}

// Auto-run on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    setLanguage(currentLang);
});
