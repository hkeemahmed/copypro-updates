class AppError(Exception):
    """Error with a code the UI translates (see ERRORS in web/app.js)."""

    def __init__(self, code, detail=""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail
