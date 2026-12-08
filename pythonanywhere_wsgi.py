# PythonAnywhere WSGI — reading-bondhu
# PythonAnywhere-এ Web ট্যাবে WSGI configuration file-এ এই ফাইলের
# পুরো কোডটুকু কপি করুন, শুধু USERNAME বদলে আপনার PythonAnywhere
# ইউজারনেম বসান। যেমন: /home/belkuchigps77tech/reading-bondhu
import sys

PROJECT_PATH = "/home/USERNAME/reading-bondhu"
if PROJECT_PATH not in sys.path:
    sys.path.append(PROJECT_PATH)

from app import app as application
