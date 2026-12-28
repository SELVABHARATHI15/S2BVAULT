"""S2B Vault — main Reflex application."""

import reflex as rx

from s2bvault.pages.commands import commands_page
from s2bvault.pages.home import index
from s2bvault.pages.pdf_merge import pdf_merge_page

app = rx.App()

app.add_page(index, route="/", title="S2B Vault")
app.add_page(commands_page, route="/commands", title="Command Vault | S2B Vault")
app.add_page(pdf_merge_page, route="/pdf-merge", title="PDF Merge | S2B Vault")
