"""
main.py — Entry point for MinIO Desktop GUI.
Kept intentionally minimal: bootstraps the app and starts the event loop.
"""
from app.ui.app import App

if __name__ == "__main__":
    app = App()
    app.mainloop()
