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
        dash_progress_title: "Évolution du Score & du NCLC",
        dash_skills_title: "Profil de Compétences TCF",
        dash_frequent_mistakes: "Erreurs Fréquemment Répétées",
        dash_teacher_recom: "Recommandations de l'Enseignant (Prof. Gagan)",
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
        btn_add_questions: "Ajouter Questions",
        btn_delete: "Supprimer",
        btn_logout: "Déconnexion",

        // Login Page
        login_title: "Espace Professeur • Connexion",
        login_subtitle: "Accès sécurisé pour la gestion pédagogique des cours et examens TCF Canada.",
        login_email_label: "Courriel ou Nom d'utilisateur",
        login_password_label: "Mot de passe",
        login_demo_creds: "Identifiants par défaut du Professeur :",
        login_btn_submit: "Se Connecter à l'Espace Professeur",
        login_back_home: "Retour à l'accueil du site"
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
        stat_silence_sub: "Natural AI follow-up after 15s",
        stat_grading: "Official Benchmark",
        stat_grading_sub: "CEFR A1–C2 / NCLC 1–10 on 20 pts",
        stat_eval: "Dual Evaluation",
        stat_eval_sub: "Audio Pronunciation & Grammar",
        modules_title: "TCF Canada Preparation Modules",
        modules_desc: "Select an exam component to begin your live simulation immediately.",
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
        dash_progress_title: "Score & NCLC Evolution",
        dash_skills_title: "TCF Skills Profile",
        dash_frequent_mistakes: "Frequently Repeated Mistakes",
        dash_teacher_recom: "Teacher Recommendations (Prof. Gagan)",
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
        btn_add_questions: "Add Questions",
        btn_delete: "Delete",
        btn_logout: "Log Out",

        // Login Page
        login_title: "Teacher Space • Sign In",
        login_subtitle: "Secure portal for managing TCF Canada lessons, questions and exam settings.",
        login_email_label: "Email or Username",
        login_password_label: "Password",
        login_demo_creds: "Default Teacher Credentials:",
        login_btn_submit: "Sign In to Teacher Space",
        login_back_home: "Back to Home Page"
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
}

// Auto-run on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    setLanguage(currentLang);
});
