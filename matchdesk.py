import logging
import tkinter as tk
from settings import (
    get_app_storage_dir,
)
from app import MatchDeskStudioApp
from splash import SplashScreen


if __name__ == "__main__":
    try:
        logging.basicConfig(filename=get_app_storage_dir() / "startup.log", filemode="w",
                            encoding="utf-8", level=logging.INFO)
        root = tk.Tk()
        root.withdraw()

        app = MatchDeskStudioApp(root)

        def reveal_main_app():
            root.deiconify()
            app.set_fullscreen(True)
            root.lift()
            root.focus_force()

        splash = SplashScreen(root, on_complete=reveal_main_app)
        root.mainloop()
    except Exception:
        import traceback
        err = traceback.format_exc()
        try:
            import tkinter.messagebox as mb
            mb.showerror("MatchDesk Studio — Ошибка запуска", f"Сбой при запуске приложения:\n\n{err}")
        except Exception:
            pass
        print(err)
        input("\nНажмите Enter для выхода...")
