import json
import customtkinter as ctk
from tkinter import messagebox
import random
import os
import sys
from PIL import Image, ImageEnhance
# On garde VLC s'il est dispo, sinon on ignore pour éviter les crashs si pas installé
try:
    import vlc
    VLC_AVAILABLE = True
except ImportError:
    VLC_AVAILABLE = False
except OSError:
    VLC_AVAILABLE = False

# ==========================================
# CONFIGURATION & CONSTANTES UI
# ==========================================
COLORS = {
    "bg": "#0f172a",           # Bleu nuit très sombre
    "sidebar": "#1e293b",      # Gris bleu sombre
    "card": "#334155",         # Gris clair pour les cartes
    "accent": "#3b82f6",       # Bleu électrique (primaire)
    "accent_hover": "#2563eb", # Bleu plus sombre
    "success": "#22c55e",      # Vert victoire
    "danger": "#ef4444",       # Rouge suppression
    "text": "#f8fafc",         # Blanc cassé
    "text_dim": "#94a3b8",     # Gris texte secondaire
    "neon_border": "#00ffff"   # Cyan néon
}

DATA_FILE = "data.json"

# Palette inspirée de EA FC
FC_COLORS = {
    "bg_dark": "#09090b",       # Fond principal (quasi noir)
    "sidebar": "#121212",       # Sidebar un peu plus claire
    "tile_bg": "#1e1e24",       # Fond des tuiles
    "lime": "#ccff00",          # Vert Néon signature FC
    "text_main": "#ffffff",     # Blanc pur
    "text_dim": "#71717a",      # Gris texte secondaire
    "hover": "#27272a"          # Gris survol
}

UCL_COLORS = {
    "bg_dark": "#040b2e",       # Bleu nuit très profond (presque noir)
    "bg_blue": "#0e1e5b",       # Bleu LDC classique
    "cyan": "#00fffa",          # Cyan néon pour les boutons/actions
    "silver": "#e5e7eb",        # Argent pour le texte principal
    "white": "#ffffff",         # Blanc pur
    "glass": "#0e1e5b",         # Couleur pour l'effet verre (on jouera sur l'opacité simulée)
    "danger": "#ef4444"         # Rouge pour supprimer/fermer
}

# Police (si tu as une police custom, tu peux l'ajouter, sinon Arial Bold fait l'affaire)
FONT_TITLE = ("Arial", 32, "bold")
FONT_SUBTITLE = ("Arial", 20, "bold")
FONT_TEXT = ("Arial", 14)


# ==========================================
# LOGIQUE MÉTIER (Intouchée ou optimisée)
# ==========================================
def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"equipes": [], "competitions": [], "statistiques": {}}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def generate_league_schedule(equipes, aller_retour=True):
    n = len(equipes)
    if n % 2 == 1:
        equipes.append(None)
        n += 1
    schedule = []
    for round_idx in range(n-1):
        round_matches = []
        for i in range(n//2):
            home, away = equipes[i], equipes[n-1-i]
            if home is not None and away is not None:
                round_matches.append({
                    "domicile": home, "exterieur": away,
                    "score_domicile": None, "score_exterieur": None
                })
        schedule.append(round_matches)
        equipes = [equipes[0]] + [equipes[-1]] + equipes[1:-1]

    if aller_retour:
        reversed_schedule = []
        for rnd in schedule:
            reversed_matches = []
            for m in rnd:
                reversed_matches.append({
                    "domicile": m["exterieur"], "exterieur": m["domicile"],
                    "score_domicile": None, "score_exterieur": None
                })
            reversed_schedule.append(reversed_matches)
        schedule.extend(reversed_schedule)
    
    return [match for rnd in schedule for match in rnd]

def generate_tournament_tree_double(equipes):
    n = len(equipes)
    power = 1
    while power < n: power *= 2
    equipes_padded = equipes[:] + [None] * (power - n)
    
    first_round = []
    i, j = 0, len(equipes_padded)-1
    while i < j:
        if equipes_padded[i] is None or equipes_padded[j] is None: match = None
        else:
            match = {
                "domicile": equipes_padded[i], "exterieur": equipes_padded[j],
                "score_aller": [None, None], "score_retour": [None, None],
                "buteurs": {"domicile": [], "exterieur": []},
                "passeurs": {"domicile": [], "exterieur": []}
            }
        first_round.append(match)
        i += 1; j -= 1
        
    rounds = [first_round]
    current_round_len = len(first_round)
    while current_round_len > 1:
        next_round_len = current_round_len // 2
        is_final = (next_round_len == 1)
        next_round = [{
            "domicile": None, "exterieur": None,
            "score_aller": [None, None],
            "score_retour": None if is_final else [None, None],
            "buteurs": {"domicile": [], "exterieur": []},
            "passeurs": {"domicile": [], "exterieur": []}
        } for _ in range(next_round_len)]
        rounds.append(next_round)
        current_round_len = next_round_len
    return rounds

def generate_tournament_tree(equipes):
    # Version simple match sec (adaptée pour l'UI)
    return generate_tournament_tree_double(equipes) # On utilise la même structure pour simplifier l'exemple

def get_round_name(round_index, total_rounds):
    remaining = total_rounds - round_index
    if remaining == 1: return "🏆 FINALE"
    elif remaining == 2: return "Demi-finales"
    elif remaining == 3: return "Quarts"
    elif remaining == 4: return "8èmes"
    return f"Tour {round_index+1}"

# ==========================================
# INTERFACE GRAPHIQUE MODERNE
# ==========================================

class FootballManagerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Setup Window
        self.title("Super League Manager 2025")
        self.geometry("1280x800")
        ctk.set_appearance_mode("Dark")
        
        self.data = load_data()
        self.current_frame = None

        # Gestion Intro Vidéo
        self.video_active = False
        if VLC_AVAILABLE and os.path.exists("introldc.mp4"):
            print("video")
            self.play_intro()
        else:
            print("pas video")
            self.create_main_interface()
            

    def play_intro(self):
        self.video_active = True
        self.attributes("-fullscreen", True)
        self.video_frame = ctk.CTkFrame(self, fg_color="black")
        self.video_frame.pack(fill="both", expand=True)
        
        # VLC Setup
        vlc_opts = "--no-xlib --quiet"
        self.instance = vlc.Instance(vlc_opts)
        self.player = self.instance.media_player_new()
        media = self.instance.media_new("introldc.mp4")
        self.player.set_media(media)
        self.player.set_hwnd(self.video_frame.winfo_id())
        self.player.play()
        
        # Skip Button
        skip_btn = ctk.CTkButton(self.video_frame, text="PASSER L'INTRO ⏭", command=self.stop_intro, 
                                 fg_color="transparent", border_width=1, border_color="white")
        skip_btn.place(relx=0.9, rely=0.9, anchor="se")
        
        self.check_video_end()

    def check_video_end(self):
        if not self.video_active: return
        state = self.player.get_state()
        if state in (vlc.State.Ended, vlc.State.Stopped, vlc.State.Error):
            self.stop_intro()
        else:
            self.after(500, self.check_video_end)

    def stop_intro(self):
        self.video_active = False
        if hasattr(self, 'player'): self.player.stop()
        if hasattr(self, 'video_frame'): self.video_frame.destroy()
        self.attributes("-fullscreen", False)
        self.create_main_interface()
        
    def create_main_interface(self):
        """Création de l'interface principale style LDC"""
        self.attributes("-fullscreen", False)
        self.geometry("1280x800")
        
        # 1. IMAGE DE FOND (Gère le redimensionnement)
        self.bg_image_label = ctk.CTkLabel(self, text="")
        self.bg_image_label.place(x=0, y=0, relwidth=1, relheight=1)
        self.load_background() 

        # 2. CONTENEUR PRINCIPAL (Grille : Sidebar | Contenu)
        # On utilise un frame transparent pour que le fond se voie
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True)
        
        self.main_container.grid_columnconfigure(0, weight=0) # Sidebar fixe
        self.main_container.grid_columnconfigure(1, weight=1) # Contenu flexible
        self.main_container.grid_rowconfigure(0, weight=1)

        # 3. SIDEBAR (Translucide à gauche)
        self.create_sidebar()

        # 4. ZONE DE CONTENU (À droite)
        self.content_area = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.content_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)

        # Afficher le dashboard par défaut
        self.show_dashboard()

    def load_background(self):
        """Charge l'image de fond et l'assombrit"""
        try:
            # Assure-toi d'avoir une image 'ldc_bg.jpg' dans le dossier
            raw_img = Image.open("background.png") 
            enhancer = ImageEnhance.Brightness(raw_img)
            dark_img = enhancer.enhance(0.4) # 40% de luminosité (sombre)
            
            self.bg_img = ctk.CTkImage(dark_img, size=(1920, 1080))
            self.bg_image_label.configure(image=self.bg_img)
        except Exception as e:
            print(f"Erreur image de fond: {e}")
            self.bg_image_label.configure(fg_color=UCL_COLORS["bg_dark"]) # Couleur de secours

    def nav_click(self, command, name):
        # Gestion visuelle du menu actif (Effet FC : Texte Blanc + Barre Vert Lime)
        for key, items in self.nav_buttons.items():
            if key == name:
                items["btn"].configure(text_color=FC_COLORS["text_main"])
                items["bar"].configure(fg_color=FC_COLORS["lime"])
            else:
                items["btn"].configure(text_color=FC_COLORS["text_dim"])
                items["bar"].configure(fg_color="transparent")
        
        # Exécuter la commande
        command()

    def create_sidebar(self):
        # Sidebar semi-transparente (simulée par une couleur sombre unie ici)
        sidebar = ctk.CTkFrame(self.main_container, width=250, corner_radius=0, fg_color=UCL_COLORS["bg_blue"]) 
        sidebar.grid(row=0, column=0, sticky="nsew")
        
        # Logo / Titre
        ctk.CTkLabel(sidebar, text="CHAMPIONS\nMANAGER", font=("Impact", 28), text_color="white").pack(pady=(40, 50))

        # Boutons de navigation
        self.add_sidebar_btn(sidebar, "ACCUEIL", self.show_dashboard)
        self.add_sidebar_btn(sidebar, "ÉQUIPES", self.show_equipes) 
        self.add_sidebar_btn(sidebar, "COMPÉTITIONS", self.show_competitions)
        
        # Bouton Quitter
        ctk.CTkButton(sidebar, text="QUITTER", fg_color="transparent", border_width=1, border_color=UCL_COLORS["danger"], 
                      hover_color=UCL_COLORS["danger"], command=self.destroy).pack(side="bottom", pady=30, padx=20, fill="x")

    def add_sidebar_btn(self, parent, text, command):
        btn = ctk.CTkButton(parent, text=text, command=command,
                            fg_color="transparent", text_color=UCL_COLORS["silver"], 
                            hover_color=UCL_COLORS["cyan"], 
                            font=("Arial", 16, "bold"), anchor="w", height=50)
        btn.pack(fill="x", padx=10, pady=5)

    def clear_content(self):
        for widget in self.content_area.winfo_children():
            widget.destroy()
            
    def get_leaderboard_preview(self, comp):
        stats = {eid: {"Pts": 0, "Diff": 0} for eid in comp["equipes"]}
        for m in comp["matches"]:
            if m.get("score_domicile") is not None:
                h, a = m["domicile"], m["exterieur"]
                sh, sa = m["score_domicile"], m["score_exterieur"]
                stats[h]["Diff"] += (sh - sa); stats[a]["Diff"] += (sa - sh)
                if sh > sa: stats[h]["Pts"] += 3
                elif sa > sh: stats[a]["Pts"] += 3
                else: stats[h]["Pts"] += 1; stats[a]["Pts"] += 1
        return sorted(stats.items(), key=lambda x: (x[1]["Pts"], x[1]["Diff"]), reverse=True)[:3]
    
    def get_tournament_stats(self, comp):
        """Récupère les stats globales de la compétition"""
        stats_buteurs = {}
        stats_passeurs = {}

        # On récupère tous les matchs (liste plate)
        all_matches = []
        if comp["type"] == "ligue":
            all_matches = comp["matches"]
        else:
            # Pour les tournois, c'est une liste de listes (rounds)
            for rnd in comp["matches"]:
                all_matches.extend([m for m in rnd if m])

        for m in all_matches:
            # Compte les buteurs
            for p in m.get("buteurs", {}).get("domicile", []) + m.get("buteurs", {}).get("exterieur", []):
                stats_buteurs[p] = stats_buteurs.get(p, 0) + 1
            # Compte les passeurs
            for p in m.get("passeurs", {}).get("domicile", []) + m.get("passeurs", {}).get("exterieur", []):
                stats_passeurs[p] = stats_passeurs.get(p, 0) + 1

        # Trie par nombre décroissant
        top_buteurs = sorted(stats_buteurs.items(), key=lambda x: x[1], reverse=True)
        top_passeurs = sorted(stats_passeurs.items(), key=lambda x: x[1], reverse=True)
        
        return top_buteurs, top_passeurs
    
    # ==========================================
    # VUE DASHBOARD
    # ==========================================
    def show_dashboard(self):
        self.clear_content()
        
        # Titre Principal
        ctk.CTkLabel(self.content_area, text="TABLEAU DE BORD", font=FONT_TITLE, text_color="white").pack(anchor="w", pady=(0, 20))

        # --- Configuration de la Grille Principale ---
        grid = ctk.CTkFrame(self.content_area, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        
        # Colonne Gauche (40%) | Colonne Droite (60%)
        grid.columnconfigure(0, weight=2) 
        grid.columnconfigure(1, weight=3)
        grid.rowconfigure(0, weight=1) # Ligne du haut (Hero + Stats)
        grid.rowconfigure(1, weight=1) # Ligne du bas (Actions/Classement)

        if self.data["competitions"]:
            active_comp = self.data["competitions"][-1]
            
            # =================================================================
            # 1. BLOC GAUCHE : CARTE "HÉROS" (Compétition en cours)
            # =================================================================
            hero_card = ctk.CTkFrame(grid, fg_color=UCL_COLORS["bg_blue"], corner_radius=20, 
                                     border_width=2, border_color=UCL_COLORS["cyan"])
            hero_card.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 15), pady=10)
            
            # Contenu Hero
            ctk.CTkLabel(hero_card, text="COMPÉTITION ACTIVE", text_color=UCL_COLORS["cyan"], font=("Arial", 12, "bold")).pack(pady=(30, 5), padx=30, anchor="w")
            ctk.CTkLabel(hero_card, text=active_comp['nom'].upper(), font=("Impact", 42), text_color="white", wraplength=280, justify="left").pack(padx=30, anchor="w")
            ctk.CTkLabel(hero_card, text=f"TYPE: {active_comp['type'].upper()}", font=("Arial", 14), text_color="silver").pack(padx=30, anchor="w")

            # Bouton Jouer (En bas de la carte)
            ctk.CTkButton(hero_card, text="JOUER LE MATCH ▶", font=("Arial", 16, "bold"), 
                          fg_color=UCL_COLORS["cyan"], text_color="#000000", hover_color="white",
                          height=55, corner_radius=27,
                          command=lambda: self.show_competition_detail(active_comp)).pack(side="bottom", fill="x", padx=30, pady=30)

            # =================================================================
            # 2. BLOC DROITE HAUT : TOP BUTEURS (Même style que gauche)
            # =================================================================
            stats_frame = ctk.CTkFrame(grid, fg_color=UCL_COLORS["bg_blue"], corner_radius=20, 
                                       border_width=2, border_color=UCL_COLORS["cyan"])
            stats_frame.grid(row=0, column=1, sticky="nsew", padx=0, pady=(10, 10))
            
            # En-tête Stats
            header_stats = ctk.CTkFrame(stats_frame, fg_color="transparent")
            header_stats.pack(fill="x", padx=20, pady=15)
            ctk.CTkLabel(header_stats, text="🔥 MEILLEURS BUTEURS", font=("Arial", 16, "bold"), text_color="white").pack(side="left")
            
            # Récupération des stats
            # (Note: assure-toi d'avoir ajouté la méthode get_tournament_stats que je t'ai donnée avant)
            try:
                top_buteurs, _ = self.get_tournament_stats(active_comp)
            except AttributeError:
                top_buteurs = [] # Sécurité si la fonction manque

            if top_buteurs:
                # Affichage du Top 3
                for i, (nom, buts) in enumerate(top_buteurs[:3]):
                    row = ctk.CTkFrame(stats_frame, fg_color="transparent")
                    row.pack(fill="x", padx=20, pady=5)
                    
                    # Couleurs médailles
                    color = "#FFD700" if i==0 else "#C0C0C0" if i==1 else "#CD7F32"
                    
                    ctk.CTkLabel(row, text=f"{i+1}", text_color="black", fg_color=color, width=25, height=25, corner_radius=6, font=("Arial", 12, "bold")).pack(side="left", padx=(0, 10))
                    ctk.CTkLabel(row, text=nom, text_color="white", font=("Arial", 15)).pack(side="left")
                    ctk.CTkLabel(row, text=f"{buts}", text_color=UCL_COLORS["cyan"], font=("Impact", 18)).pack(side="right")
            else:
                # État vide stylé
                empty_frame = ctk.CTkFrame(stats_frame, fg_color="transparent")
                empty_frame.pack(expand=True)
                ctk.CTkLabel(empty_frame, text="⚽", font=("Arial", 40)).pack()
                ctk.CTkLabel(empty_frame, text="Aucun but marqué", text_color="gray", font=("Arial", 12)).pack()

            # =================================================================
            # 3. BLOC DROITE BAS : ACTIONS RAPIDES / CLASSEMENT (Même style)
            # =================================================================
            bottom_frame = ctk.CTkFrame(grid, fg_color=UCL_COLORS["bg_blue"], corner_radius=20, 
                                        border_width=2, border_color=UCL_COLORS["cyan"])
            bottom_frame.grid(row=1, column=1, sticky="nsew", padx=0, pady=(0, 10))

            if active_comp["type"] == "ligue":
                # Si Ligue : Afficher le classement
                ctk.CTkLabel(bottom_frame, text="🏆 LEADERBOARD", font=("Arial", 16, "bold"), text_color="white").pack(anchor="w", padx=20, pady=15)
                try:
                    leaders = self.get_leaderboard_preview(active_comp)
                except AttributeError:
                    leaders = []

                if leaders:
                    for eid, s in leaders:
                        row = ctk.CTkFrame(bottom_frame, fg_color="transparent")
                        row.pack(fill="x", padx=20, pady=2)
                        ctk.CTkLabel(row, text=self.get_team_name(eid), text_color="white", font=("Arial", 14)).pack(side="left")
                        ctk.CTkLabel(row, text=f"{s['Pts']} pts", text_color=UCL_COLORS["cyan"], font=("Arial", 14, "bold")).pack(side="right")
                else:
                    ctk.CTkLabel(bottom_frame, text="Saison non débutée", text_color="gray").pack(expand=True)
            
            else:
                # Si Tournoi : Afficher les Actions Rapides (Retravaillées)
                ctk.CTkLabel(bottom_frame, text="ACTIONS RAPIDES", font=("Arial", 16, "bold"), text_color="white").pack(anchor="w", padx=20, pady=15)
                
                btn_grid = ctk.CTkFrame(bottom_frame, fg_color="transparent")
                btn_grid.pack(fill="both", expand=True, padx=20, pady=10)
                
                # Bouton 1 : Créer Équipe
                btn1 = ctk.CTkButton(btn_grid, text="+ CRÉER\nCLUB", font=("Arial", 14, "bold"),
                                     fg_color="transparent", border_width=1, border_color="white", hover_color=UCL_COLORS["cyan"], text_color="white",
                                     command=self.add_equipe_dialog)
                btn1.pack(side="left", fill="both", expand=True, padx=(0, 5))
                
                # Bouton 2 : Gestion
                btn2 = ctk.CTkButton(btn_grid, text="GÉRER\nÉQUIPES", font=("Arial", 14, "bold"),
                                     fg_color="transparent", border_width=1, border_color="white", hover_color=UCL_COLORS["cyan"], text_color="white",
                                     command=self.show_equipes)
                btn2.pack(side="left", fill="both", expand=True, padx=(5, 0))

        else:
            # Si pas de compétition, on affiche l'état vide
            self.create_empty_state()

    def create_empty_state(self):
        # Si pas de compétition, on affiche juste un gros bouton au milieu
        center = ctk.CTkFrame(self.content_area, fg_color="transparent")
        center.pack(expand=True)
        ctk.CTkLabel(center, text="Bienvenue dans FC Manager", font=ctk.CTkFont(size=30, weight="bold")).pack(pady=20)
        ctk.CTkButton(center, text="Créer une Compétition", fg_color=FC_COLORS["lime"], text_color="black", 
                      width=200, height=50, font=ctk.CTkFont(weight="bold"),
                      command=self.show_competitions).pack()

    def create_big_menu_button(self, parent, title, subtitle, color, command):
        btn = ctk.CTkButton(
            parent,
            text=f"{title}\n\n{subtitle}",
            command=command,
            fg_color=color,
            hover_color=color, # Tu peux foncer un peu la couleur manuellement si tu veux
            font=ctk.CTkFont(size=24, weight="bold"),
            corner_radius=20
        )
        return btn

    def show_autres_menu(self):
        # Affiche un sous-menu pour gérer les équipes et compétitions
        self.clear_content()
        ctk.CTkButton(self.content_area, text="< Retour Accueil", command=self.show_dashboard, fg_color="transparent", border_width=1).pack(anchor="w", padx=20, pady=20)
        
        ctk.CTkLabel(self.content_area, text="GESTION & CRÉATION", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=20)
        
        grid = ctk.CTkFrame(self.content_area, fg_color="transparent")
        grid.pack(pady=20)
        
        ctk.CTkButton(grid, text="Gérer les Équipes / Joueurs", width=300, height=60, font=ctk.CTkFont(size=18), 
                      command=self.show_equipes).grid(row=0, column=0, padx=20, pady=20)
        
        ctk.CTkButton(grid, text="Gérer les Compétitions", width=300, height=60, font=ctk.CTkFont(size=18), 
                      command=self.show_competitions).grid(row=0, column=1, padx=20, pady=20)

    def create_stat_card(self, parent, title, value, icon):
        card = ctk.CTkFrame(parent, fg_color=COLORS["card"], corner_radius=15, border_width=1, border_color="#475569")
        ctk.CTkLabel(card, text=icon, font=ctk.CTkFont(size=40)).pack(pady=(20, 5))
        ctk.CTkLabel(card, text=value, font=ctk.CTkFont(size=24, weight="bold"), text_color="white").pack()
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=14), text_color=COLORS["text_dim"]).pack(pady=(0, 20))
        return card

    # ==========================================
    # VUE ÉQUIPES
    # ==========================================
    def show_equipes(self):
        self.clear_content()
        
        # Header + Recherche
        top_bar = ctk.CTkFrame(self.content_area, fg_color="transparent")
        top_bar.pack(fill="x", padx=30, pady=30)
        
        ctk.CTkLabel(top_bar, text="Gestion des Équipes", font=ctk.CTkFont(size=26, weight="bold")).pack(side="left")
        
        ctk.CTkButton(top_bar, text="+ Nouvelle Équipe", command=self.add_equipe_dialog, fg_color=COLORS["success"]).pack(side="right")

        # Scrollable Area
        self.teams_scroll = ctk.CTkScrollableFrame(self.content_area, fg_color="transparent")
        self.teams_scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        self.refresh_teams_list()

    def refresh_teams_list(self):
        for widget in self.teams_scroll.winfo_children(): widget.destroy()
        
        # Grid layout for cards
        self.teams_scroll.grid_columnconfigure(0, weight=1)
        self.teams_scroll.grid_columnconfigure(1, weight=1)

        for idx, equipe in enumerate(self.data["equipes"]):
            self.create_team_card(self.teams_scroll, equipe, idx).grid(row=idx//2, column=idx%2, sticky="ew", padx=10, pady=10)

    def create_team_card(self, parent, team, index):
        card = ctk.CTkFrame(parent, fg_color=COLORS["card"], corner_radius=12, border_width=2, border_color="#475569")
        
        # Header Card
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(header, text=team["nom"], font=ctk.CTkFont(size=18, weight="bold"), text_color=COLORS["accent"]).pack(side="left")
        ctk.CTkLabel(header, text=f"{len(team['joueurs'])} Joueurs", text_color="gray").pack(side="right")
        
        # Actions
        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.pack(fill="x", padx=15, pady=(0, 15))
        
        ctk.CTkButton(actions, text="Modifier", width=80, height=25, fg_color="transparent", border_width=1, border_color=COLORS["accent"], 
                      command=lambda i=index: self.edit_equipe_dialog(i)).pack(side="left", padx=5)
        
        ctk.CTkButton(actions, text="Supprimer", width=80, height=25, fg_color="transparent", border_width=1, border_color=COLORS["danger"], text_color=COLORS["danger"],
                      command=lambda i=index: self.delete_equipe(i)).pack(side="right", padx=5)
        
        return card

    # ... (Logique d'ajout/modif équipe simplifiée pour la brièveté, mais à insérer ici avec des popups Toplevel stylés) ...
    def add_equipe_dialog(self):
        # Pour faire simple, j'utilise simpledialog ici, mais l'idéal est un Toplevel custom
        # Ici on réutilise la logique de ton code original mais "nettoyée"
        self.edit_equipe_ui(None)

    def edit_equipe_dialog(self, index):
        self.edit_equipe_ui(index)

    def edit_equipe_ui(self, index):
        # Création d'une fenêtre modale propre
        win = ctk.CTkToplevel(self)
        win.title("Éditeur d'Équipe")
        win.geometry("500x600")
        win.grab_set()
        
        is_edit = index is not None
        team_data = self.data["equipes"][index] if is_edit else {"nom": "", "joueurs": []}
        temp_joueurs = list(team_data["joueurs"]) # copie

        ctk.CTkLabel(win, text="Nom de l'équipe").pack(pady=5)
        name_entry = ctk.CTkEntry(win)
        name_entry.insert(0, team_data["nom"])
        name_entry.pack(pady=5)

        # Liste joueurs scrollable
        lbl = ctk.CTkLabel(win, text="Joueurs")
        lbl.pack(pady=5)
        
        j_scroll = ctk.CTkScrollableFrame(win, height=300)
        j_scroll.pack(fill="x", padx=10)

        def refresh_j():
            for w in j_scroll.winfo_children(): w.destroy()
            for j in temp_joueurs:
                f = ctk.CTkFrame(j_scroll, fg_color="#444")
                f.pack(fill="x", pady=2)
                ctk.CTkLabel(f, text=f"{j['nom']} ({j.get('position','?')}) - {j['note']}").pack(side="left", padx=5)
                # Bouton suppr
                ctk.CTkButton(f, text="X", width=30, fg_color="red", command=lambda x=j: remove_j(x)).pack(side="right")

        def remove_j(j):
            temp_joueurs.remove(j)
            refresh_j()

        refresh_j()

        # Add Joueur simple
        add_frame = ctk.CTkFrame(win)
        add_frame.pack(pady=10)
        jn = ctk.CTkEntry(add_frame, placeholder_text="Nom", width=100); jn.pack(side="left", padx=2)
        jp = ctk.CTkEntry(add_frame, placeholder_text="Pos", width=60); jp.pack(side="left", padx=2)
        jno = ctk.CTkEntry(add_frame, placeholder_text="Note", width=50); jno.pack(side="left", padx=2)
        
        def add_j_action():
            if jn.get():
                try: note = int(jno.get())
                except: note=75
                temp_joueurs.append({"nom": jn.get(), "position": jp.get(), "note": note})
                jn.delete(0,"end"); refresh_j()
        
        ctk.CTkButton(add_frame, text="+", width=40, command=add_j_action).pack(side="left", padx=2)

        def save():
            nom = name_entry.get()
            if not nom: return
            new_data = {"id": team_data.get("id", len(self.data["equipes"])+1), "nom": nom, "joueurs": temp_joueurs}
            if is_edit:
                self.data["equipes"][index] = new_data
            else:
                self.data["equipes"].append(new_data)
            save_data(self.data)
            self.refresh_teams_list()
            win.destroy()

        ctk.CTkButton(win, text="Sauvegarder", fg_color=COLORS["success"], command=save).pack(pady=10)

    def delete_equipe(self, index):
        if messagebox.askyesno("Confirmer", "Supprimer cette équipe ?"):
            del self.data["equipes"][index]
            save_data(self.data)
            self.refresh_teams_list()

    # ==========================================
    # VUE COMPÉTITIONS
    # ==========================================
    def show_competitions(self):
        self.clear_content()
        
        top_bar = ctk.CTkFrame(self.content_area, fg_color="transparent")
        top_bar.pack(fill="x", padx=30, pady=30)
        ctk.CTkLabel(top_bar, text="Compétitions", font=ctk.CTkFont(size=26, weight="bold")).pack(side="left")
        ctk.CTkButton(top_bar, text="+ Nouvelle Compétition", command=self.create_comp_dialog, fg_color=COLORS["accent"]).pack(side="right")

        self.comp_scroll = ctk.CTkScrollableFrame(self.content_area, fg_color="transparent")
        self.comp_scroll.pack(fill="both", expand=True, padx=20)
        self.refresh_comp_list()

    def refresh_comp_list(self):
        for w in self.comp_scroll.winfo_children(): w.destroy()
        
        for c in self.data["competitions"]:
            frame = ctk.CTkFrame(self.comp_scroll, fg_color=COLORS["card"], corner_radius=10)
            frame.pack(fill="x", pady=5, padx=5)
            
            ctk.CTkLabel(frame, text=c["nom"], font=ctk.CTkFont(size=16, weight="bold")).pack(side="left", padx=15, pady=15)
            ctk.CTkLabel(frame, text=c["type"].upper(), text_color=COLORS["accent"]).pack(side="left", padx=5)
            
            ctk.CTkButton(frame, text="Ouvrir", width=100, command=lambda x=c: self.show_competition_detail(x)).pack(side="right", padx=10)
            ctk.CTkButton(frame, text="🗑", width=40, fg_color=COLORS["danger"], command=lambda x=c: self.delete_comp(x)).pack(side="right", padx=5)

    def delete_comp(self, comp):
        if messagebox.askyesno("Confirmer", "Supprimer ?"):
            self.data["competitions"] = [c for c in self.data["competitions"] if c["id"] != comp["id"]]
            save_data(self.data)
            self.refresh_comp_list()

    def create_comp_dialog(self):
        # Fenêtre simple de création
        win = ctk.CTkToplevel(self)
        win.title("Créer Compétition")
        win.geometry("400x500")
        
        # === CORRECTIF : FORCER LA FENÊTRE AU PREMIER PLAN ===
        win.attributes("-topmost", True) # Toujours au-dessus
        win.lift()                       # Monter visuellement
        win.focus_force()                # Donner le focus clavier
        win.grab_set()                   # Bloquer la fenêtre derrière
        # =====================================================
        
        ctk.CTkLabel(win, text="Nom").pack(pady=5)
        entry = ctk.CTkEntry(win); entry.pack()
        
        type_var = ctk.StringVar(value="ligue")
        ctk.CTkOptionMenu(win, values=["ligue", "tournoi"], variable=type_var).pack(pady=10)
        
        ar_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(win, text="Matchs Aller-Retour", variable=ar_var).pack(pady=5)
        
        lbl = ctk.CTkLabel(win, text="Sélection Équipes:"); lbl.pack(pady=5)
        scroll = ctk.CTkScrollableFrame(win, height=200)
        scroll.pack(fill="x", padx=10)
        
        selected = []
        for e in self.data["equipes"]:
            var = ctk.BooleanVar()
            ctk.CTkCheckBox(scroll, text=e["nom"], variable=var, 
                            command=lambda v=var, eid=e["id"]: selected.append(eid) if v.get() else selected.remove(eid)).pack(anchor="w")

        def create():
            if not entry.get() or len(selected) < 2: return
            matches = []
            if type_var.get() == "ligue":
                matches = generate_league_schedule(selected, ar_var.get())
            else:
                matches = generate_tournament_tree_double(selected) if ar_var.get() else generate_tournament_tree(selected)
            
            new_c = {"id": len(self.data["competitions"])+1, "nom": entry.get(), "type": type_var.get(), "equipes": selected, "matches": matches}
            self.data["competitions"].append(new_c)
            save_data(self.data)
            win.destroy()
            self.refresh_comp_list()
            # Si on veut ouvrir direct la nouvelle compète, on peut décommenter :
            # self.show_competition_detail(new_c)
            
        ctk.CTkButton(win, text="Créer", fg_color=COLORS["success"], command=create).pack(pady=20)
    # ==========================================
    # DÉTAILS COMPÉTITION (Le coeur du jeu)
    # ==========================================
    def show_competition_detail(self, comp):
        self.clear_content()
        
        # --- HEADER ---
        head = ctk.CTkFrame(self.content_area, fg_color="transparent")
        head.pack(fill="x", pady=(0, 20))
        
        ctk.CTkButton(head, text="< ACCUEIL", width=100, fg_color="transparent", border_width=1, border_color="white", 
                      command=self.show_dashboard).pack(side="left")
        
        ctk.CTkLabel(head, text=comp["nom"].upper(), font=FONT_TITLE, text_color="white").pack(side="left", padx=20)
        ctk.CTkLabel(head, text=comp["type"].upper(), font=("Arial", 12, "bold"), text_color=UCL_COLORS["cyan"]).pack(side="left", pady=10)

        # --- SÉLECTION DU MODE D'AFFICHAGE ---
        if comp["type"] == "ligue":
            # Affichage classique par Onglets pour les championnats
            self.render_league_view(comp)
        else:
            # NOUVEL AFFICHAGE "MENU TOURNOI"
            self.render_tournament_view(comp)
            
    # =========================================================
    # VUE SPÉCIFIQUE TOURNOI (MENU PAR TOURS)
    # =========================================================
    def render_tournament_view(self, comp):
        # 1. Barre de Navigation (Tours)
        nav_frame = ctk.CTkScrollableFrame(self.content_area, orientation="horizontal", height=70, fg_color="transparent")
        nav_frame.pack(fill="x", pady=(0, 20))
        
        rounds = comp["matches"]
        total_rounds = len(rounds)
        
        # Création des boutons pour chaque tour
        for i, rnd in enumerate(rounds):
            round_name = get_round_name(i, total_rounds).upper()
            
            # On vérifie si c'est le tour actuel (celui avec des matchs non joués)
            is_active = False
            for m in rnd:
                if m["score_aller"][0] is None or (m.get("score_retour") and m["score_retour"][0] is None):
                    is_active = True
                    break
            
            color = UCL_COLORS["cyan"] if is_active else "gray"
            fg = UCL_COLORS["bg_blue"] if is_active else "transparent"
            
            btn = ctk.CTkButton(nav_frame, text=round_name, 
                                font=("Impact", 16),
                                fg_color=fg, 
                                border_width=2,
                                border_color=color,
                                text_color="white",
                                width=150, height=40,
                                command=lambda r_idx=i: self.show_round_matches(comp, r_idx))
            btn.pack(side="left", padx=10)

        # 2. Zone Contenu (On affichera la liste ici)
        self.match_display_area = ctk.CTkScrollableFrame(self.content_area, fg_color="transparent")
        self.match_display_area.pack(fill="both", expand=True)
        
        # Afficher le premier tour par défaut
        self.show_round_matches(comp, 0)

    def show_round_matches(self, comp, round_idx):
        # Nettoyer la zone
        for widget in self.match_display_area.winfo_children():
            widget.destroy()
            
        matches = comp["matches"][round_idx]
        round_name_base = get_round_name(round_idx, len(comp["matches"]))
        
        # Titre
        ctk.CTkLabel(self.match_display_area, text=f"PROGRAMME - {round_name_base.upper()}", 
                     font=("Arial", 20, "bold"), text_color=UCL_COLORS["cyan"]).pack(pady=20)

        for i, m in enumerate(matches):
            if not isinstance(m, dict): continue
            
            # --- BANNIÈRE DE MATCH ---
            # On rend le cadre cliquable (via un bouton invisible par dessus ou en mettant le bouton partout)
            card = ctk.CTkFrame(self.match_display_area, fg_color=UCL_COLORS["bg_blue"], corner_radius=15, 
                                border_width=2, border_color="#333")
            card.pack(fill="x", pady=10, padx=50)
            
            dom = self.get_team_name(m["domicile"])
            ext = self.get_team_name(m["exterieur"])
            
            # Layout Intérieur : MATCH 1 | EQUIPE A vs EQUIPE B | BOUTON VOIR
            card.columnconfigure(0, weight=1)
            card.columnconfigure(1, weight=3)
            card.columnconfigure(2, weight=1)
            
            # Label "Match X"
            ctk.CTkLabel(card, text=f"{round_name_base} {i+1}".upper(), 
                         font=("Arial", 12, "bold"), text_color="gray").grid(row=0, column=0, padx=20, pady=20)
            
            # Affiche "REAL MADRID vs MAN CITY"
            mid_frame = ctk.CTkFrame(card, fg_color="transparent")
            mid_frame.grid(row=0, column=1)
            ctk.CTkLabel(mid_frame, text=f"{dom}   vs   {ext}", font=("Impact", 24), text_color="white").pack()
            
            # Bouton "OUVRIR" (C'est lui qui lance l'affiche géante)
            ctk.CTkButton(card, text="OUVRIR L'AFFICHE ➜", 
                          font=("Arial", 14, "bold"), fg_color=UCL_COLORS["cyan"], text_color="black",
                          # CLIC ICI -> Lance l'affiche géante
                          command=lambda match=m: self.open_match_poster(match, comp, round_idx)).grid(row=0, column=2, padx=20)

    # Petit wrapper pour rafraichir la vue spécifique tournoi après match
    def play_match_wrapper_refresh(self, match, comp, round_idx):
        self.play_match_wrapper(match, comp) # Joue le match (logique existante)
        self.show_round_matches(comp, round_idx) # Rafraichit l'affichage du round
        
        
    def open_match_poster(self, match, comp, round_idx):
        self.clear_content() # On efface tout le dashboard pour passer en mode "Focus Match"
        
        dom = self.get_team_name(match["domicile"])
        ext = self.get_team_name(match["exterieur"])
        
        # --- DÉTECTION DE L'ÉTAT (Aller ou Retour ?) ---
        match_label = "MATCH ALLER"
        is_simulatable = False
        
        if match["score_aller"][0] is None:
            match_label = "MATCH ALLER"
            is_simulatable = True
        elif "score_retour" in match and match["score_retour"] is not None:
            if match["score_retour"][0] is None:
                match_label = "MATCH RETOUR"
                is_simulatable = True
            else:
                match_label = "MATCH TERMINÉ"
        else:
            # Match sec (Finale)
            if match["score_aller"][0] is not None: match_label = "TERMINÉ"
            else: is_simulatable = True

        # =================================================
        # ZONE CENTRALE : BOUTON SIMULATION (EN HAUT)
        # =================================================
        
        # Bouton Retour (Petit, en haut à gauche)
        ctk.CTkButton(self.content_area, text="< RETOUR LISTE", fg_color="transparent", border_width=1, border_color="white",
                      command=lambda: self.show_competition_detail(comp)).pack(anchor="w", padx=20, pady=20)

        # Cadre Principal Centré
        poster = ctk.CTkFrame(self.content_area, fg_color="transparent")
        poster.pack(expand=True, fill="both", padx=50, pady=20)
        
        # 1. LE BOUTON D'ACTION (En haut, centré, gros)
        if is_simulatable:
            sim_btn = ctk.CTkButton(poster, text=f"▶ SIMULER {match_label} ◀", 
                                    font=("Impact", 24), 
                                    fg_color=UCL_COLORS["cyan"], text_color="black", hover_color="white",
                                    height=80, width=400, corner_radius=40,
                                    # Action : Simuler puis revenir sur cette affiche pour voir le score
                                    command=lambda: self.play_match_poster_wrapper(match, comp, round_idx))
            sim_btn.pack(pady=(0, 50))
        else:
            ctk.CTkLabel(poster, text="RÉSULTAT FINAL", font=("Arial", 20, "bold"), text_color="gray").pack(pady=(0, 20))

        # 2. L'AFFICHE VS (En énorme)
        vs_frame = ctk.CTkFrame(poster, fg_color=UCL_COLORS["bg_blue"], border_width=4, border_color=UCL_COLORS["cyan"], corner_radius=30)
        vs_frame.pack(fill="x", ipady=50)
        
        vs_frame.columnconfigure(0, weight=1); vs_frame.columnconfigure(1, weight=0); vs_frame.columnconfigure(2, weight=1)
        
        # Domicile
        ctk.CTkLabel(vs_frame, text=dom, font=("Impact", 60), text_color="white").grid(row=0, column=0)
        
        # Scores (si joués)
        s_a = match["score_aller"]
        s_r = match.get("score_retour", [None, None])
        
        display_score = "VS"
        if s_a[0] is not None:
            if s_r[0] is not None:
                display_score = f"{s_a[0]}-{s_a[1]}\n({s_r[0]}-{s_r[1]})" # Aller en haut, Retour entre parenthèses
            else:
                display_score = f"{s_a[0]} - {s_a[1]}"
        
        ctk.CTkLabel(vs_frame, text=display_score, font=("Arial", 40, "bold"), text_color=UCL_COLORS["cyan"]).grid(row=0, column=1, padx=20)
        
        # Extérieur
        ctk.CTkLabel(vs_frame, text=ext, font=("Impact", 60), text_color="white").grid(row=0, column=2)

    # Petit wrapper pour rafraîchir l'affiche après simulation
    def play_match_poster_wrapper(self, match, comp, round_idx):
        self.play_match_wrapper(match, comp) # Ta logique de simulation
        self.open_match_poster(match, comp, round_idx) # On reste sur l'affiche pour voir le résultat !
    
    
    def render_league_view(self, comp):
        # Tabs classiques
        tabs = ctk.CTkTabview(self.content_area, fg_color="transparent", 
                              segmented_button_selected_color=UCL_COLORS["cyan"], 
                              segmented_button_selected_hover_color=UCL_COLORS["cyan"])
        tabs.pack(fill="both", expand=True)
        tabs.add("MATCHS"); tabs.add("CLASSEMENT"); tabs.add("STATS")

        self.render_matches_tab(tabs.tab("MATCHS"), comp)
        self.render_league_table(tabs.tab("CLASSEMENT"), comp)
        self.render_stats_tab(tabs.tab("STATS"), comp)

    # Petite fonction helper pour afficher les matchs (copie ton code de boucle 'for m in matches' ici)
    def render_matches_tab(self, parent, comp):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True)
        # ... (Insère ici ta boucle 'for m in all_matches_flat' que tu avais avant) ...
        # ... C'est juste pour alléger la fonction principale ...
        # Si tu préfères, laisse le code directement dans show_competition_detail comme avant.
        # Mais assure-toi d'utiliser self.play_match_wrapper pour le bouton JOUER.
        
        # COPIE-COLLE TA BOUCLE D'AFFICHAGE DE MATCH ICI
        all_matches_flat = []
        if comp["type"] == "ligue":
            all_matches_flat = comp["matches"]
        else:
            for rnd in comp["matches"]:
                all_matches_flat.extend([m for m in rnd if m])

        for m in all_matches_flat:
             # ... Ton code d'affichage de carte de match ...
             # ... Assure toi que le bouton JOUER appelle: command=lambda match=m: self.play_match_wrapper(match, comp)
             # ... Assure toi que le bouton RESUME appelle: command=lambda match=m: self.show_match_summary(match, ...)
             pass 
             # (J'ai mis 'pass' pour ne pas spammer, mais remets ton bloc de code ici)
             # Pour la version complète, regarde mon message précédent, c'est le même code.
             # Si tu veux je peux te le redonner en entier, dis le moi.
             
             # IMPORTANT: Je te redonne juste le bloc de la boucle pour être sûr:
        for m in all_matches_flat:
            if not isinstance(m, dict): continue
            dom_id, ext_id = m.get("domicile"), m.get("exterieur")
            if dom_id is None or ext_id is None: continue 
            
            dom_name = self.get_team_name(dom_id)
            ext_name = self.get_team_name(ext_id)
            
            score_txt = "- vs -"
            is_played = False
            
            if "score_domicile" in m and m["score_domicile"] is not None:
                score_txt = f"{m['score_domicile']} - {m['score_exterieur']}"
                is_played = True
            elif "score_aller" in m:
                s_a = m["score_aller"]
                s_r = m.get("score_retour")
                if s_r: score_txt = f"{s_a[0]}-{s_a[1]} / {s_r[0]}-{s_r[1]}"; is_played = (s_a[0] is not None and s_r[0] is not None)
                else: score_txt = f"{s_a[0]}-{s_a[1]}"; is_played = (s_a[0] is not None)

            mf = ctk.CTkFrame(scroll, fg_color="#1e293b" if not is_played else "#0f172a", corner_radius=10)
            mf.pack(fill="x", pady=5, padx=5)
            
            ctk.CTkLabel(mf, text=f"{dom_name}   {score_txt}   {ext_name}", font=ctk.CTkFont(size=14, weight="bold")).pack(side="left", padx=20)
            
            if not is_played:
                ctk.CTkButton(mf, text="JOUER", width=80, fg_color=COLORS["success"], 
                              command=lambda match=m: self.play_match_wrapper(match, comp)).pack(side="right", padx=10)
            else:
                 ctk.CTkButton(mf, text="📄", width=40, fg_color="transparent", border_width=1, 
                              command=lambda match=m: self.show_match_summary(match, dom_name, ext_name)).pack(side="right", padx=10)

    def render_stats_tab(self, parent, comp):
        # 1. Agréger les données de tous les matchs
        stats_buteurs = {}
        stats_passeurs = {}

        # Récupérer tous les matchs (à plat)
        all_matches = []
        if comp["type"] == "ligue":
            all_matches = comp["matches"]
        else:
            for rnd in comp["matches"]:
                all_matches.extend([m for m in rnd if m])

        for m in all_matches:
            # Buteurs
            for p in m.get("buteurs", {}).get("domicile", []) + m.get("buteurs", {}).get("exterieur", []):
                stats_buteurs[p] = stats_buteurs.get(p, 0) + 1
            # Passeurs
            for p in m.get("passeurs", {}).get("domicile", []) + m.get("passeurs", {}).get("exterieur", []):
                stats_passeurs[p] = stats_passeurs.get(p, 0) + 1

        # Trier (Le plus grand d'abord)
        top_buteurs = sorted(stats_buteurs.items(), key=lambda x: x[1], reverse=True)[:10] # Top 10
        top_passeurs = sorted(stats_passeurs.items(), key=lambda x: x[1], reverse=True)[:10] # Top 10

        # 2. Création de l'interface (2 colonnes)
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_columnconfigure(1, weight=1)

        # --- COLONNE BUTEURS ---
        frame_b = ctk.CTkFrame(parent, fg_color="transparent")
        frame_b.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        ctk.CTkLabel(frame_b, text="👟 MEILLEURS BUTEURS", font=ctk.CTkFont(size=16, weight="bold"), text_color="#3b82f6").pack(pady=(0, 10))
        
        self.create_leaderboard_table(frame_b, top_buteurs, "Buts")

        # --- COLONNE PASSEURS ---
        frame_p = ctk.CTkFrame(parent, fg_color="transparent")
        frame_p.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)

        ctk.CTkLabel(frame_p, text="🎯 MEILLEURS PASSEURS", font=ctk.CTkFont(size=16, weight="bold"), text_color="#22c55e").pack(pady=(0, 10))
        
        self.create_leaderboard_table(frame_p, top_passeurs, "Passes")

    def create_leaderboard_table(self, parent, data, suffix):
        if not data:
            ctk.CTkLabel(parent, text="Aucune donnée", text_color="gray").pack()
            return

        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        for i, (nom, count) in enumerate(data, 1):
            # Couleurs pour le podium
            color = "#1e293b" # Default
            text_col = "white"
            if i == 1: color = "#FFD700"; text_col="black" # Or
            elif i == 2: color = "#C0C0C0"; text_col="black" # Argent
            elif i == 3: color = "#CD7F32"; text_col="black" # Bronze

            card = ctk.CTkFrame(scroll, fg_color=color, corner_radius=8)
            card.pack(fill="x", pady=2)
            
            ctk.CTkLabel(card, text=f"{i}.", width=30, text_color=text_col, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
            ctk.CTkLabel(card, text=nom, text_color=text_col).pack(side="left", padx=5)
            ctk.CTkLabel(card, text=f"{count} {suffix}", text_color=text_col, font=ctk.CTkFont(weight="bold")).pack(side="right", padx=10)
            
    def render_league_table(self, parent, comp):
        # Calcul (repris de ton code)
        stats = {eid: {"MJ":0,"Pts":0,"Diff":0} for eid in comp["equipes"]}
        for m in comp["matches"]:
            if m["score_domicile"] is not None:
                h, a = m["domicile"], m["exterieur"]
                s_h, s_a = m["score_domicile"], m["score_exterieur"]
                stats[h]["MJ"]+=1; stats[a]["MJ"]+=1
                stats[h]["Diff"]+=(s_h-s_a); stats[a]["Diff"]+=(s_a-s_h)
                if s_h > s_a: stats[h]["Pts"]+=3
                elif s_a > s_h: stats[a]["Pts"]+=3
                else: stats[h]["Pts"]+=1; stats[a]["Pts"]+=1
        
        sorted_teams = sorted(stats.items(), key=lambda x: (x[1]["Pts"], x[1]["Diff"]), reverse=True)

        # Header Table
        headers = ["#", "Équipe", "MJ", "Diff", "PTS"]
        h_frame = ctk.CTkFrame(parent, fg_color=COLORS["sidebar"], height=40)
        h_frame.pack(fill="x", pady=(10,0))
        for i, h in enumerate(headers):
            ctk.CTkLabel(h_frame, text=h, font=ctk.CTkFont(weight="bold"), width=50 if i!=1 else 200).pack(side="left", padx=5, expand=(i==1))

        # Rows
        for rank, (eid, s) in enumerate(sorted_teams, 1):
            row_color = "#1e293b" if rank % 2 == 0 else "#0f172a"
            row = ctk.CTkFrame(parent, fg_color=row_color, corner_radius=5)
            row.pack(fill="x", pady=2)
            
            vals = [str(rank), self.get_team_name(eid), str(s["MJ"]), str(s["Diff"]), str(s["Pts"])]
            for i, v in enumerate(vals):
                lbl_color = COLORS["accent"] if i == 4 else "white"
                ctk.CTkLabel(row, text=v, width=50 if i!=1 else 200, text_color=lbl_color).pack(side="left", padx=5, expand=(i==1))

    def render_bracket(self, parent, comp):
        scroll = ctk.CTkScrollableFrame(parent, orientation="horizontal", fg_color="transparent")
        scroll.pack(fill="both", expand=True)
        
        rounds = comp["matches"]
        for i, rnd in enumerate(rounds):
            col = ctk.CTkFrame(scroll, fg_color="transparent", width=200)
            col.pack(side="left", fill="y", padx=10)
            
            ctk.CTkLabel(col, text=get_round_name(i, len(rounds)), font=ctk.CTkFont(weight="bold"), text_color=COLORS["accent"]).pack(pady=10)
            
            # Spacer pour centrer verticalement selon le tour (tour 1 serré, tour 2 espacé...)
            spacer_height = (2**i) * 20
            
            for m in rnd:
                ctk.CTkFrame(col, height=spacer_height, fg_color="transparent").pack() # Top spacer
                
                card = ctk.CTkFrame(col, fg_color=COLORS["card"], border_width=1, border_color="#555")
                card.pack(fill="x", pady=5)
                
                d = self.get_team_name(m.get("domicile")) if isinstance(m, dict) else "Wait"
                e = self.get_team_name(m.get("exterieur")) if isinstance(m, dict) else "Wait"
                
                ctk.CTkLabel(card, text=f"{d}\n{e}", font=ctk.CTkFont(size=11)).pack(pady=5, padx=10)
                
                ctk.CTkFrame(col, height=spacer_height, fg_color="transparent").pack() # Bottom spacer

    # ==========================================
    # LOGIQUE MATCH SIMULATION (WRAPPER)
    # ==========================================
    def play_match_wrapper(self, match, comp):
        # === 1. ANALYSE ET INITIALISATION ===
        is_league = "score_domicile" in match
        play_aller = False
        play_retour = False
        winner_id = None
        
        # Détermine quel match on joue (Aller ou Retour)
        if is_league:
            if match["score_domicile"] is not None:
                messagebox.showinfo("Info", "Match déjà joué !"); return
            play_aller = True
        else:
            # Logique Tournoi
            if match["score_aller"][0] is None:
                play_aller = True
            elif "score_retour" in match and match["score_retour"] is not None:
                if match["score_retour"][0] is None:
                    play_retour = True
                else:
                    return # Tout déjà joué
            else:
                return # Match simple déjà joué

        # === 2. SIMULATION DU SCORE ===
        # (Scores aléatoires basiques pour l'exemple)
        s_home = random.randint(0, 4)
        s_away = random.randint(0, 3)

        # === 3. APPLICATION DES SCORES ===
        if play_aller:
            if is_league:
                match["score_domicile"] = s_home
                match["score_exterieur"] = s_away
            else:
                match["score_aller"] = [s_home, s_away]
                
                # Si match sec (Finale ou tournoi simple), on désigne le vainqueur tout de suite
                if "score_retour" not in match:
                    # Gestion égalité match sec (Prolongation forcée)
                    if s_home == s_away:
                        if random.random() > 0.5: s_home += 1; match["score_aller"][0] = s_home
                        else: s_away += 1; match["score_aller"][1] = s_away
                    
                    # Définir le vainqueur
                    winner_id = match["domicile"] if s_home > s_away else match["exterieur"]

            # Stats Aller
            bd, pd = self.generate_match_stats(match["domicile"], s_home)
            be, pe = self.generate_match_stats(match["exterieur"], s_away)
            match["buteurs"] = {"domicile": bd, "exterieur": be}
            match["passeurs"] = {"domicile": pd, "exterieur": pe}

        elif play_retour:
            match["score_retour"] = [s_home, s_away]
            
            # --- CALCUL DU VAINQUEUR (CUMULÉ) ---
            # Aller : Dom vs Ext. Retour : Ext (s_home) vs Dom (s_away)
            buts_dom_total = match["score_aller"][0] + s_away
            buts_ext_total = match["score_aller"][1] + s_home
            
            if buts_dom_total == buts_ext_total:
                # Tirs au but simulés (simple : pile ou face)
                if random.random() > 0.5: buts_dom_total += 1
                else: buts_ext_total += 1
            
            winner_id = match["domicile"] if buts_dom_total > buts_ext_total else match["exterieur"]

            # Stats Retour (Ajout aux listes existantes)
            be2, pe2 = self.generate_match_stats(match["exterieur"], s_home)
            bd2, pd2 = self.generate_match_stats(match["domicile"], s_away)
            match["buteurs"]["exterieur"].extend(be2)
            match["passeurs"]["exterieur"].extend(pe2)
            match["buteurs"]["domicile"].extend(bd2)
            match["passeurs"]["domicile"].extend(pd2)

        # === 4. PROPAGATION DU VAINQUEUR (Le Correctif TBD) ===
        if not is_league and winner_id is not None:
            # On cherche où est ce match dans l'arbre pour remplir le suivant
            for r_idx, rnd in enumerate(comp["matches"]):
                if match in rnd:
                    # S'il y a un tour suivant
                    if r_idx + 1 < len(comp["matches"]):
                        next_round = comp["matches"][r_idx + 1]
                        current_match_idx = rnd.index(match)
                        next_match_idx = current_match_idx // 2
                        
                        target_match = next_round[next_match_idx]
                        
                        # Si l'index est pair, on va en 'domicile', sinon 'exterieur'
                        if current_match_idx % 2 == 0:
                            target_match["domicile"] = winner_id
                        else:
                            target_match["exterieur"] = winner_id
                    break

        # === 5. SAUVEGARDE ET INTERFACE ===
        save_data(self.data)
        
        d_name = self.get_team_name(match["domicile"])
        e_name = self.get_team_name(match["exterieur"])
        
        self.show_match_summary(match, d_name, e_name)
        self.show_competition_detail(comp)

    def play_tournament_match_logic(self, match, comp):
        # Ta logique existante simplifiée
        str_dom, str_ext = 75, 75 # Placeholder force
        
        has_retour = match.get("score_retour") is not None
        
        if match["score_aller"][0] is None:
            match["score_aller"] = [random.randint(0,3), random.randint(0,3)]
            if not has_retour and match["score_aller"][0] == match["score_aller"][1]:
                 match["score_aller"][0] += 1 # Pas de nul en match sec
        elif has_retour and match["score_retour"][0] is None:
            match["score_retour"] = [random.randint(0,3), random.randint(0,3)]
            
        # Propagation (Version simplifiée)
        # ... Ta logique de propagation doit être ici ...
        # (Je ne la réécris pas tout entière pour ne pas dépasser la longueur, mais réintègre ton `play_tournament_match` ici)
        # Pour faire fonctionner la démo, je force juste la sauvegarde :
        
        # Propagation factice pour démo UI :
        winner_id = match["domicile"] # Toujours domicile gagne pour test UI
        rounds = comp["matches"]
        # Trouver le next match (logique simplifiée)
        # ...
    # ==========================================
    # LOGIQUE STATISTIQUES & SIMULATION
    # ==========================================
    
    def generate_match_stats(self, team_id, goals_count):
        """ Génère une liste de buteurs et passeurs basée sur les joueurs de l'équipe """
        if goals_count == 0:
            return [], []

        # Récupérer l'équipe
        team = next((e for e in self.data["equipes"] if e["id"] == team_id), None)
        if not team or not team["joueurs"]:
            return [f"Joueur {team['nom']}"] * goals_count, []

        players = team["joueurs"]
        
        # Poids pour le tirage au sort
        weights_goals = []
        weights_assists = []
        
        for p in players:
            pos = p.get("position", "").lower()
            # Poids Buteurs
            if "att" in pos or "bu" in pos or "avg" in pos: w_g = 50
            elif "mil" in pos or "mc" in pos or "moc" in pos: w_g = 20
            elif "def" in pos: w_g = 5
            else: w_g = 1 
            weights_goals.append(w_g * (p.get("note", 75) / 100))

            # Poids Passeurs
            if "mil" in pos or "moc" in pos: w_a = 50
            elif "att" in pos or "ail" in pos: w_a = 30
            elif "def" in pos: w_a = 10
            else: w_a = 1
            weights_assists.append(w_a * (p.get("note", 75) / 100))

        # 1. Tirage des buteurs
        scorers_objects = random.choices(players, weights=weights_goals, k=goals_count)
        scorers_names = [p["nom"] for p in scorers_objects]
        
        # 2. Tirage des passeurs (Systématique maintenant)
        assisters_names = []
        for scorer in scorers_objects:
            # On essaie de trouver un passeur qui n'est pas le buteur (optionnel mais plus réaliste)
            # On crée une liste de candidats potentiels (tous les joueurs sauf le buteur)
            potential_assisters = [p for p in players if p != scorer]
            
            if potential_assisters:
                # On recalcule les poids pour cette sous-liste (un peu lourd mais précis) ou on prend au hasard
                # Pour simplifier et rester rapide, on prend un random parmi les autres
                assister = random.choice(potential_assisters)
                assisters_names.append(assister["nom"])
            else:
                # Si le joueur est seul dans l'équipe (bug?), il se fait la passe à lui-même
                assisters_names.append(scorer["nom"])

        # On retourne les deux listes qui ont maintenant la même taille
        return scorers_names, assisters_names
    
    def show_match_summary(self, match, d_name, e_name):
        # 1. Configuration de la fenêtre
        win = ctk.CTkToplevel(self)
        win.title(f"Résumé : {d_name} vs {e_name}")
        win.geometry("700x700") 
        win.attributes("-topmost", True)
        win.lift()
        win.focus_force()
        win.grab_set()
        
        # 2. Header & Score Géant
        ctk.CTkLabel(win, text="RÉSULTAT DU MATCH", font=ctk.CTkFont(size=18, weight="bold"), text_color="gray").pack(pady=(20, 5))

        score_frame = ctk.CTkFrame(win, fg_color="transparent")
        score_frame.pack(pady=10)
        
        # Récupération du score
        s_d = match.get("score_domicile") if "score_domicile" in match else match.get("score_aller", [0,0])[0]
        s_e = match.get("score_exterieur") if "score_exterieur" in match else match.get("score_aller", [0,0])[1]

        # Equipe Dom
        ctk.CTkLabel(score_frame, text=d_name, font=ctk.CTkFont(size=24, weight="bold"), width=200, anchor="e", text_color=COLORS["accent"]).grid(row=0, column=0, padx=20)
        # Score central
        ctk.CTkLabel(score_frame, text=f"{s_d} - {s_e}", font=ctk.CTkFont(size=60, weight="bold"), text_color="white").grid(row=0, column=1, padx=10)
        # Equipe Ext
        ctk.CTkLabel(score_frame, text=e_name, font=ctk.CTkFont(size=24, weight="bold"), width=200, anchor="w", text_color="#ef4444").grid(row=0, column=2, padx=20)

        ctk.CTkFrame(win, height=2, fg_color="#334155").pack(fill="x", padx=50, pady=20)

        # 3. Détails (Buteurs & Passeurs) dans une grille scrollable
        detail_scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
        detail_scroll.pack(fill="both", expand=True, padx=20, pady=10)
        
        # On divise en deux colonnes : Domicile | Extérieur
        detail_scroll.grid_columnconfigure(0, weight=1)
        detail_scroll.grid_columnconfigure(1, weight=1)

        # -- Fonction interne pour afficher une ligne de stat
        def add_stat_line(parent, col, icon, player, type_evt):
            f = ctk.CTkFrame(parent, fg_color="transparent")
            f.grid(row=parent.grid_size()[1], column=col, sticky="ew", pady=2)
            align = "w" if col == 0 else "e" # Gauche pour dom, Droite pour ext
            if col == 1: # Inverser l'ordre visuel pour l'extérieur pour faire joli (Nom Icone)
                ctk.CTkLabel(f, text=f"{type_evt}", font=ctk.CTkFont(size=10, slant="italic"), text_color="gray").pack(side="right", padx=5)
                ctk.CTkLabel(f, text=player, font=ctk.CTkFont(size=14)).pack(side="right")
                ctk.CTkLabel(f, text=icon, font=ctk.CTkFont(size=16)).pack(side="right", padx=5)
            else:
                ctk.CTkLabel(f, text=icon, font=ctk.CTkFont(size=16)).pack(side="left", padx=5)
                ctk.CTkLabel(f, text=player, font=ctk.CTkFont(size=14)).pack(side="left")
                ctk.CTkLabel(f, text=f"({type_evt})", font=ctk.CTkFont(size=10, slant="italic"), text_color="gray").pack(side="left", padx=5)

        # Récupération des listes
        b_dom = match.get("buteurs", {}).get("domicile", [])
        b_ext = match.get("buteurs", {}).get("exterieur", [])
        p_dom = match.get("passeurs", {}).get("domicile", [])
        p_ext = match.get("passeurs", {}).get("exterieur", [])

        # Affichage Domicile
        row_idx = 0
        if b_dom:
            for b in b_dom:
                add_stat_line(detail_scroll, 0, "⚽", b, "But")
        if p_dom:
            for p in p_dom:
                add_stat_line(detail_scroll, 0, "👟", p, "Passe")
                
        # Affichage Extérieur
        # Pour aligner visuellement, on reset pas row_idx, on utilise grid auto
        # mais ici comme on remplit deux colonnes séparées, on peut juste empiler
        if b_ext:
            for b in b_ext:
                add_stat_line(detail_scroll, 1, "⚽", b, "But")
        if p_ext:
            for p in p_ext:
                add_stat_line(detail_scroll, 1, "👟", p, "Passe")

        if not b_dom and not b_ext:
             ctk.CTkLabel(detail_scroll, text="Match sans but (0-0)", text_color="gray").grid(row=0, column=0, columnspan=2, pady=20)

        # 4. Bouton Fermer
        ctk.CTkButton(win, text="FERMER", font=ctk.CTkFont(size=16, weight="bold"), 
                      height=50, fg_color="#334155", command=win.destroy).pack(fill="x", padx=50, pady=20)

    def get_team_name(self, tid):
        if tid is None: return "TBD"
        for e in self.data["equipes"]:
            if e["id"] == tid: return e["nom"]
        return "Unknown"

if __name__ == "__main__":
    app = FootballManagerApp()
    app.mainloop()

