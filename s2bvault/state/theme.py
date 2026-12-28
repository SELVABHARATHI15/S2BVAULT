"""Theme state for dark/light mode switching."""

import reflex as rx


class ThemeState(rx.State):
    """Global theme state shared across all pages."""
    
    color_mode: str = "light"  # "light" or "dark"
    
    @rx.event
    def toggle_theme(self):
        self.color_mode = "dark" if self.color_mode == "light" else "light"
        # Persist to localStorage via client-side effect
        return rx.call_script(
            f"localStorage.setItem('theme', '{self.color_mode}');"
        )
    
    @rx.event
    def set_theme(self, theme: str):
        if theme in ["light", "dark"]:
            self.color_mode = theme
            return rx.call_script(
                f"localStorage.setItem('theme', '{self.color_mode}');"
            )
    
    @rx.event
    def load_theme_from_storage(self):
        """Load theme preference from localStorage on page load."""
        return rx.call_script(
            """
            const savedTheme = localStorage.getItem('theme');
            if (savedTheme === 'dark' || savedTheme === 'light') {
                return savedTheme;
            }
            return 'light';
            """,
            ThemeState.set_theme
        )
