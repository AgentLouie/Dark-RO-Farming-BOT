DarkRO / Ragnarok Online Auto-Farming Bot
A Python-based pixel bot optimized for DarkRO: Bloodshed and other Ragnarok Online private servers running Macro-Enabled Gepard Shield.

⚠️ Requirements
OS: Windows 10/11

Server Support: This bot ONLY works on servers that allow macro inputs (Gepard Shield with macros enabled).

Python: Python 3.x installed.

📂 Files
bot.py - Standard auto-attack and teleport farming bot.

bot_skill.py - Advanced bot that targets monsters and casts a skill (default F1).

bot_gold.py - Specialized logic for detecting specific High-Value/Gold monsters while ignoring others.

avoid_monster.png - Reference image used by the bot to detect and avoid dangerous Guardian monsters.

requirements.txt - List of necessary Python libraries.

🚀 Setup Guide
1. Install Dependencies
Open a terminal (Command Prompt) inside this folder and run:

Bash

pip install -r requirements.txt
2. Configure the Game Window
The bot needs to know which window to control.

Open the script you want to use (e.g., bot.py or bot_skill.py) in a text editor.

Find the configuration line at the top:

Python

CLIENT_NAME = "DarkRO: Bloodshed | Gepard Shield 3.0"
Change the text inside the quotes "" to match the exact name of your Ragnarok window.

3. Run the Bot
Important: You must run the script as Administrator so it can send mouse clicks to the game.

Bash

python bot.py
🎮 Controls
F9: Pause / Resume the bot.

F4: Teleport (Default setting).

⚠️ Disclaimer
This tool is created for educational purposes. Use it at your own risk. I am not responsible for any bans or penalties applied to your account.