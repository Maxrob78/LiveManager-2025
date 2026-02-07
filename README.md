# ⚽ Live Manager 2025

**Live Manager** is a high-performance football competition management application developed in **Python**. It features an immersive user interface inspired by **EA FC 25** and **UEFA Champions League (UCL)** standards. Manage your clubs, create custom tournaments, and simulate full seasons with an advanced statistics engine.

---

## ✨ Key Features

### 🏆 Competition Management
* **Flexible Modes:** Full support for League formats and Knockout Stage tournaments.
* **Dynamic Scheduling:** Automatic match generation algorithm (Single match or Home/Away legs).
* **"TV Style" Dashboard:** Central hub displaying the active competition, top scorers, and dynamic standings.

### 🎮 Simulation & Realism
* **Match Engine:** Result simulation algorithm integrating random factors and squad depth.
* **Intelligent Stats System:** Goals and assists are assigned based on **probability weights** according to player positions (ST, MID, DEF).
* **Automatic Progression:** Real-time updates for tournament brackets (Quarters, Semis, Final) following each simulation.

### 🎨 User Experience (UI/UX)
* **Modern Design:** Built with `CustomTkinter` for a dark, sleek, and responsive feel.
* **Video Immersion:** Integrated **VLC** engine for a cinematic introduction (official anthem).
* **Fluid Navigation:** Intuitive sidebar and "Neon" visual effects for a console-like navigation experience.

---

## 🛠️ Technical Stack

* **Language:** Python 3.10+
* **Graphical Interface:** `customtkinter` (Modern UI framework).
* **Image Processing:** `Pillow` (PIL) for background management and visual post-processing.
* **Multimedia Engine:** `python-vlc` for HD video rendering.
* **Data Persistence:** `JSON` based storage for local data saving (teams, statistics, and history).

---

## 📦 Installation & Setup

### Prerequisites
* Python 3.x installed.
* **VLC Media Player** (required for the video introduction).

### Installation
1. Clone this repository to your local machine.
2. Install the required libraries via pip:
   ```bash
   pip install customtkinter pillow python-vlc
4. Run the application:
   ```bash
   python main.py
