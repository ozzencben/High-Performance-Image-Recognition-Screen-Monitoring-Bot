# 🚀 XENA PREDICTOR PRO - Official Documentation

Welcome to the **Xena Predictor Pro**! This bot is a high-precision tool designed for automated game state tracking and statistical analysis. 

> **WARNING:** This bot is strictly calibrated for specific emulator settings. Failure to follow these rules will lead to coordinate shifts and detection errors.

---

## 🛠 1. MANDATORY BLUESTACKS SETTINGS
The bot's image recognition engine is hard-coded for these specific values. Open your BlueStacks settings and match them exactly:

### 📺 Display & Resolution
* **Resolution:** `465 x 800` (Portrait Mode)
* **Pixel Density:** `240 DPI` (Medium)

### ⚙️ Graphics & Engine
* **Engine Mode:** `Compatibility` (Advanced Mode)
* **Graphics Renderer:** `OpenGL` (Do NOT use DirectX)
* **Interface Renderer:** `Software` (Recommended) or `Auto`
* **ASTC Textures:** `Disabled`

---

## 🛑 2. CRITICAL SYSTEM RULES (READ CAREFULLY)

### 📺 2.1. Disable BlueStacks ADS
BlueStacks sidebar advertisements **MUST** be disabled. 
* **Why?** Ads change the internal window size (Client Area). If ads are active, the bot's coordinates will shift, and it will miss the icons.
* **Action:** `Settings > Preferences > Uncheck "Allow BlueStacks to show Ads during gameplay"`.

### 🖥 2.2. Windows Display Scaling
* **Requirement:** Windows Display Scaling **MUST** be set to **100%**. 
* If your scaling is 125% or 150%, the pixel mapping will be wrong. (Check: `Windows Settings > Display > Scale and Layout`).

### 📏 2.3. No Manual Resizing
* The bot features an **Auto-Repair** system. If you try to drag the window edges, the bot will force it back to 540x960.
* **Lag Warning:** Frequent resizing causes a `0.5s` processing lag per cycle, which may result in missing game rounds.

---

## 🚀 3. OPERATIONAL PROTOCOL (LAUNCH SEQUENCE)
To ensure 100% synchronization, follow this exact order:

1.  **Start BlueStacks** and wait for the Android home screen.
2.  **Open the Game** and enter the betting table/room.
3.  **Run `XenaPredictorPro.exe`** as Administrator.
4.  **Click the green "START TRACKING" button** at the top right.

---

## 📂 4. PROJECT STRUCTURE
* `app/`: Main source code (Python).
* `assets/`: Image recognition database and UI icons.
* `USER_GUIDE.pdf`: Visual calibration guide.
* `XenaPredictorPro.exe`: The standalone application.

---

## ❓ 5. TROUBLESHOOTING
* **"System Idle" won't change:** Check for hidden ads or incorrect 540x960 resolution.
* **Bot window flickering:** Stop touching the window edges; let the Auto-Repair finish.
* **Coordinate errors:** Ensure your monitor is at least `1080p` and scaling is `100%`.

---
*Developed with precision for high-performance tracking.*
