"""S2B Vault — main Reflex application."""

import reflex as rx

from s2bvault.pages.commands import commands_page
from s2bvault.pages.aptitude_manage import aptitude_manage_page
from s2bvault.pages.aptitude import aptitude_page
from s2bvault.pages.quick_math import quick_math_page
from s2bvault.pages.home import index
from s2bvault.pages.login import login_page
from s2bvault.pages.pdf_merge import pdf_merge_page
from s2bvault.state.auth import require_app_password

require_app_password()

app = rx.App()

app.add_page(index, route="/", title="S2B Vault")
app.add_page(commands_page, route="/commands", title="Command Vault | S2B Vault")
app.add_page(pdf_merge_page, route="/pdf-merge", title="PDF Merge | S2B Vault")
app.add_page(aptitude_manage_page, route="/aptitude/manage", title="Manage Aptitude | S2B Vault")
app.add_page(aptitude_page, route="/aptitude", title="Aptitude Practice | S2B Vault")
app.add_page(quick_math_page, route="/quick-math", title="Quick Math | S2B Vault")
app.add_page(login_page, route="/login", title="Sign in | S2B Vault")
