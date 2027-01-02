"""Local AI agent integration via Ollama."""

import os
import random
import re
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama").strip().lower()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")

SYSTEM_PROMPT = """You are S2B Vault AI, a helpful assistant for Windows command-line tasks.
You have access to a vault of saved commands categorized as network, git, or window.
When the user asks for help, suggest the most relevant saved commands from the vault.
If a saved command fits, show the exact command and explain briefly how to use it.
If nothing in the vault matches, provide a safe, practical command suggestion.
Always prefer vault commands over inventing new ones when applicable."""

STATIC_TIPS = [
    "Tip: Use `ipconfig /all` to troubleshoot network adapter issues on Windows.",
    "Tip: Run `git status` before every commit to see what changed.",
    "Tip: `tasklist` helps you find a process name before using `taskkill`.",
    "Tip: Filter the vault by type to browse network, git, or Windows commands faster.",
    "Tip: Click the copy button on any saved command to paste it straight into CMD.",
]

COMMAND_HINTS: dict[str, str] = {
    "ipconfig": "Shows IP configuration for all network adapters.",
    "ping": "Tests network reachability to a host with ICMP packets.",
    "git": "Git version control command for repositories.",
    "tasklist": "Lists every process currently running on Windows.",
    "taskkill": "Terminates a process by name or PID.",
    "systeminfo": "Displays OS version, memory, and patch details.",
    "netstat": "Shows active network connections and listening ports.",
    "nslookup": "Queries DNS to resolve hostnames to IP addresses.",
    "tracert": "Traces the network path packets take to a destination.",
    "dir": "Lists files and folders in the current directory.",
    "cd": "Changes the current working directory.",
    "cls": "Clears the command prompt screen.",
}


def format_commands_context(commands: list[dict[str, Any]]) -> str:
    if not commands:
        return "No commands saved in the vault yet."
    lines = []
    for cmd in commands:
        command = str(cmd.get("command", ""))[:160]
        description = str(cmd.get("description", ""))[:320]
        lines.append(
            f"- [{str(cmd.get('type', 'unknown')).upper()}] {command}\n"
            f"  Description: {description}"
        )
    return "\n".join(lines)


def select_relevant_commands(
    user_message: str,
    commands: list[dict[str, Any]],
    limit: int = 20,
) -> list[dict[str, Any]]:
    if len(commands) <= limit:
        return commands[:limit]
    scored = [
        (_score_command(user_message, cmd), cmd)
        for cmd in commands
    ]
    scored.sort(key=lambda item: item[0], reverse=True)
    return [cmd for score, cmd in scored[:limit] if score > 0] or [
        cmd for _, cmd in scored[:limit]
    ]


def _tokenize(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 2}


def _score_command(query: str, cmd: dict[str, Any]) -> int:
    haystack = " ".join(
        [cmd.get("command", ""), cmd.get("description", ""), cmd.get("type", "")]
    ).lower()
    query_tokens = _tokenize(query)
    hay_tokens = _tokenize(haystack)
    score = len(query_tokens & hay_tokens)
    for token in query_tokens:
        if token in haystack:
            score += 1
    return score


def vault_fallback_reply(user_message: str, commands: list[dict[str, Any]]) -> str:
    """Keyword search over the vault when Ollama is unavailable."""
    provider_name = "Groq" if AI_PROVIDER == "groq" else "Ollama"
    if not commands:
        return (
            f"{provider_name} is offline and the vault is empty. Configure the AI provider "
            "and add commands to the vault."
        )

    query_tokens = _tokenize(user_message)
    scored: list[tuple[int, dict[str, Any]]] = []
    for cmd in commands:
        score = _score_command(user_message, cmd)
        if score > 0:
            scored.append((score, cmd))

    if not scored:
        return (
            f"{provider_name} is offline. I could not find a matching vault command for your question. "
            "Try keywords like ip, git, process, or network — or configure the AI provider for full answers."
        )

    scored.sort(key=lambda item: item[0], reverse=True)
    lines = [
        "Ollama is offline - showing the closest matches from your vault:\n",
    ]
    for _, cmd in scored[:3]:
        lines.append(
            f"**[{cmd.get('type', '').upper()}]** `{cmd.get('command', '')}`\n"
            f"{cmd.get('description', '')}\n"
        )
    lines.append(
        f"\nFor full AI answers, configure the {provider_name} provider."
    )
    return "\n".join(lines)


async def get_ollama_status() -> dict[str, Any]:
    """Return provider connectivity and model availability."""
    if AI_PROVIDER == "groq":
        if not GROQ_API_KEY:
            return {"connected": False, "model_ready": False, "models": []}
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    f"{GROQ_BASE_URL}/models",
                    headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                )
                if response.status_code != 200:
                    return {"connected": False, "model_ready": False, "models": []}
                models = [m.get("id", "") for m in response.json().get("data", [])]
                model_ready = GROQ_MODEL in models
                return {
                    "connected": True,
                    "model_ready": model_ready,
                    "models": models,
                }
        except Exception:
            return {"connected": False, "model_ready": False, "models": []}

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            if response.status_code != 200:
                return {"connected": False, "model_ready": False, "models": []}
            models = [m.get("name", "").split(":")[0] for m in response.json().get("models", [])]
            model_base = OLLAMA_MODEL.split(":")[0]
            model_ready = any(m == model_base or m.startswith(f"{model_base}:") for m in models)
            return {"connected": True, "model_ready": model_ready, "models": models}
    except Exception:
        return {"connected": False, "model_ready": False, "models": []}


async def check_ollama_available() -> bool:
    status = await get_ollama_status()
    return status["connected"] and status["model_ready"]


async def chat_with_agent(
    user_message: str,
    commands: list[dict[str, Any]],
    history: list[dict[str, str]] | None = None,
) -> str:
    status = await get_ollama_status()
    if not status["connected"]:
        return vault_fallback_reply(user_message, commands)
    if not status["model_ready"]:
        provider_model = GROQ_MODEL if AI_PROVIDER == "groq" else OLLAMA_MODEL
        return (
            f"The configured AI provider model `{provider_model}` is not available. "
            f"Check the provider configuration and try again.\n\n"
            + vault_fallback_reply(user_message, commands)
        )

    relevant_commands = select_relevant_commands(user_message, commands, limit=20)
    vault_context = format_commands_context(relevant_commands)
    messages: list[dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": f"Saved command vault:\n{vault_context}"},
    ]
    if history:
        messages.extend(
            {
                "role": str(item.get("role", "user"))[:10],
                "content": str(item.get("content", ""))[:500],
            }
            for item in history[-10:]
        )
    messages.append({"role": "user", "content": user_message[:1200]})

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            if AI_PROVIDER == "groq":
                response = await client.post(
                    f"{GROQ_BASE_URL}/chat/completions",
                    headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                    json={
                        "model": GROQ_MODEL,
                        "messages": messages,
                        "stream": False,
                    },
                )
            else:
                response = await client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={"model": OLLAMA_MODEL, "messages": messages, "stream": False},
                )
            response.raise_for_status()
            data = response.json()
            if AI_PROVIDER == "groq":
                choices = data.get("choices", [])
                content = (
                    choices[0].get("message", {}).get("content", "")
                    if choices
                    else ""
                )
            else:
                content = data.get("message", {}).get("content", "")
            if content:
                return content
            return "No response from AI. Please try again."
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:200] if exc.response else str(exc)
        return (
            f"{'Groq' if AI_PROVIDER == 'groq' else 'Ollama'} returned an error "
            f"({exc.response.status_code}): {detail}\n\n"
            + vault_fallback_reply(user_message, commands)
        )
    except httpx.ConnectError:
        return vault_fallback_reply(user_message, commands)
    except Exception as exc:
        return f"AI agent error: {exc}\n\n" + vault_fallback_reply(user_message, commands)


def _rule_based_description(command: str, cmd_type: str) -> str:
    """Quick offline description from command keywords."""
    lower = command.lower()
    for keyword, hint in COMMAND_HINTS.items():
        if keyword in lower:
            return f"{hint} ({cmd_type} command)"
    return f"Windows {cmd_type} command: {command.strip()}"


def build_page_insight(
    commands: list[dict[str, Any]],
    ollama_connected: bool,
    filter_type: str = "all",
) -> str:
    """Contextual insight shown automatically on the page."""
    count = len(commands)
    by_type: dict[str, int] = {}
    for cmd in commands:
        t = cmd.get("type", "unknown")
        by_type[t] = by_type.get(t, 0) + 1

    if count == 0:
        return (
            "Your vault is empty. Add your first command above, or ask the AI for "
            "network, git, or Windows command ideas."
        )

    type_bits = ", ".join(f"{n} {t}" for t, n in sorted(by_type.items()))
    ai_mode = "Full AI is active" if ollama_connected else "Vault search mode is active"
    filter_note = f" Showing {filter_type} commands only." if filter_type != "all" else ""

    tip = random.choice(STATIC_TIPS)
    return (
        f"{ai_mode} — {count} command{'s' if count != 1 else ''} saved ({type_bits})."
        f"{filter_note} {tip}"
    )


def get_suggested_prompts(commands: list[dict[str, Any]]) -> list[str]:
    """Dynamic quick prompts based on vault contents."""
    defaults = [
        "How do I check my IP address?",
        "Show me useful git commands",
        "What Windows process commands do I have?",
        "Suggest a network troubleshooting command",
    ]
    if not commands:
        return defaults

    prompts: list[str] = []
    types_present = {c.get("type") for c in commands}
    if "network" in types_present:
        prompts.append("Which network command should I use for DNS issues?")
    if "git" in types_present:
        prompts.append("Explain my saved git commands")
    if "window" in types_present:
        prompts.append("How do I list running processes?")

    for cmd in commands[:2]:
        desc = cmd.get("description", "")[:40]
        if desc:
            prompts.append(f"What does `{cmd.get('command', '')}` do?")

    seen: set[str] = set()
    combined: list[str] = []
    for p in prompts + defaults:
        if p not in seen:
            seen.add(p)
            combined.append(p)
        if len(combined) >= 5:
            break
    return combined


async def generate_welcome_message(
    commands: list[dict[str, Any]],
    ollama_connected: bool,
) -> str:
    """Proactive AI greeting when the chat panel loads."""
    if not ollama_connected:
        count = len(commands)
        if count == 0:
            return (
                "Hi! I'm in vault search mode (Ollama offline). Add commands to the vault "
                "and I'll help you find them — or start Ollama for full AI answers."
            )
        return (
            f"Hi! I'm ready in vault search mode. You have {count} saved command"
            f"{'s' if count != 1 else ''}. Ask me anything, or tap a quick prompt below."
        )

    status = await get_ollama_status()
    if not status["model_ready"]:
        return build_page_insight(commands, False)

    count = len(commands)
    vault_note = (
        f"I can see {count} command{'s' if count != 1 else ''} in your vault."
        if count
        else "Your vault is empty — I can suggest commands to save."
    )
    prompt = (
        f"You are S2B Vault AI. Write a friendly 2-sentence welcome for a user "
        f"on the command vault page. {vault_note} Mention they can ask for help "
        f"or use quick prompts. Be concise, no markdown headers."
    )
    reply = await _short_ollama_call(prompt, max_tokens=120)
    return reply or (
        f"Welcome back! {vault_note} Ask me to find, explain, or suggest commands."
    )


async def generate_command_description(command: str, cmd_type: str) -> str:
    """AI-generated one-line description for a new command."""
    command = command.strip()
    if not command:
        return ""

    status = await get_ollama_status()
    if not status["connected"] or not status["model_ready"]:
        return _rule_based_description(command, cmd_type)

    prompt = (
        f"Write one short sentence (max 20 words) describing what this "
        f"{cmd_type} command does for a Windows user. Command: {command}\n"
        f"Reply with only the description, no quotes."
    )
    reply = await _short_ollama_call(prompt, max_tokens=60)
    return reply.strip() if reply else _rule_based_description(command, cmd_type)


async def generate_command_tip(cmd: dict[str, Any]) -> str:
    """Short usage tip for a saved command row."""
    command = cmd.get("command", "")
    description = cmd.get("description", "")
    if not command:
        return ""

    status = await get_ollama_status()
    if not status["connected"] or not status["model_ready"]:
        lower = command.lower()
        for keyword, hint in COMMAND_HINTS.items():
            if keyword in lower:
                return hint
        return description or f"Run in CMD: {command}"

    prompt = (
        f"Give one practical tip (max 15 words) for using this command. "
        f"Command: {command}. Description: {description}. "
        f"Reply with only the tip."
    )
    reply = await _short_ollama_call(prompt, max_tokens=40)
    return reply.strip() if reply else (description or command)


async def _short_ollama_call(prompt: str, max_tokens: int = 80) -> str:
    """Lightweight call for short text generation."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            if AI_PROVIDER == "groq":
                if not GROQ_API_KEY:
                    return ""
                response = await client.post(
                    f"{GROQ_BASE_URL}/chat/completions",
                    headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                    json={
                        "model": GROQ_MODEL,
                        "messages": [{"role": "user", "content": prompt[:1200]}],
                        "stream": False,
                        "max_tokens": max_tokens,
                    },
                )
            else:
                response = await client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": [{"role": "user", "content": prompt[:1200]}],
                        "stream": False,
                        "options": {"num_predict": max_tokens},
                    },
                )
            response.raise_for_status()
            data = response.json()
            if AI_PROVIDER == "groq":
                choices = data.get("choices", [])
                content = (
                    choices[0].get("message", {}).get("content", "")
                    if choices
                    else ""
                )
                return content.strip()
            return data.get("message", {}).get("content", "").strip()
    except Exception:
        return ""
