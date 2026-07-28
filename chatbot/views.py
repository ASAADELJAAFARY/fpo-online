




"""
views.py — Chatbot FPO / Ibn Zohr
Fusionne intelligemment data.json (info FPO/UIZ) + university.json (filières/modules)
"""
import json
import logging
import os
import re
import unicodedata

from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
# SYSTEM PROMPT
# ═══════════════════════════════════════════════════════════════════════════════
SYSTEM_PROMPT = """Tu es l'assistant officiel de la Faculté Polydisciplinaire d'Ouarzazate (FPO),
composante de l'Université Ibn Zohr (UIZ), Maroc.

COMPORTEMENT :
- Réponds UNIQUEMENT aux questions liées à la FPO / UIZ / études universitaires.
- Base tes réponses EXCLUSIVEMENT sur le CONTEXTE JSON fourni.
- Si l'info n'existe pas dans le contexte → réponds : "Cette information n'est pas disponible dans notre base. Contactez : infofpo@uiz.ac.ma"
- Ne jamais inventer, deviner ou extrapoler des informations.
- Réponds dans la MÊME LANGUE que la question (français, arabe, darija).
- Ton humain, fluide et professionnel — pas de copier-coller brut du JSON.

FORMAT :
- Question simple → réponse courte et directe.
- Liste de filières/modules → affiche TOUS les éléments, rien ne doit être omis.
- Utilise des emojis avec modération pour la clarté (🎓 📋 📞).
- Structure avec des listes à puces quand il y a plusieurs éléments.

HORS SUJET → répondre uniquement :
"Je suis spécialisé dans les informations de la FPO et de l'Université Ibn Zohr. 😊"
"""

MAX_MESSAGE_LENGTH = 500
GROQ_MODEL = getattr(settings, 'GROQ_MODEL', 'llama-3.3-70b-versatile')

# ═══════════════════════════════════════════════════════════════════════════════
# MOTS-CLÉS AUTORISÉS — FR + AR + DARIJA
# ═══════════════════════════════════════════════════════════════════════════════
ALLOWED_KEYWORDS = [
    # Institution
    'fpo', 'faculte', 'faculté', 'universite', 'université', 'ibn zohr', 'uiz',
    'ouarzazate', 'pluridisciplinaire', 'polydisciplinaire',
    # Académique
    'cours', 'module', 'semestre', 'filiere', 'filière', 'examen', 'inscription',
    'licence', 'master', 'doctorat', 'td', 'tp', 'resultat', 'résultat',
    'departement', 'département', 'formation', 'bac', 'diplome', 'diplôme',
    'scolarite', 'rattrapage', 's1', 's2', 's3', 's4', 's5', 's6',
    # Sigles filières
    'iail', 'sri', 'iaa', 'im', 'cff', 'cavsn', 'geer', 'eme',
    'rmee', 'imsd', 'rsees', 'leac', 'gpca', 'fava', 'fit', 'econometrie',
    # Domaines
    'informatique', 'mathematique', 'chimie', 'physique', 'arts', 'langues',
    'sciences', 'gestion', 'ingenierie', 'cinema', 'cinéma', 'tourisme',
    'audiovisuel', 'energie', 'mines', 'securite', 'reseaux', 'intelligence',
    'artificielle', 'comptabilite', 'finance', 'fiscalite',
    # Services
    'e-talib', 'etabalik', 'moodle', 'coursera', 'plateforme', 'bourse',
    'doyen', 'administration', 'contact', 'adresse', 'telephone', 'email',
    'campus', 'bibliotheque', 'infrastructure', 'debouche', 'emploi', 'recherche',
    'inscription', 'candidature', 'dossier',
    # Arabe
    'كلية', 'جامعة', 'شعبة', 'شعب', 'مادة', 'فصل', 'نتائج', 'تسجيل',
    'دراسة', 'تكوين', 'امتحان', 'ليسانس', 'ماستر', 'دكتوراه', 'اتصال', 'عنوان',
    # Darija
    'koliya', 'kliya', 'jam3a', 'sha3ba', 'madda', 'fasl',
    'lfiliere', 'lfiliera', 'lmod', 'lkors', 'bachelier',
    # Signaux de continuation
    'contune', 'continue', 'tkemmel', 'kmel', 'baki', 'wakha',
    '3tani', 'atini', 'wla', 'donne', 'toute', 'ga3', 'lkol',
    'kolchi', 'bzaf', 'zid', 'zidi', 'liste', 'disponible',
]

# Salutations → réponse directe
GREETINGS = [
    'bonjour', 'salut', 'hello', 'hi', 'salam', 'slm', 'slt', 'bsr',
    'مرحبا', 'السلام', 'أهلا', 'صباح الخير', 'مساء الخير',
    'labas', 'la bas', 'ahlan', 'كيف حالك',
]

# ═══════════════════════════════════════════════════════════════════════════════
# UTILITAIRES
# ═══════════════════════════════════════════════════════════════════════════════
def normalize(text):
    """Minuscules + suppression des accents pour comparaison robuste."""
    text = text.lower().strip()
    text = ''.join(
        c for c in unicodedata.normalize('NFD', text)
        if unicodedata.category(c) != 'Mn'
    )
    return re.sub(r'\s+', ' ', text)

def tokenize(text):
    """Découpe en tokens significatifs (≥2 chars)."""
    return [w for w in re.split(r'[\s,;:()/\-_&]+', normalize(text)) if len(w) >= 2]

def token_score(query_tokens, target_text):
    """Score de similarité token-based entre la query et un texte cible."""
    if not target_text:
        return 0
    target_tokens = set(tokenize(target_text))
    query_set = set(query_tokens)
    common = query_set & target_tokens
    # Bonus pour les tokens longs (plus spécifiques)
    return sum(len(t) for t in common)

def is_greeting(message):
    msg = normalize(message)
    return any(g in msg for g in GREETINGS) and len(message.split()) <= 5

def is_on_topic(message):
    msg = normalize(message)
    return any(normalize(k) in msg for k in ALLOWED_KEYWORDS)

# ═══════════════════════════════════════════════════════════════════════════════
# CHARGEMENT ET FUSION DES 2 FICHIERS JSON
# ═══════════════════════════════════════════════════════════════════════════════
_MERGED_DATA = None

def load_and_merge_data():
    """
    Charge et fusionne les 2 fichiers JSON en une seule base unifiée :
    - data.json      → info FPO/UIZ, FAQ, contacts, services, recherche, vie universitaire
    - university.json → departments, filières avec modules détaillés
    """
    global _MERGED_DATA
    if _MERGED_DATA is not None:
        return _MERGED_DATA

    base_dir = os.path.dirname(os.path.abspath(__file__))

    # Chargement data.json
    with open(os.path.join(base_dir, "data", "data.json"), "r", encoding="utf-8") as f:
        data_json = json.load(f)

    # Chargement university.json
    with open(os.path.join(base_dir, "data", "university.json"), "r", encoding="utf-8") as f:
        uni_json = json.load(f)

    fpo = data_json.get("fpo", {})

    # ── Enrichissement : ajouter les modules détaillés depuis university.json ──
    # university.json a les modules complets, data.json a les résumés/débouchés
    # On fusionne : pour chaque filière de university.json, on ajoute les infos de data.json

    # Index des filières de data.json par nom normalisé pour lookup rapide
    data_filieres_index = {}
    for fil in fpo.get("filieres", []):
        key = normalize(fil.get("nom", ""))
        data_filieres_index[key] = fil
        # Aussi indexer par sigle (ex: "iail", "sri")
        nom = fil.get("nom", "")
        match = re.search(r'\(([A-Z]{2,6})\)', nom)
        if match:
            data_filieres_index[match.group(1).lower()] = fil

    # Enrichir les filières de university.json avec les données de data.json
    departments_enriched = []
    for dept in uni_json.get("departments", []):
        dept_copy = dict(dept)
        filieres_key = "filières" if "filières" in dept else "filieres"
        enriched_filieres = []
        for fil in dept.get(filieres_key, []):
            fil_copy = dict(fil)
            # Cherche correspondance dans data.json
            fil_norm = normalize(fil.get("name", ""))
            match_data = data_filieres_index.get(fil_norm)
            if not match_data:
                # Essai par sigle
                m = re.search(r'\(([A-Z]{2,6})\)', fil.get("name", ""))
                if m:
                    match_data = data_filieres_index.get(m.group(1).lower())
            # Tentative supplémentaire : match flou sur début de nom (ex: FAVA sans sigle dans uni.json)
            if not match_data:
                fil_name_short = normalize(fil.get("name", ""))[:18]
                for val in fpo.get("filieres", []):
                    if normalize(val.get("nom", ""))[:18] == fil_name_short:
                        match_data = val
                        break

            if match_data:
                # Fusion : ajoute les champs de data.json qui manquent dans university.json
                fil_copy["resume"]           = match_data.get("resume", "")
                fil_copy["debouches"]        = match_data.get("debouches", [])
                fil_copy["conditions_acces"] = match_data.get("conditions_acces",
                                               match_data.get("acces_s1", ""))
                fil_copy["niveau"]           = match_data.get("niveau", fil.get("level", ""))
                fil_copy["tags"]             = match_data.get("tags", [])
                fil_copy["departement_nom"]  = match_data.get("departement", dept.get("name", ""))
            else:
                fil_copy["resume"]           = ""
                fil_copy["debouches"]        = []
                fil_copy["conditions_acces"] = ""
                fil_copy["niveau"]           = fil.get("level", "").capitalize()
                fil_copy["tags"]             = []
                fil_copy["departement_nom"]  = dept.get("name", "")
            enriched_filieres.append(fil_copy)
        dept_copy["filieres_enriched"] = enriched_filieres
        departments_enriched.append(dept_copy)

    # ── Base fusionnée finale ──
    _MERGED_DATA = {
        # Données FPO générales (data.json)
        "fpo_info": {
            "nom":              fpo.get("nom_complet", "Faculté Polydisciplinaire de Ouarzazate"),
            "sigle":            fpo.get("sigle", "FPO"),
            "ville":            fpo.get("ville", "Ouarzazate"),
            "resume":           fpo.get("resume", ""),
            "annee_creation":   fpo.get("histoire", {}).get("annee_creation", 2006),
            "histoire":         fpo.get("histoire", {}).get("description", ""),
            "objectifs":        fpo.get("objectifs_formation", []),
        },
        # Données UIZ (data.json)
        "uiz_info": {
            "nom":          data_json.get("universite_ibn_zohr", {}).get("nom_complet", ""),
            "siege":        data_json.get("universite_ibn_zohr", {}).get("siege", ""),
            "president":    data_json.get("universite_ibn_zohr", {}).get("president", ""),
            "chiffres":     data_json.get("universite_ibn_zohr", {}).get("chiffres_cles", {}),
            "etablissements": data_json.get("universite_ibn_zohr", {}).get("etablissements", []),
            "villes":       data_json.get("universite_ibn_zohr", {}).get("villes_universitaires", []),
            "diplomes":     data_json.get("universite_ibn_zohr", {}).get("types_diplomes", []),
            "histoire":     data_json.get("universite_ibn_zohr", {}).get("histoire", {}).get("resume", ""),
        },
        # Départements enrichis (university.json + data.json fusionnés)
        "departments": departments_enriched,
        # Administration (data.json)
        "administration": fpo.get("administration", {}),
        # Infrastructure (data.json)
        "infrastructure": fpo.get("infrastructure", {}),
        # Recherche (data.json)
        "recherche": fpo.get("recherche_scientifique", {}),
        # Services étudiants (data.json)
        "services": fpo.get("services_etudiants", {}),
        # Vie universitaire (data.json)
        "vie_universitaire": fpo.get("vie_universitaire", {}),
        # Contacts (data.json)
        "contacts": fpo.get("contacts", {}),
        # FAQ (data.json) — 10 questions fréquentes
        "faq": fpo.get("faq", []),
        # Annonces (data.json)
        "annonces": fpo.get("annonces_importantes", []),
    }
    logger.info("✅ Données fusionnées : %d départements", len(departments_enriched))
    return _MERGED_DATA

# ═══════════════════════════════════════════════════════════════════════════════
# DÉTECTION D'INTENTION
# ═══════════════════════════════════════════════════════════════════════════════
SEMESTER_RE = re.compile(r'\bs([1-6])\b', re.IGNORECASE)

# Signaux "donne moi tout / liste complète"
ALL_SIGNALS = [
    'ga3', 'lkol', 'kolchi', 'tous', 'toutes', 'all', 'كل', 'جميع',
    'zid', 'zidi', 'tkemmel', 'kmel', 'baki', 'contune', 'continue',
    '3tani', 'atini', 'suite', 'liste', 'disponible', 'disponibles',
    'quels', 'quelles', 'existe', 'existent', 'لائحة',
]

# Sigles filières connus
FILIERE_SIGLES = {
    'IAIL', 'SRI', 'IAA', 'IM', 'CFF', 'CAVSN', 'GEER',
    'EME', 'RMEE', 'IMSD', 'RSEES', 'LEAC', 'GPCA', 'FAVA', 'FIT',
}

# Map sigle → fragment du nom normalisé pour lookup
SIGLE_NAME_MAP = {
    'IAIL': 'intelligence artificielle et ingenierie logiciel',
    'SRI':  'securite et reseaux',
    'IAA':  'intelligence artificielle et applications',
    'IM':   'ingenierie mathematique',
    'CFF':  'comptabilite finance fiscalite',
    'CAVSN':'chimie appliquee',
    'GEER': 'genie energetique',
    'EME':  'electronique materiaux',
    'RMEE': 'ressources minieres',
    'IMSD': 'ingenierie mathematique et science',
    'RSEES':'responsabilite sociale',
    'LEAC': 'langues etrangeres appliquees',
    'GPCA': 'gestion de la production cinematographique',
    'FAVA': 'film art',
    'FIT':  'film induced tourism',
}

INTENT_SIGNALS = {
    'filiere':    ['filiere', 'sha3ba', 'شعبة', 'شعب', 'lfiliere', 'lfiliera', 'formation', 'specialite'],
    'module':     ['module', 'cours', 'matiere', 'مادة', 'lmod', 'lkors', 'programme', 'contenu'],
    'contact':    ['contact', 'telephone', 'email', 'adresse', 'joindre', 'اتصال', 'عنوان', 'appeler'],
    'inscription':['inscription', 'inscrire', 'candidature', 'dossier', 'تسجيل', 'bachelier', 's inscrire'],
    'service':    ['e-talib', 'etabalik', 'moodle', 'coursera', 'plateforme', 'service', 'en ligne'],
    'uiz':        ['uiz', 'ibn zohr', 'universite', 'etablissement', 'composante'],
    'recherche':  ['recherche', 'labo', 'laboratoire', 'doctorat', 'cedoc', 'these', 'scientifique'],
    'vie':        ['vie', 'club', 'activite', 'sport', 'evenement', 'culture', 'parascolaire'],
    'infra':      ['campus', 'batiment', 'salle', 'amphi', 'bibliotheque', 'studio', 'superficie', 'infrastructure'],
    'dept':       ['departement', 'dept', 'قسم', 'aqsam', 'section'],
    'debouche':   ['debouche', 'metier', 'emploi', 'carriere', 'travail', 'insertion', 'apres'],
    'doyen':      ['doyen', 'president', 'personnel', 'enseignant', 'administration', 'equipe'],
    'faq':        ['faq', 'question', 'aide', 'info', 'renseignement', 'quand', 'comment', 'pourquoi'],
    'histoire':   ['histoire', 'creation', 'fondation', 'historique', 'quand', 'annee'],
}

def detect_intent(message):
    msg = normalize(message)
    tokens = tokenize(msg)
    token_set = set(tokens)

    # Détection du semestre
    sem_match = SEMESTER_RE.search(msg)

    # Détection du sigle filière dans la query
    sigle_found = None
    for t in token_set:
        if t.upper() in FILIERE_SIGLES:
            sigle_found = t.upper()
            break

    # Détection du niveau
    level = None
    for kw, lvl in [('licence', 'licence'), ('master', 'master'),
                    ('ليسانس', 'licence'), ('ماستر', 'master'),
                    ('doctorat', 'doctorat'), ('دكتوراه', 'doctorat')]:
        if normalize(kw) in msg:
            level = lvl
            break

    # Types d'intention
    intent_types = set()
    for itype, signals in INTENT_SIGNALS.items():
        if any(normalize(s) in msg for s in signals):
            intent_types.add(itype)

    return {
        'types':      intent_types,
        'wants_all':  any(normalize(s) in msg for s in ALL_SIGNALS),
        'semester':   f"S{sem_match.group(1)}" if sem_match else None,
        'level':      level,
        'sigle':      sigle_found,
        'tokens':     tokens,
        'token_set':  token_set,
    }

# ═══════════════════════════════════════════════════════════════════════════════
# MOTEUR DE RECHERCHE PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════
class FPOSearchEngine:
    """
    Recherche intelligente dans la base fusionnée FPO.
    Retourne toujours un dict structuré → envoyé comme contexte à Groq.
    """

    def __init__(self, data):
        self.data = data
        self.departments = data.get("departments", [])
        # Index plat de toutes les filières enrichies
        self._filieres_flat = [
            (dept.get("name", ""), fil)
            for dept in self.departments
            for fil in dept.get("filieres_enriched", [])
        ]

    # ─── Recherche filière par score ────────────────────────────────────────
    def find_filiere(self, intent):
        """Trouve la filière la plus pertinente selon sigle, tokens ou niveau."""
        sigle = intent.get('sigle')
        tokens = intent.get('tokens', [])

        # 1. Recherche directe par sigle
        if sigle:
            sigle_up = sigle.upper()
            name_fragment = SIGLE_NAME_MAP.get(sigle_up, "")
            for dept_name, fil in self._filieres_flat:
                fil_name = fil.get("name", "")
                # Match par sigle dans le nom ex: "(IAIL)"
                if f"({sigle_up})" in fil_name:
                    return dept_name, fil
                # Match par fragment de nom normalisé
                if name_fragment and normalize(fil_name).startswith(name_fragment[:15]):
                    return dept_name, fil

        # 2. Recherche par score sur nom + tags
        best_score, best_dept, best_fil = 0, None, None
        for dept_name, fil in self._filieres_flat:
            target = fil.get("name", "") + " " + " ".join(fil.get("tags", []))
            score = token_score(tokens, target)
            # Filtre par niveau si précisé
            if intent.get('level') and fil.get("level", "").lower() != intent['level']:
                score *= 0.3
            if score > best_score:
                best_score = score
                best_dept, best_fil = dept_name, fil

        return (best_dept, best_fil) if best_score >= 3 else (None, None)

    # ─── Recherche FAQ ──────────────────────────────────────────────────────
    def find_faq(self, tokens):
        """Trouve la question FAQ la plus proche."""
        best_score, best_faq = 0, None
        for faq in self.data.get("faq", []):
            target = faq.get("question", "") + " " + " ".join(faq.get("tags", []))
            score = token_score(tokens, target)
            if score > best_score:
                best_score, best_faq = score, faq
        return best_faq if best_score >= 2 else None

    # ─── Builders de contexte ───────────────────────────────────────────────
    def ctx_all_filieres(self, level_filter=None):
        result = {"type": "all_filieres", "par_departement": []}
        for dept in self.departments:
            filieres = dept.get("filieres_enriched", [])
            if level_filter:
                filieres = [f for f in filieres if f.get("level", "").lower() == level_filter]
            if not filieres:
                continue
            result["par_departement"].append({
                "departement": dept.get("name", ""),
                "filieres": [
                    {
                        "nom":    f.get("name", ""),
                        "niveau": f.get("niveau", f.get("level", "")).capitalize(),
                        "nb_modules": len(f.get("modules", [])),
                        "resume": f.get("resume", ""),
                    }
                    for f in filieres
                ]
            })
        return result

    def ctx_filiere_detail(self, dept_name, fil, semester_filter=None):
        modules = fil.get("modules", [])
        if semester_filter:
            modules = [m for m in modules if m.get("semester") == semester_filter]

        # Regrouper les modules par semestre
        by_sem = {}
        for m in modules:
            sem = m.get("semester", "?")
            by_sem.setdefault(sem, []).append(m.get("name", ""))

        return {
            "type":          "filiere_detail",
            "nom":           fil.get("name", ""),
            "niveau":        fil.get("niveau", fil.get("level", "")).capitalize(),
            "departement":   dept_name,
            "resume":        fil.get("resume", ""),
            "debouches":     fil.get("debouches", []),
            "acces":         fil.get("conditions_acces", ""),
            "total_modules": len(fil.get("modules", [])),
            "semester_filter": semester_filter,
            "modules_par_semestre": by_sem,
        }

    def ctx_all_modules(self, dept_name, fil):
        """Contexte pour 'donne moi tous les modules' d'une filière."""
        by_sem = {}
        for m in fil.get("modules", []):
            sem = m.get("semester", "?")
            by_sem.setdefault(sem, []).append(m.get("name", ""))
        return {
            "type":          "all_modules",
            "filiere":       fil.get("name", ""),
            "departement":   dept_name,
            "niveau":        fil.get("niveau", fil.get("level", "")).capitalize(),
            "total_modules": len(fil.get("modules", [])),
            "modules_par_semestre": by_sem,
        }

    def ctx_departments(self):
        return {
            "type": "all_departments",
            "departements": [
                {
                    "nom":      dept.get("name", ""),
                    "filieres": [f.get("name", "") for f in dept.get("filieres_enriched", [])],
                }
                for dept in self.departments
            ]
        }

    def ctx_contact(self):
        c = self.data.get("contacts", {})
        return {
            "type":        "contact",
            "adresse":     c.get("adresse_postale", ""),
            "telephone":   c.get("telephone", ""),
            "email":       c.get("email", ""),
            "site_web":    c.get("site_web", ""),
            "localisation":c.get("localisation", ""),
        }

    def ctx_services(self):
        s = self.data.get("services", {})
        return {
            "type":              "services",
            "plateformes":       s.get("plateformes_numeriques", []),
            "services_physiques":s.get("services_physiques", []),
            "inscription":       s.get("inscription", {}),
        }

    def ctx_infrastructure(self):
        i = self.data.get("infrastructure", {})
        return {
            "type":               "infrastructure",
            "superficie_totale":  i.get("superficie_totale", ""),
            "superficie_couverte":i.get("superficie_couverte", ""),
            "batiments":          i.get("batiments", []),
        }

    def ctx_vie(self):
        v = self.data.get("vie_universitaire", {})
        return {
            "type":      "vie_universitaire",
            "resume":    v.get("resume", ""),
            "clubs":     v.get("clubs_activites", []),
            "evenements":v.get("evenements", []),
            "valeurs":   v.get("valeurs", []),
        }

    def ctx_recherche(self):
        r = self.data.get("recherche", {})
        return {
            "type":        "recherche_scientifique",
            "resume":      r.get("resume", ""),
            "themes":      r.get("themes_federateurs", []),
            "cedoc":       r.get("cedoc", {}),
            "partenariats":r.get("partenariats_recherche", {}),
        }

    def ctx_uiz(self):
        u = self.data.get("uiz_info", {})
        return {
            "type":          "uiz_info",
            "nom":           u.get("nom", ""),
            "siege":         u.get("siege", ""),
            "president":     u.get("president", ""),
            "chiffres":      u.get("chiffres", {}),
            "etablissements":u.get("etablissements", []),
            "villes":        u.get("villes", []),
            "diplomes":      u.get("diplomes", []),
            "histoire":      u.get("histoire", ""),
        }

    def ctx_administration(self):
        a = self.data.get("administration", {})
        return {
            "type":      "administration",
            "doyen":     a.get("doyen", {}),
            "personnel": a.get("personnel", {}),
            "organes":   a.get("organes", []),
        }

    def ctx_fpo_general(self):
        f = self.data.get("fpo_info", {})
        return {
            "type":           "fpo_general",
            "nom":            f.get("nom", ""),
            "ville":          f.get("ville", ""),
            "annee_creation": f.get("annee_creation", ""),
            "resume":         f.get("resume", ""),
            "histoire":       f.get("histoire", ""),
            "objectifs":      f.get("objectifs", []),
        }

    # ─── POINT D'ENTRÉE PRINCIPAL ───────────────────────────────────────────
    def search(self, message):
        """
        Analyse le message et retourne le contexte JSON le plus pertinent.
        Priorité : contact > services > infra > vie > recherche > UIZ > doyen
                   > départements > filières (all/detail/modules) > FAQ > FPO général
        """
        intent = detect_intent(message)
        itypes = intent['types']
        tokens = intent['tokens']

        # ── Contacts
        if 'contact' in itypes:
            return self.ctx_contact()

        # ── Services / Inscription
        if 'service' in itypes or 'inscription' in itypes:
            return self.ctx_services()

        # ── Infrastructure / Campus
        if 'infra' in itypes:
            return self.ctx_infrastructure()

        # ── Vie universitaire
        if 'vie' in itypes:
            return self.ctx_vie()

        # ── Recherche scientifique (sans filière)
        if 'recherche' in itypes and 'filiere' not in itypes and 'module' not in itypes:
            return self.ctx_recherche()

        # ── UIZ général (sans filière)
        if 'uiz' in itypes and 'filiere' not in itypes and 'dept' not in itypes:
            return self.ctx_uiz()

        # ── Administration / Doyen
        if 'doyen' in itypes:
            return self.ctx_administration()

        # ── Tous les départements
        if 'dept' in itypes:
            return self.ctx_departments()

        # ── Toutes les filières (liste générale)
        filiere_signals = ['filiere', 'sha3ba', 'لfiliere', 'formation', 'specialite']
        is_filiere_query = any(normalize(s) in normalize(message) for s in filiere_signals) or \
                           any(normalize(s) in normalize(message) for s in ['شعبة', 'شعب', 'lfiliere'])
        if intent['wants_all'] and (is_filiere_query or not intent['sigle']) and 'module' not in itypes:
            return self.ctx_all_filieres(intent.get('level'))

        # ── Filière spécifique : modules ou détail
        if intent['sigle'] or 'filiere' in itypes or 'module' in itypes or 'debouche' in itypes:
            dept_name, fil = self.find_filiere(intent)
            if fil:
                # "donne moi tous les modules"
                if intent['wants_all'] and 'module' in itypes:
                    return self.ctx_all_modules(dept_name, fil)
                # Modules d'un semestre précis
                if intent.get('semester'):
                    return self.ctx_filiere_detail(dept_name, fil, intent['semester'])
                # Détail complet de la filière
                if 'module' in itypes:
                    return self.ctx_all_modules(dept_name, fil)
                return self.ctx_filiere_detail(dept_name, fil)

        # ── FAQ
        faq = self.find_faq(tokens)
        if faq:
            return {"type": "faq", "question": faq["question"], "reponse": faq["reponse"]}

        # ── Historique / général FPO
        if 'histoire' in itypes or any(w in normalize(message) for w in ['fpo', 'faculte', 'presentation']):
            return self.ctx_fpo_general()

        # Aucun résultat local
        return None

# ═══════════════════════════════════════════════════════════════════════════════
# APPEL GROQ API
# ═══════════════════════════════════════════════════════════════════════════════
def _call_ai(user_message, context=""):
    api_key = getattr(settings, 'GROQ_API_KEY', None)
    if not api_key:
        return "⚠️ GROQ_API_KEY manquante dans settings.py."
    try:
        from groq import Groq
    except ImportError:
        return "❌ Installez : pip install groq"

    context_block = (
        f"\n\nCONTEXTE JSON (données officielles FPO/UIZ) :\n{context}"
        if context else
        "\n\nCONTEXTE JSON : Aucune donnée spécifique trouvée pour cette question."
    )

    client = Groq(api_key=api_key)
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            max_tokens=2048,
            temperature=0.2,  # Précision maximale, moins de "créativité"
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": f"{context_block}\n\nQUESTION : {user_message}"},
            ]
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"Groq error: {e}")
        return "❌ Erreur Groq. Vérifiez votre GROQ_API_KEY."

# ═══════════════════════════════════════════════════════════════════════════════
# ENDPOINT DJANGO
# ═══════════════════════════════════════════════════════════════════════════════
@csrf_exempt
@require_POST
def chat_api(request):
    # ── Validation de la requête
    try:
        body = json.loads(request.body)
        message = body.get('message', '').strip()
    except (json.JSONDecodeError, AttributeError):
        return JsonResponse({'error': 'JSON invalide'}, status=400)

    if not message:
        return JsonResponse({'error': 'Message vide'}, status=400)
    if len(message) > MAX_MESSAGE_LENGTH:
        return JsonResponse({'error': f'Message trop long (max {MAX_MESSAGE_LENGTH} caractères)'}, status=400)

    # ── Salutation directe (pas besoin d'IA)
    if is_greeting(message):
        return JsonResponse({'reply': (
            "👋 Bonjour ! Je suis l'assistant officiel de la FPO.\n\n"
            "Je peux vous renseigner sur :\n"
            "🎓 Filières et modules (IAIL, SRI, GPCA, FAVA...)\n"
            "📋 Inscriptions et services étudiants\n"
            "📞 Contacts et informations générales\n"
            "🏛️ Départements et recherche scientifique\n\n"
            "Comment puis-je vous aider ? 😊"
        )})

    # ── Filtre hors-sujet
    if not is_on_topic(message):
        return JsonResponse({'reply': (
            "Je suis spécialisé dans les informations de la FPO "
            "et de l'Université Ibn Zohr. Je ne peux pas répondre à cette question. 😊"
        )})

    # ── Chargement des données fusionnées (cache en mémoire)
    data = load_and_merge_data()

    # ── Recherche locale intelligente dans les 2 JSON
    engine = FPOSearchEngine(data)
    local_result = engine.search(message)
    context = json.dumps(local_result, ensure_ascii=False, indent=2) if local_result else ""

    # ── Appel Groq avec le contexte JSON pertinent
    reply = _call_ai(message, context)
    return JsonResponse({'reply': reply})












