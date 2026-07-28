# FPO Online Intelligent - Système Admin Sécurisé

Ce projet est une plateforme de gestion académique pour la FPO, améliorée avec un système d'authentification et de sécurité de niveau professionnel.

## 🚀 Fonctionnalités Clés

1.  **Création de Compte Admin Dédiée** : Inscription avec validation d'email académique (@edu.uiz.ac.ma).
2.  **Vérification par Email (OTP)** : Activation du compte uniquement après validation d'un code reçu par Gmail.
3.  **Sécurité des Actions (2FA)** : Chaque ajout, modification ou suppression dans l'administration nécessite une double authentification par email.

---

## 🛠️ Fonctionnement du Système

### 1. Inscription et Activation
- **Étape 1** : L'administrateur remplit le formulaire d'inscription (Nom, Email @edu.uiz.ac.ma, Mot de passe).
- **Étape 2** : Le système crée un compte "inactif" et génère un code de 6 chiffres.
- **Étape 3** : Un email est envoyé via le serveur SMTP de Gmail.
- **Étape 4** : L'utilisateur saisit le code. Si correct, le compte est activé (`is_active=True`).

### 2. Sécurité des Actions (2FA)
Pour garantir qu'aucune action sensible n'est faite sans autorisation :
- Lorsqu'un admin clique sur "Enregistrer" ou "Supprimer", une fenêtre surgissante (Modal) apparaît.
- L'admin doit cliquer sur "Envoyer le code" pour recevoir un OTP.
- Une fois le code vérifié par le serveur, l'action originale est débloquée et exécutée.

---

## 🎓 Concepts Django (MVT)

Le projet suit l'architecture **Model-View-Template** :

*   **Model (Modèle)** : Définit la structure des données (Base de données).
    *   *Exemple* : `VerificationCode` stocke les codes OTP liés à chaque utilisateur.
*   **View (Vue)** : Contient la logique métier. Elle traite les requêtes, interagit avec les modèles et choisit le template à afficher.
    *   *Exemple* : `admin_register` gère la création de l'utilisateur et l'envoi de l'email.
*   **Template (Gabarit)** : L'interface utilisateur (HTML/CSS).
    *   *Exemple* : `admin_register.html` affiche le formulaire d'inscription stylisé avec Tailwind CSS.

---

## 🔄 Cycle de Fonctionnement de Django

1.  **Requête (Request)** : L'utilisateur accède à une URL (ex: `/admin/register/`).
2.  **URL Dispatcher** : Django cherche l'URL dans `urls.py` et appelle la fonction de vue associée.
3.  **Logique de Vue** : La vue récupère les données (via les modèles) ou traite un formulaire.
4.  **Réponse (Response)** : La vue renvoie un fichier HTML (via le moteur de template) ou une redirection.

---

## ⚙️ Configuration Requise

Pour que l'envoi d'emails fonctionne, vous devez configurer vos identifiants dans `fpo_project/settings.py` :

```python
EMAIL_HOST_USER = 'votre_email@uiz.ac.ma'
EMAIL_HOST_PASSWORD = 'votre_mot_de_passe_d_application' # Mot de passe d'application Gmail
```

> **Note** : Utilisez un "Mot de passe d'application" généré dans les paramètres de sécurité de votre compte Google.
