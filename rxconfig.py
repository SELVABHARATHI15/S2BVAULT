import reflex as rx
from reflex_base.plugins.sitemap import SitemapPlugin

config = rx.Config(
    app_name="s2bvault",
    title="S2B Vault",
    description="Command vault with local AI agent and PDF merge",
    backend_host="0.0.0.0",
    env_file=".env",
    disable_plugins=[SitemapPlugin],
    plugins=[
        rx.plugins.RadixThemesPlugin(
            theme=rx.theme(
                appearance="light",
                accent_color="blue",
                gray_color="slate",
                radius="medium",
                scaling="100%",
            ),
        ),
    ],
)
