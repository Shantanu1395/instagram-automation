I've created a file known as /Users/ssaini/Documents/Playground/InstagramAutomation/need_updates.txt
For the the influencers mentioned in this
Please check top 6 posts on their page, if those posts are within last 24hours add then to a file.
At the end I want this file which contains all the influencers and their posts in last 24 hours, once script is done executing, please properly cleanup the started chrome instance 
Last time i saw that due non-properly closed instances the cpu utilisation went up
Also suggest me how much time / memory / cpu did it take to run whole automation

export IG_USERNAME=moltbot.exe && export IG_PASSWORD=ThisIsTheTechAccount@2026 && ./venv/bin/python /Users/ssaini/Documents/Playground/InstagramAutomation/src/main.py

export IG_USERNAME=moltbot.exe && export IG_PASSWORD=ThisIsTheTechAccount@2026 && export HEADLESS=true && ./venv/bin/python run_audio_extraction.py

./venv/bin/python run_transcription.py

./venv/bin/python summarize_news.py

./run_full_pipeline.sh