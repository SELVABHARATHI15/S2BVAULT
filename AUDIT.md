# Public Hosting Pre-Deployment Audit

Audit date: 2026-12-28
Scope: the complete project directory `C:\Users\varun\Project\S2BVAULT`.
No code was changed. Secret values were not printed or copied into this report.

## 1. Structure

| Area | Evidence |
|---|---|
| Main entry | `s2bvault/s2bvault.py` creates the Reflex app and registers `/`, `/commands`, and `/pdf-merge`. |
| Pages | `pages/home.py` (dashboard), `pages/commands.py` (vault/import/chat), `pages/pdf_merge.py` (PDF UI). |
| State | `state/commands.py` (`CommandsState`), `state/theme.py` (`ThemeState`), `state/pdf.py` (`PdfState`). |
| Shared UI | `components/layout.py` provides navigation, shell, cards, tabs, theme tokens, and detail panels. |
| Services | `services/ai_agent.py` (Ollama/fallback), `services/bulk_import.py` (CSV/Excel), `services/pdf_merger.py` (pypdf). |
| MongoDB | `database.py` creates a cached `MongoClient`, database `s2bvault`, `commands` collection, indexes, and default command seeding. |
| Data flow | Browser event -> Reflex State -> MongoDB/Pandas/pypdf/httpx -> state/UI. PDF uploads are written to the shared upload directory and read back for merging. |
| Reflex version | Installed `reflex` is `0.9.6.post1`; requirements allow `reflex>=0.6.0`, with no upper bound. |
| Pages/state mounts | Home loads `CommandsState.on_load` and theme storage. Commands loads the same state and theme; PDF merge loads PDF state and theme. |

## 2. Feature status

| Feature | Status | Evidence |
|---|---|---|
| Command create, read, delete | Working for create/read/delete; update is unimplemented | Add/insert, load, filter, delete exist in `state/commands.py:190-304`; no edit/update handler or UI. |
| Dynamic types | Working | Types are collected from MongoDB documents in `state/commands.py:192-215` and used by the select/filter UI. |
| CSV import | Working | Runtime checked 7 sample rows with 0 parse errors. |
| Excel `.xlsx` import | Working (code); `.xls` untested/broken risk | Parser accepts `.xlsx`/`.xls` and uses pandas/openpyxl. `.xls` needs an additional engine such as `xlrd`, which is not listed in `requirements.txt`. |
| Duplicate detection | Partial/Broken for same-file duplicates | Runtime detected a sample duplicate against existing vault data. `bulk_import.py:48-68` only compares against the pre-import existing set; repeated commands within the uploaded file are not added to that set. |
| Filtering/search | Working | MongoDB type filter is in `state/commands.py:192-201`; client text search is in `state/commands.py:67-77`. |
| Clipboard | Working (code) | `copy_command` uses `rx.set_clipboard(command)` at `state/commands.py:365-367`. Browser behavior was not interactive-tested. |
| AI chat | Working locally; public hosting not working | Read-only runtime checks found Ollama connected and model ready. Chat sends vault context and history through `ai_agent.py:132-169`; browser UI was not interactive-tested. |
| Theme toggle | Working (code) | Toggle/callback uses localStorage in `state/theme.py:10-38`. Browser persistence was not interactive-tested. |
| PDF merge | Working in service check; browser UI untested | Read-only merge of two existing PDFs returned bytes successfully. Upload UI and download in a browser were not interactive-tested. |

## 3. Security

| Issue | Severity | File and line | Fix |
|---|---|---|---|
| No authentication or authorization | Critical | `s2bvault/s2bvault.py:8-10`, all pages/state | Add login/session identity and enforce it for every MongoDB and PDF operation before public release. |
| MongoDB and PDFs are shared across every visitor | Critical | `database.py:27-36`; `state/pdf.py:28-54,76-91` | Add per-user tenant/user IDs and isolate MongoDB queries/uploads; use private object/storage keys and never rely on a shared filesystem. |
| Unsafe PDF filenames/path traversal | High | `state/pdf.py:28-40` | Use `Path(file.filename).name`, reject separators/invalid characters/NUL, generate server-side random names, and enforce a canonical upload directory. |
| Unsafe text used in PDF output/download naming | Medium | `state/pdf.py:84-88`; `pages/pdf_merge.py:102-115` | Sanitize output names and normalize `.pdf`; prevent path/control characters and duplicate `.pdf.pdf` downloads. |
| No upload size limit | Critical | `pages/pdf_merge.py:79-87`; `state/pdf.py:28-54`; `pages/commands.py:350-367`; `state/commands.py:380-419` | Add server-side per-file and aggregate limits, reject oversized uploads before `file.read()`, and set provider request limits. |
| Bulk spreadsheet parser has no row/size bounds | High | `services/bulk_import.py:19-68`; `state/commands.py:380-419` | Bound file size, row count, field lengths, and parsed memory; stream where possible and require `xlsx/xls/csv` verification rather than extension-only checks. |
| No PDF content/type verification | High | `pages/pdf_merge.py:79-85`; `state/pdf.py:33-36` | Verify with a PDF parser/signature check, not only MIME/extension. |
| No Excel/Pandas formula or decompression controls | Medium | `services/bulk_import.py:30-32` | Add size/row limits and protect against parser/resource abuse; do not execute formula content or return raw parser errors. |
| `.env` can remain exposed/committed | High | `.gitignore:4`; `.env.example:1-7`; `database.py:12-20`; `ai_agent.py:13-14` | Rotate all real secrets; keep real `.env` local; add secret scanning and a CI check. No secret values were found in the scanned project files. |
| Project is not tracked by the outer repository | High | Git root: `C:\Users\varun`; project status: untracked | Initialize/track the project in Git, verify `.gitignore`, then check pushed history for secrets. Project-specific Git history could not be audited because this project path has no tracked history. |
| Secrets in code or Git history | Medium | No project-specific Git history; current source uses environment variables | Not verified for historical secrets. Scan every commit after tracking/committing and rotate any credential found. |
| MongoDB queries are parameterized enough to avoid injection operators | Low | `database.py:27-36`; `state/commands.py:192-201,228-240,298-304,451-460` | No `$where`, `eval`, shell, or string-built MongoDB queries were found. Continue to reject `$` operator keys if user input ever becomes a document/filter. |
| Saved commands are never executed | High | Search of `s2bvault/**/*.py` found no `exec`, `subprocess`, `os.system`, or `shell=True` | Preserve data-only behavior; if execution is ever added, require explicit confirmation and allowlists because command strings can have destructive shells. |
| Local PDF directory is shared and persistent | High | `state/pdf.py:29,37-38,67-68,78-80,95-105`; `uploaded_files/` | Replace shared disk storage with isolated ephemeral object storage, TTL cleanup, and disk/quota limits. |
| MongoDB defaults to localhost and unauthenticated local URI | High | `database.py:20`; `.env.example:2-3`; `README.md:59` | Require an Atlas/TLS URI and database credentials via production environment variables; fail closed if configuration is absent. |
| State/chat may leak in-process/session state | Medium | `state/commands.py:55-93`; Reflex `rx.State` | Session isolation is not fully verified without multi-user/browser testing. Add server-side identity and never share MongoDB/PDF data. |
| Bulk import duplicate logic can mutate without per-row uniqueness | Medium | `bulk_import.py:48-68` | Add the normalized command to the seen set during row processing, and also enforce a MongoDB unique normalized command index if duplicates must be forbidden. |

## 4. Hosting blockers

| Issue | Severity | File and line | Fix |
|---|---|---|---|
| Localhost MongoDB/Ollama URLs | Critical | `database.py:20`; `ai_agent.py:13`; `.env.example:2-6`; `README.md:44,59,61` | Configure hosted MongoDB and Groq/Ollama-internal URLs; do not use loopback addresses on a remote free-tier host. |
| Ollama dependency | Critical | `ai_agent.py:112-169,335-347`; `README.md:46-51` | Replace with hosted Groq API or package an external/provider-backed service. Ollama cannot generally run on 512 MB free tier and requires the model binary/runtime. |
| Shared local file writes | High | `state/pdf.py:29-40,67-68,78-80,95-105` | Use ephemeral/object storage and make the app stateless. Local disk may disappear/restart and is shared across users. |
| Unpinned Python packages | High | `requirements.txt:1-7` | Pin exact versions and hashes; keep a lock compatible with Python target. Current `>=` ranges are not reproducible. |
| Memory target 512 MB | High | `requirements.txt:6-7`; `bulk_import.py:30-32`; `pdf_merger.py:8-19`; `state/pdf.py:35,81-86` | Pandas/OpenPyXL/NumPy plus Reflex/Node build/runtime can exceed 512 MB; replace pandas imports with streaming `csv`/bounded parser, process PDFs incrementally, cap concurrency/uploads, and load-test at 512 MB. |
| Local generated footprint is currently large | Medium | `.venv/`, `.web/`, `uploaded_files/` are present | Build `.venv/.web` locally if possible, deploy only artifacts, exclude generated directories from source, and enforce a cleanup policy for uploads. |
| No production host/port/deploy configuration | High | `rxconfig.py:4-18`; no Docker/Procfile/provider config found | Add provider-specific start command, environment validation, health check, and single-port startup configuration. |
| Single-port support | Low | Verified: installed Reflex CLI supports `--single-port` | Use `reflex run --env prod --single-port`; verify provider exposes its injected port and does not require two public ports. |
| No production error handling/log limits | Medium | `database.py:53-56`; state handlers return exception text to UI | Log server-side with redaction, return generic user errors, and add rate limiting/health endpoints. |

## 5. AI chat data disclosure and Groq replacement

### Vault data sent to Ollama

- Normal chat: all commands currently loaded in `CommandsState.commands` are formatted into the prompt. Under the default `filter_type="all"`, that is every MongoDB command loaded without pagination. With a type filter, it is only the filtered command set.
- Every command sends `[TYPE] command` plus `Description: ...`; command IDs are not sent.
- The prompt also sends the last 10 chat messages before the new message, plus the new user message and a system prompt.
- This is not counted by character/token here because vault size is not fixed.
- Welcome generation sends only vault count/type-neutral status text, not command bodies.
- `generate_command_description` sends the command/type to Ollama.
- `generate_command_tip` sends command and description to Ollama.
- Page insight and suggested prompts use local counts/types/descriptions only: no external AI prompt unless an Ollama/hosted call is added later.

### Replace Ollama with Groq API

Use environment variables rather than hardcoded credentials:

```text
GROQ_API_KEY=<secret>
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_BASE_URL=https://api.groq.com/openai/v1
```

Post to `${GROQ_BASE_URL}/chat/completions` with JSON fields `model`, `messages`, and `stream=false`, and header `Authorization: Bearer ${GROQ_API_KEY}`. Replace the Ollama status/model checks with Groq model availability or an authenticated lightweight chat test. Keep the existing vault context and fallback behavior. Never expose `GROQ_API_KEY` to the browser; load it only in server-side Python. If using Groq compatibility endpoints, pin and verify the exact model name at deployment.

## Ordered fix list

1. Stop public hosting until authentication and per-user authorization are implemented.
2. Tenant-isolate MongoDB data and PDF storage; do not leave either collection/directory globally shared.
3. Add server-side upload limits, PDF signature validation, spreadsheet bounds, and sanitized server-generated filenames.
4. Add `.env`/secret controls: rotate secrets, track the project, verify `.gitignore`, commit the project, and add history secret scanning.
5. Replace loopback MongoDB/Ollama defaults with required hosted environment configuration and fail closed at startup.
6. Replace Ollama with Groq API using `GROQ_API_KEY`, `GROQ_MODEL`, and `GROQ_BASE_URL`, or disable AI with an explicit fallback.
7. Pin Python dependencies and add a lock/build for the 512 MB target.
8. Remove the `.venv`, `.web`, `.states`, and uploaded PDF persistence from runtime/deploy state; use ephemeral/object storage.
9. Fix duplicate detection within one import and add `Update`/edit command behavior if CRUD completeness is required.
10. Add `.xls` support explicitly or remove `.xls` from the UI; add workbook row/size limits and duplicate handling.
11. Add production start/health/error configuration and test `reflex run --env prod --single-port` on the selected free-tier provider.
12. Add rate limits, server-side logging redaction, and exception-safe API responses.
13. Add browser, multi-user, and memory tests; interactive browser behavior is not verified here.
