"""Start the app: python run.py, then open http://127.0.0.1:5000"""

from email_assistant import create_app

if __name__ == "__main__":
    # 127.0.0.1 means only this computer can open the app. It has no login,
    # so do not expose it to a network.
    create_app().run(host="127.0.0.1", port=5000)
