# core/version.py - single source of truth for the SagaAI platform version.
#
# The platform is published as a stable release: behaviour, UI and data
# formats are fixed, and minor releases keep backward compatibility.
# The version follows SemVer.
#
# 2.0.0 changes the distribution terms: since this release the platform is
# licensed under PolyForm Noncommercial 1.0.0 (commercial use requires a
# separate agreement). Versions 1.x and earlier remain under the MIT License.
#
# 2.1.0 adds the chat folder selector ("Выбор папки"): a static block with
# "Авто", up to 10 recent workspaces and a native OS folder dialog; the picked
# folder is applied automatically on the next send, and the DevAgent prompt
# (v3.21) offers the numbered recent-folders menu for a concrete project.
#
# 2.1.1 restores chat feed auto-scroll (core.feed_autoscroll): while the agent
# works the feed follows the newest output, a manual scroll-up pauses the
# follow and returning to the bottom resumes it.
#
# 2.1.2 removes the module's own bottom padding: Streamlit 1.66 already
# reserves room for the pinned bottom bar, so the manual padding-bottom gave a
# double inset and left a large empty gap between the last message and the
# input form.
#
# 2.1.3 moves file upload into the chat input itself: the bulky separate
# file_uploader dropzone is replaced by st.chat_input(accept_file="multiple")
# (paperclip with a tooltip); files travel with the text submission, and a
# files-only submission uses the i18n placeholder naming the attachments.

# 2.1.4 adds the cold-start dependency audit (core.dependency_check): on
# the first start the platform checks installed libraries and their versions
# and warns the user about missing or outdated packages (with a pip hint);
# requirements.txt now pins streamlit>=1.66.0 instead of an exact ==.
#
# 2.1.5 makes save confirmations visible: a message painted right before
# st.rerun() was discarded with the current pass, so settings pages never
# showed "Saved". Announcements now go through ui.components.flash (a queue in
# session_state) and are painted by render_flash() on the next pass.

#
# 2.1.6 keeps a settings save in place: the employee settings page tracks
# the open section, so after st.rerun() the user stays on the tab they were
# editing instead of landing on the first one, and the queued confirmation
# is visible next to that section (a repeated save is confirmed every time).
# A failed save now reports an error instead of silently doing nothing, and
# a failing folder mirror no longer discards a successful database write.

# 2.2.0 adds the connector-creation architecture through DevAgent: draft
# connections (credentials_status=pending) are created in the chat without
# any secret, filled on the Connectors page, then verified and enabled for
# orchestrators; every connection keeps an agent-maintained memory notes
# file. The connector_creator instruction, the ssh/github instruction
# updates and the credentials-pending marker in the prompt block complete
# the flow.

#
# 2.3.0 adds MCP support through connectors: a from-scratch JSON-RPC 2.0
# stdio client (core/mcp_client.py, stdlib only, no official SDK) plus the
# mcp connector service (command whitelist, env_json secret). Orchestrators
# get mcp_list_tools / mcp_call_tool and dynamic mcp__<conn>__<tool> tools;
# untrusted server data is sanitized, non-text results are rejected and a
# hung server is terminated without blocking the session. The mcp_connector
# DevAgent instruction documents the flow.

#
# 2.4.0 extends MCP through connectors with a preset system: bundled MCP
# server templates (defaults/connectors/mcp/, no secrets) that DevAgent
# instantiates as pending drafts - the user later fills only the credential
# fields on the Connectors page (friendly secret_env_fields mapped to
# env_pairs). MCP connections gain an http transport (https-only or
# http://localhost endpoints) with SSE responses, Mcp-Session-Id replay and
# an Authorization header template resolved from the decrypted connection
# secrets per request; secret updates drop the cached client so the new
# credentials reach the next call. Presets ship for Vkusvill (http),
# GitHub MCP (http) and the official Everything demo (stdio); the
# Connectors page offers a preset picker plus an advanced mode, and the
# mcp_connector instruction documents the preset flow and http transport.

# 2.5.0 reworks the Connectors page MCP UX: MCP servers get their own
# tab with icon preset tiles (a click instantly instantiates the preset
# as a pending draft) and a "+ custom server" tile with a stdio/http
# form. The preset dropdown is gone, the Everything demo preset is no
# longer shipped, and the MCP connections list lives inside the tab.

# 2.6.0 reworks the whole Connectors page around three tabs and one-click
# flows. Tabs keep a stable key and an explicit pin before every rerun, so
# the selected tab survives any click or save; a new "Connections" tab
# lists ALL saved connections (GitHub, SSH, MCP) as cards with the service
# icon, credential state, test / edit / delete actions. General services
# became icon tiles: a click selects the service AND opens the create form
# at once (no second click on the expander), and a successful create lands
# on the Connections tab. An MCP preset tile creates the connection and
# immediately opens its credential form on the Connections tab, so the
# "draft" is never invisible; the same applies to the custom stdio/http
# server form. MCP HTTP errors 401/403 now carry an actionable hint: the
# GitHub Copilot endpoint rejects classic ghp_* PATs and needs a
# fine-grained github_pat_* token.

# 2.7.0 reworks the Connectors page into a list <-> form model, the same
# pattern the assistants page uses: a page-level view key
# (connectors_view = list | create | edit) decides what renders, and a
# form REPLACES the list instead of opening inside an expander or on
# another tab. Clicking a service tile, an MCP preset tile or the custom
# server tile now only opens the create form - nothing is written. The
# connection is persisted solely by the Create button and is active from
# the start (the typed credentials are encrypted with it), so the page
# never leaves an invisible credential-less draft behind; Cancel and the
# back link return to the list without writing anything, and a failed
# save keeps the form open with the entered values. The edit form follows
# the same full-page pattern, and pending drafts created from the chat are
# completed through it with a "Fill credentials" button. Tabs became
# stateful: st.tabs(on_change="rerun", key=..., default=<label>) - without
# on_change="rerun" the widget keeps no state at all, so the stored tab was
# ignored and every rerun fell back to the first tab. After a save the list
# reopens on the Connections tab through the default label.
#
# instantiate_preset gained account/secrets/pending: the page passes
# pending=False and submits the credentials together, while the default
# pending=True keeps the agent's draft-first flow unchanged.

#
# 2.7.1 hides the GitHub MCP preset from the MCP servers tab: the remote
# server at https://api.githubcopilot.com/mcp/ accepts only fine-grained
# PATs carrying the account permission Copilot Requests and answers
# 403 access denied to anything else, so the tile sent users into a dead
# end. Presets gained an optional "hidden" flag: a hidden preset leaves
# the tile catalogue (list_presets) but stays resolvable by id, so a
# connection created from it earlier keeps its preset form and clearing
# the flag brings the tile back. GitHub work goes through the github_rest
# connection (ghr_* tools); any third-party MCP server is still added via
# the "+ Custom MCP server" tile.

# 2.8.0 adds the optional url-fetch model to employee settings: the
# employee can be given a page-fetch model, and only providers that declare
# a fetch_models catalog are offered (DeepSeek ships one with
# deepseek-flash and deepseek-v4-pro over its Search/Fetch API at
# https://api.deepseek.com/v1/tools/fetch). The page is downloaded by
# core.url_fetch (POST {"url"}) and its Markdown body is sanitized and
# labelled [DATA_FROM_URL_FETCH] as untrusted data, capped at 30,000
# characters. While the model is assigned, the tool appears in the
# employee's tool catalog, its '## Available tools' prompt block and the
# system-functions list; clearing the model - or the provider dropping it
# from the catalog - removes the tool again.

# 2.9.0 renames that tool to url_fetch (page_fetch stays a legacy alias)
# and widens what it can fetch. Two new sources join the provider API: a
# PDF link is downloaded directly and its text extracted page by page
# (pdfplumber with a pypdf fallback), and a 'Use Selenium' checkbox lets
# the tool render any page in a headless browser and hand the visible text
# to the employee's main model for Markdown conversion. Direct downloads
# pass an SSRF guard that rejects loopback, private, link-local and
# service-discovery hosts. url_fetch is offered when a fetch model is
# assigned OR Selenium is enabled, and disappears once both are gone.

# 2.9.1 refreshes DevAgent's shipped defaults and tidies two settings
# behaviours. The employee now starts on DeepSeek/deepseek-flash for the
# main model with the xhigh reasoning effort, for image analysis and for
# web search (temperature 0.4, three tool calls, the high effort); image
# generation stays unassigned, so a fresh install needs no extra setup.
# The Models tab draws the Selenium checkbox first and hides the
# page-fetch model selectors while it is on, keeping the stored pair for
# when it is cleared; save confirmations are now painted below the page
# body instead of above the page title.

# 2.10.0 adds multi-agent orchestration: an employee can spawn another
# employee (spawn_agent) and call an assistant once (invoke_assistant)
# through the core/orchestration package - a versioned run contract,
# an orchestration service with a run tree, a slot pool, six delegation
# limits (depth, active children, steps, total runs, timeout, token
# budget), cascade cancellation and fan-out of independent spawns in the
# executing phase. Children work in the parent's folder with their own
# derived thread and task journal; the Delegation settings tab hands out
# the allowlists and limits.

# 2.11.0 makes documents readable without code: core/document_text
# extracts text from PDF, DOCX, PPTX, XLSX, XLS, RTF, ODT, HTML and plain
# text, the new read_document tool opens a file on disk by absolute path
# with a line window, and read_thread_file returns attachment text the same
# way; run_code is marked as a last resort. Delegation gets explicit
# contexts: spawn_agent carries the absolute paths of the parent workspace
# and its dialog files folder, invoke_assistant reads a document as one
# call, and the system prompt lists the available agents and assistants
# with their ids.

# 2.12.0 makes delegation asynchronous and resumable. A child can be
# launched with background=true: the dialog gets its run_id at once, keeps
# working, and learns about the finish from the tree mailbox delivered as a
# hidden system notice on the next step, never as a visible user line. Runs
# are stored durably (atomic records, heartbeat, heal of a dead claim by
# stale heartbeat / foreign boot id / missing pid) and observed through
# subagent_status (one run, a whole tree, or a bounded wait),
# read_subagent_state (the child's own journal by absolute path) and
# resume_subagent, which continues from the journal: finished steps and the
# files they produced are not redone, the run keeps its tree and counters,
# and a resume chain is capped. A child has no human to confirm anything, so
# a call that needs confirmation is refused with confirmation_required
# instead of hanging the run.

# 2.13.0 makes the prompt-injection protection mode follow a delegated child.
# A child used to start protected on its own, and a launch that explicitly
# asked for less could be lost on the way to the runner - the dialog's Safety
# setting applied to the parent and not to the child. The mode is now resolved
# once at spawn (an explicit request, else the mode of the run being resumed,
# else protected) and frozen in the run record, so a background child never
# reads the setting of a dialog that may already be gone. A one-step viewing
# permission approved for a single withheld payload is not a mode and is not
# inherited, and the model cannot change any of this from a tool argument.

# 2.14.0 splits memory into two stores. The personal layer
# (core/personal_memory.py) keeps notes about HOW to work - an owner card
# shared by every employee plus per-employee and per-project scopes, capped
# at 64 KiB, written atomically with revision headers and ten recoverable
# versions, screened for credentials, and archived instead of deleted when an
# employee leaves; it lives in DATA_DIR/personal and never leaves the
# installation. The working-data folder (MEMORY_DIR, resolve_data_dir) keeps
# the role's own registries, cards and journals inside the working project
# and travels with it. Three agent tools read and write the personal layer,
# the owner card and a size-only employee block are injected into the system
# prompt, the employee settings page gets a Memory tab, and the
# employee_creator instruction gains a data-structure profile section that
# picks FLOW / CASE / COURSE / ARTICLE / RESEARCH layouts by the shape of the
# unit of work.

# 2.14.1 makes the memory rules reach every employee from the first dialog.
# The `## Memory` block used to appear only once an employee already had
# notes, so a fresh install never taught the practice: the one place that
# could start it stayed silent. The block is now emitted always, and it
# states WHEN to write - after the owner corrects an approach, after a
# decision that will matter next time, after a discovered limit - instead of
# only how. The owner profile is shared, so it can be extended with append
# but not rewritten wholesale: a replace needs overwrite_owner_profile, set
# only on an explicit owner request. The catalog no longer claims `user` as
# the default read scope (it resolves to the employee's own scope), and a
# role whose working-data folder is gone is told to ask rather than silently
# start a new one.

# 2.15.0 makes subagent failures diagnosable. A raise inside the child loop
# is no longer reported as a provider failure: it becomes internal_error with
# retryable=False, while a provider failure keeps provider_error and stays
# retryable, so a caller can tell "retry once" from "this will fail the same
# way". The run record freezes the child thread id and the workspace before
# the child starts, and the finish appends a Runtime outcome paragraph to the
# child journal even when the child never wrote one. The delegation tools
# carry a note field that turns a status into the next decision - platform
# defect, retryable provider, exhausted step budget, expired wait meaning
# still running, empty journal meaning an unwritten record. A state
# assignment in the child_mode branch of the loop is fixed.

# 2.16.0 adds the blocking sleep tool. Instead of polling subagent_status in
# idle steps, a parent waits for an event or a timeout: sleep(seconds=...,
# until="any_child"|"timeout") blocks a step, and the caller picks the
# duration - a child is a full agent, not a command, and may work for tens of
# minutes. The ceiling MAX_SLEEP_SECONDS = 3600 (one hour) only guards against
# an accidental frozen step and marks a shortened wait as clamped. The wait is
# a poll with a growing interval - the
# orchestration core has no condition variable - and each tick checks the
# cancellation of the caller, the terminal runs of the tree and the mailbox
# read-only: sleep never drains a notification. The answer carries woken_by
# (event / timeout / cancelled) and finished, the run ids that became
# terminal during the wait, never their summaries or artifacts - those are
# read with subagent_status or read_subagent_state. A timeout cancels
# nothing, since ending a wait is not ending the work. The tool is enabled
# for children too, and the tree root (the mailbox and run-list key) is
# derived from the parent record because a child knows only its parent.
#
# 2.16.1 synchronizes the wait and the work budgets. The default time budget
# of one child run rises from 600 s to an hour, since sleep is built around a
# full agent rather than a command, and an upper bound
# MAX_SUBAGENT_TIMEOUT_SECONDS clamps a hand-written value - a child must not
# outlive the dialog that spawned it. MAX_SLEEP_SECONDS is derived from that
# same constant instead of being a second, drifting number, and a blocking
# spawn waits for a pool slot no longer than min(run budget,
# DEFAULT_POOL_WAIT_SECONDS), so a busy pool cannot stall one call for an
# hour. The child heartbeat is refreshed from step events at most once a
# minute: a long healthy run must not be healed into a dead one.

# 2.17.0 retunes the delegation defaults against real usage and stops task
# journals from piling up. New orchestrators start with five active
# children (was 3), 300 steps per child (was 20) and 64 runs per tree
# (was 32): the step cap now sits well above what a real task uses, so a
# long run ends on its time budget rather than on a counter that stops
# healthy work, and a fan-out of 4-7 agents no longer refuses its fourth
# child. Journal scaffolds are created before a task starts, so an install
# accumulated one file per dialog and one per delegated run, most of them
# empty forever; prune_task_state_journals now removes an empty journal
# older than a week and the journal of a finished delegated run whose
# parent journal is gone, while the live dialog, fresh files, journals
# with history and foreign files stay untouched. An empty parent does not
# cascade onto its children in the same pass, so a working child is never
# swept, and the sweep covers both the project folder and the empty-state
# dialog folders once per process.

# 2.17.1 settles two chat affordances that were easy to misuse. The
# economy-mode checkbox is gone: the compact context is the supported way
# to run a dialog, so ECONOMY_MODE_ALWAYS_ON is passed to the agent loop
# unconditionally while the loop itself still honours the flag. The
# historical chat_economy_mode config key stays readable but is no longer
# consulted, so a saved False cannot switch the mode off. The separate
# "Обзор…" button of the folder block is gone too: sitting next to the
# chat-input paperclip it read as "attach a file". The native dialog now
# opens from the last entry of the folder selector (FOLDER_PICKER_BROWSE);
# the entry is an action, not a value, so a fresh widget key after the
# dialog closes makes the selector fall back to the chosen folder whether
# the dialog returned a path or was cancelled.

# 2.18.0 adds the marketplace foundation (core.marketplace): a catalog
# client, an installer for skills with a journal, rollback and recovery of an
# interrupted run, a conflict matrix for a locally edited installation, an
# update path with per-entity refusals and a bounded run journal. The section
# lives behind one master switch (marketplace.enabled): it gates the sidebar
# entry, the one-time seeding of registry rows and the imported defaults, so
# a disabled marketplace leaves no trace in the UI and writes nothing. Every
# start-up path stays offline - the catalog is reached only from a button -
# and the RAG half of the section is not part of this slice.

# 2.19.0 extends the marketplace from skills to every shipped entity type and
# stops seeding the catalog entities from the distribution. An agent installs
# into an orchestrator folder (config merge, instructions, functions), a base
# through its manifest, source and index with an atomic folder replace, and an
# MCP server as a credential-less connection that waits for secrets. A bundle
# previews a recommended set with checkboxes, the update check reports all four
# types in their own sections and addresses an entity as type:id, and the
# installable-type list is read by the showcase instead of a trial call. The
# catalog lives in a separate GitHub repository published by
# scripts/marketplace_publish.py; entities listed as catalog-only are no longer
# imported from defaults while the marketplace is on, and a removal marker
# still wins over that rule.

# 2.19.1 fixes the false "subagents running" reports. A dialog root run stands
# for one step and has no worker that could ever write its final status, so
# release_tree closes it explicitly and a new step reopens the finished record
# instead of inheriting the previous step's status. A status reader judges
# liveness more strictly than the file repair: a stored running claim without a
# live in-memory counterpart is reported as failed/stale_run, the whole store is
# swept for records of previous processes at startup, and the heartbeat timer
# is started only for a background run, because a blocking child keeps its
# record in memory until it returns.

# 2.20.0 adds helpers to the marketplace: an ``agent`` entity of kind
# ``assistant`` installs as an assistant profile (a folder with manifest.json,
# prompt.md and text attachments, plus a row in the assistants table) next to
# the existing employee kind, which installs an orchestrator folder. The kind
# travels with the manifest, the catalog index, the showcase card, the
# registry row and the Updates row, so the showcase labels a card without
# downloading its package; a manifest without the field is read as an
# employee. The publisher refuses an unknown kind, and an installation
# refuses to switch the kind of an installed agent, because the kind decides
# both the folder and the table. Attachments are limited to text files the
# storage layer can hold, and an update keeps the attachments the user added
# while it leaves an edited prompt untouched.

# The marketplace gained helpers in 2.20.0 and, in 2.21.0, the navigation
# that makes them first-class. In 2.21.1 a card keeps its expanded state in
# the session, so its single install button covers both the entity and the
# ticked extras - and actually reaches the installer on the rerun that
# follows a click. In 2.22.0 the bundled Rag Base Creator is installed by
# default again: it is seeded into the folder named after its preset, so one
# skill exists on disk, the catalog adopts that copy instead of offering a
# second one, and a catalog installation of the same skill stops the seed.

# 2.23.0 puts the parent in charge of the children it started. A delegated
# run can be stopped with cancel_subagent: the request is a flag checked at
# step boundaries (a tool call already in flight finishes first), the run and
# its descendants end as cancelled, and only runs of the caller's own tree
# are addressable. read_subagent_thread shows what a child actually saw and
# said, not just what its journal claims. A child now reports its finish
# through a done loop status instead of a question, keeps no plan gate it
# cannot pass, and a run that ends without a summary is reported as
# unfinished work rather than as a result. The blocking wait gained
# until="all_children".

# 2.25.0 lets a parent check what a child reported. A fan-out returns
# several results in one step but never a check that they are right, so the
# new verify_result tool runs a separately appointed verifier agent against
# ONE finished run of the caller's own tree and answers a structured verdict:
# passed, failed or inconclusive. The verifier is independent because of what
# it does not see - the target's summary, artifacts, error code and counters
# reach it, the transcript and the reasoning do not, and it opens the
# artifacts itself; a verifier reading the executor's train of thought would
# agree with it instead of checking the outcome. The answer is parsed
# conservatively ("passed" next to objections is a failure; an unparsable or
# unevaluable answer is "inconclusive", never success), and a verifier that
# fails to do its work yields an inconclusive verdict rather than an error of
# the call. Checking a check is refused by both the agent and the goal marker,
# the tool is offered only while a verifier is appointed (its own right, next
# to the spawn allowlist), and the launch goes through the same service path
# so the depth, pool and total-run limits apply to a verifier as to any child.

# 2.24.0 reads the pictures a document carries, not only its text. The
# extract_document_images tool lifts embedded pictures out of PDF, DOCX,
# PPTX and XLSX, writes them as files inside the project and hands them to
# analyze_image in groups of five - the per-request limit. Pages of a PDF
# without a text layer (a scan) are rendered on request, and a rendered page
# replaces the pictures stored on that page, so the same material is never
# read twice. The analysis reply is fenced as untrusted image data.

# 2.26.0 closes the background lifecycle. A parent could start a child in
# the background and watch it, but never collect what it produced: the run
# record is bookkeeping, its summary is capped and its artifact list is not
# kept at all. The new subagent_result tool answers the second question -
# the final text, the artifacts and the resources used - in the SAME shape a
# blocking spawn returns, for a background or blocking run alike. An
# unfinished run yields no result: the answer is ready=false plus the current
# state, with no result key at all, because partial work presented as a
# result looks like success and is therefore worse than an error. The wait is
# bounded by the same 30-second ceiling as the status check. A terminal run
# record now carries its frozen result, so the answer survives the registry
# being released, and one builder (contracts.result_from_record) turns a
# record back into a result for both this tool and the verifier. Stopping a
# child already existed and was left untouched - a second stop tool with a
# different name would only make the model guess.

# 2.26.1 restores the chat feed auto-scroll itself. The snippet went through
# st.components.v1.html, which Streamlit 1.66 deprecates with a removal date
# that logs a warning on every call, and which runs inside a sandboxed iframe
# that cannot reach the app's scroll container. It is now injected with
# st.html(unsafe_allow_javascript=True) - the same main-document path the theme
# reloader and the clipboard button already use - and the container lookup
# follows the current layout (stAppScrollToBottomContainer / #stMain, since
# section.main no longer exists and the testid overrides stMain). A monotonic
# render id keeps the injected body changing so Streamlit re-runs the script on
# every rerun.

# 2.27.0 detaches employee working data from the project. The role folder is
# central by default - DATA_DIR/agents_data/<slug>/ - so one employee keeps one
# memory across projects and a workspace switch no longer hides its registries
# and journals. resolve_data_dir gained explicit scopes (workspace:<subpath>,
# central:<subpath>), reports the legacy <project>/<slug>_data folder instead of
# silently preferring it, and defaults to the central root. The working folder
# became a second root of the file tools: a path is addressed with the memory:
# prefix or an absolute path inside it, and the tools keep working before a
# project is picked, because memory is not a property of the project. The
# platform block ## Working memory declares the path once for every employee,
# and core/memory_migration.py with scripts/migrate_agent_data.py moves an old
# layout (plan only by default, source never deleted).

# 2.28.0 moves subagent conversations out of devagent.db into an append-only
# file store (dev_agent/transcript.py): one JSONL segment per child under
# <history>/<parent>/subagents/<child>/, rotated by size, compressed in place
# when cold, and stripped of UI render events that duplicated roughly half of
# every tool_result. A child no longer needs a dialog row: the derived thread
# is addressed through the threads index (transcript_path,
# parent_thread_id), so read_subagent_thread works on a real run instead of
# answering "thread not found". A database written before the file store is
# switched once by core/devagent_db_archive.py: the old file is archived into
# a verified zip beside itself, a fresh empty base is created, and a one-shot
# notice names the archive and the dialogues it preserves.

# 2.28.1 fixes the working-data migrator: the central root is called
# agents_data and therefore ends in _data, exactly like a legacy folder
# <slug>_data. An installation whose DATA_DIR is its own project root - the
# usual single-folder setup - made the planner report that root as the legacy
# folder of an employee called "agents" and offer to move every employee's
# data into agents_data/agents/. The central root is now recognised by path,
# not by its name, and a genuine legacy folder beside it is still reported.

# 2.29.0 moves the assistant dialogues out of the messages table. Every
# assistant chat is mirrored into the same append-only transcript store the
# orchestrator dialogs use (core/thread_mirror.py holds the file half shared
# by both databases), and its thread row keeps the index over the file. A
# database written before the switch is converted once at cold start by
# core/chat_db_archive.py: the whole file is archived into a verified zip
# beside itself, every dialogue is written to its transcript, the index
# columns are filled, and only then do the moved message rows leave the
# table. The database file itself is NOT replaced - assistants, settings,
# connectors and the marketplace registry live in it - so a failure at any
# step leaves the rows where they were and an un-migrated dialogue keeps
# working from the table exactly as before. The user is told once where the
# archive is and how many dialogues moved.

# 2.30.0 gives every employee a clock. The model has no clock of its own, so
# any answer about "today", "tomorrow" or "this week" was either a guess or
# the date a file happened to record when it was written - a schedule summary
# aged silently and kept answering for the previous day. A ## Current date
# block is now appended to the system prompt of every orchestrator, stating
# the day in words (weekday and month from fixed tables, not from the process
# locale) plus the installation timezone. It is the last block of the prompt
# on purpose: it is the only block that changes with time, so midnight
# invalidates the tail of the provider cache rather than the whole prefix.
# The block carries no time of day, because a minute-precision stamp would
# break the prefix cache on every step. config['current_date_enabled']
# removes the block for one employee and leaves the tool alone. The new
# current_datetime tool answers what the fact cannot - the time of day, the
# weekday of an arbitrary date, epoch - and builds its sentence with the same
# helper the prompt block uses, so the two sources cannot drift apart.

# 2.31.0 lets a subagent ask its own agent a question. A child that misses a
# fact in its brief had no way to ask: guessing cost an hour of work, and the
# only channel left was stopping the run and starting a new one through
# resume_subagent, which threw away the same run's context and budget. The
# new ask_parent tool parks the run in place: the record becomes
# awaiting_input with await_reason=question, the question, its options, the
# spent round and an absolute deadline are written next to the run, and the
# loop stops at a step boundary - same run_id, same journal, same files on
# disk. answer_child (parent only) resumes that very run with the delivered
# [PARENT ANSWER] message and refuses an expired wait; a second question comes
# back as a new parked question instead of a silent loss. Questions travel to
# the parent as fenced data, both in a blocking result and in the hidden
# background notice, because a child quotes files and web pages. Five dialog
# limits (rounds, question and answer length, answer wait, simultaneous
# waits) are frozen into the record at spawn, clamped to documented defaults
# so a missing value never disables a limit, and expire_parked finishes an
# unanswered run as failed/answer_not_received while keeping its partial
# work. The dialog survives a restart: roots_for_thread restores the tree
# from the dialog id and revive_parked_run lifts the record back into the
# registry on the first answer. The chat shows a waiting row with the agent
# and the question, and the step feed renders the question as an expandable
# block.

# 2.32.0 ships a general-purpose executor with the platform. A user who
# started from an empty installation had no employee to delegate real work
# to: the only way to get one was to find it in the marketplace, and anyone
# who never opened that page simply did without. The bundled
# Universal-Agent (defaults/orchestrators/universal_agent/) is seeded by the
# same idempotent bootstrap as the other built-ins, takes its role from the
# brief instead of a fixed specialisation, and is available to every
# employee out of the box: the right lives in config.universal_agent_enabled,
# a key whose absence reads as enabled, so a new employee is granted it
# without a migration and a user revokes it with one checkbox above the
# agent list. revoking never rewrites allowed_agents, and get_effective_agents
# is the single list the prompt advertises and the dispatcher enforces, so
# a refused call is never advertised. The same entity also ships in the
# catalog: LEGACY_DEFAULTS adopts the preinstalled copy (registry row, no
# second install), so the storefront shows an update rather than a duplicate
# and an install refreshes the same folder.

# 2.32.1 trims the optional dependency set without losing a feature. Office
# text now comes from core.ooxml (zipfile plus ElementTree), so python-docx,
# python-pptx and openpyxl are gone; pdfminer.six went with pdfplumber, whose
# PDF text path moves to pypdf and whose page rendering moves to the
# pypdfium2 build it already pulled in. tiktoken, reportlab, markdown, PyPDF2
# and xlrd leave a codebase that no longer reached them. Pillow and paramiko
# stay: the first decodes and re-encodes picture formats no header parser can
# handle, the second is the only credential-safe path to SFTP attributes.

# 2.33.0 ships Task Scout, an employee that finds the tasks nobody wrote
# down. It asks the delegated employees first (spawn_agent), reads their
# working-memory folders and, only as a last resort, their dialogs, then
# separates what is already open from what was promised and what follows
# from both. The role ships disabled by consent: the delegation list is
# empty, so a fresh installation has an agent that says whom to tick
# instead of inventing a to-do list. Two read-only helpers
# (agent_memory_reader, agent_thread_reader) enforce that same roster, so
# a guessed slug or dialog id cannot widen what the user allowed.

# 2.34.0 adds scheduled runs. A rule belongs to one employee: a task, an
# anchor moment, a step (minutes..months), a time zone kept with the rule, and
# an exclusion mask (blocked weekdays, blocked periods, quiet hours) with an
# explicit skip/postpone policy. The scheduler is an in-process thread, so it
# fires while the platform is open and dies with it; the page says so and
# shows the heartbeat instead of pretending otherwise. One point fires at
# most once: the claim is a conditional UPDATE plus a UNIQUE(schedule, planned
# point) index, so a restart or a second tick cannot repeat a run, and a
# backlog after downtime is recorded as missed rather than replayed as a
# burst. A scheduled run IS an ordinary dialog - same thread table, no parent -
# so the owner reads what an agent did last night in History like any other
# conversation, and every run row links to it. Runs are bounded by steps,
# time and an optional token budget, never delegate further, and three
# failures in a row put the rule on hold with the reason on its card.

# 2.35.0 adds the HTTP API v1 and the in-process launch facade it is built on.
# The facade (core/gateway/) is the one place a dialog is launched, polled and
# closed: the UI and the HTTP transport both call it, so the same request gets
# the same answer regardless of how it arrived. The API (server/) is a separate
# FastAPI process with its own requirements file, bearer tokens kept apart from
# the platform config, an instance lock against a second process on the same
# port, a host guard against DNS rebinding, a request id and an access log on
# the route template, and one flat error envelope whose status comes from the
# domain error rather than from a per-route table. The runner itself
# (core.orchestration.dialog_runner) knows nothing about Streamlit or HTTP, so
# the equivalence is structural and not a second implementation kept in sync by
# hand. Two dormant defects surfaced by the new linter are fixed with it: a
# missing logger in the agent loop and a missing import on the orchestrators
# page, both of which would raise NameError on the error path.

# 2.35.1 runs the whole code base through ``ruff`` and makes the fixes it
# found. The rule set stays narrow (``E``/``F``/``I``) on purpose: a wider one
# reports hundreds of findings about a style this project never adopted, and a
# linter people ignore is worse than none. Two real defects came out of the
# sweep: a scheduled run printed its moment in the server's time zone because
# the rule's own zone was computed and then dropped on the floor, and a
# duplicate dictionary key in the project-map generator silently replaced a
# fuller description with a shorter one. The rest is mechanical - import order,
# unused imports, one-line statements expanded, ambiguous variable names
# renamed. ``E402`` stays off for the specific files where an import must follow
# executable code (``sys.path`` preparation, ``importorskip`` guards, the first
# ``set_page_config`` call); each of those entries carries its reason in
# ``ruff.toml`` instead of a bare ``noqa`` in forty places. Three ``# noqa``
# directives written as free text were dead weight - ruff never matched them,
# so they suppressed nothing while looking like they did; they are now either a
# plain comment (the import needed no suppression) or a correct code list.

# 2.36.0 adds the ``sagaai`` console - a third entry point next to the UI and
# the HTTP API. The console is thin on purpose: it parses arguments, decides
# what may happen without a human, and prints a result, while the work goes to
# the modules the other two transports already use. It imports neither
# Streamlit nor the HTTP stack (``sagaai ui`` starts the interface as a child
# process and ``sagaai serve`` imports the launcher lazily), so a server
# without a browser can give an employee a task, diagnose an installation,
# issue an API token, run the update pipeline, snapshot and migrate the
# databases. ``--json`` prints exactly one object on stdout and progress goes
# to stderr, so a script parses the result without filtering; exit codes are
# fixed at 0 success, 1 failure, 2 configuration or request error and 3
# conflict, and destructive commands refuse in a non-interactive shell unless
# given ``--yes``. The gateway grew what a headless caller needs - a cold
# start without the UI, a read-only diagnosis, database snapshots through the
# SQLite engine and a blocking ``run_dialog`` - and a bundle rollback now
# walks the run log in install order, so the members of one package are undone
# newest first even when their timestamps fall into the same second.

# 2.37.0 makes the build reproducible. One lock file carries the exact
# versions and hashes the suite was proven against, one manifest
# (pyproject.toml) declares the package, and the console has one supported
# installation path: ``pip install -e .`` puts ``sagaai`` on PATH. The lock is
# generated from both constraint files, and the CI check cross-checks it
# against them, so a dependency added to a constraint file without
# regenerating the lock fails the pipeline instead of surfacing as a test
# failure much later. Editable mode is the only supported one: the data
# directories are derived from the parent of the ``core`` package, which in a
# wheel would be site-packages. ``bin/sagaai`` stays as the launcher for an
# uninstalled checkout.

# 2.38.0 makes the boundaries typed. The public answers of the gateway stop
# being bare dictionaries and become models: one definition per shape, used by
# the gateway that produces it, by the HTTP schemas that expose it and by the
# UI that renders it. A single serialisation layer turns a model into JSON or
# into a plain dictionary for the interface, so the two transports cannot
# drift apart. Golden tests record the exact public JSON of twenty operations
# and fail on any change to it, which is what lets the internals be refactored
# without silently breaking a client; a contract assertion pins the invariant
# itself - serialising a model through the HTTP layer gives the same bytes as
# dumping it. Static analysis is part of the pipeline now: pyright runs in
# ``basic`` mode against a committed budget of findings, so the count may fall
# but a new one fails the build instead of accumulating unseen.

# 2.38.1 keeps a repository-only file out of the update manifest. The GitHub
# Actions workflow is automation for this repository: no installation runs it,
# and the publish channel cannot carry a workflow file at all. Listing it made
# the manifest advertise something no installation could download, and one
# unavailable file fails the whole staging run - so a user asking for updates
# received an error instead of the release. The manifest builder now skips
# repository automation explicitly, and a test pins that behaviour.

# 2.40.0 makes code execution sandboxed. run_code and run_test no longer
# start a child straight from the tool: a request names a profile, the policy
# picks the strongest isolation the machine can actually honour and refuses
# the run when that isolation is unreachable. Providers cover a child process
# with an allowlisted environment and hard limits, sandbox-exec on macOS,
# bubblewrap on Linux, Docker containers and the WSL2 distribution on Windows;
# a container gets the translated argv and a read-only root with only the
# workspace writable. Limits are applied by a launcher before the program
# starts, the process tree is killed on timeout and on cancellation, and a
# run parked for confirmation waits for a server-side ticket bound to the run,
# the operation hash and a time to live - a model cannot present one itself.
# Every run, refusals included, lands in the sandbox journal the settings
# panel reads.

# 2.41.0 signs what an installation downloads. A release manifest and every
# catalog manifest carry a detached Ed25519 signature over the exact bytes that
# were published; the client verifies it before parsing the document and before
# a package is fetched. Trust anchors live in the installation (keys/*.pem), not
# in the channel they vouch for, and a keyring may hold several keys so a
# rotation never strands an installation. The stable channel and the explicit
# require_signature setting turn a failed check into a refusal; development
# channels record the report and continue, so local work needs no key.
#
# 2.42.0 makes the sandbox switchable from the chat toolbar. A profile now
# carries an isolation ceiling next to its minimum: the policy skips any
# provider stronger than the ceiling, so a profile that exists to run code
# WITHOUT isolation is not silently upgraded on a machine that happens to have
# an OS sandbox. The new ``off`` profile asks for no isolation, keeps the
# resource ceilings and the built environment, and is what the toolbar
# checkbox selects while it is cleared; the checkbox is on by default, stored
# per employee and restored together with the other chat preferences. The
# settings panel applies the same ceiling when it reports which provider a
# profile would run under, so the panel and the run cannot disagree.

# 2.42.1 fixes what the first sandboxed dialogs exposed. A temporary HOME was
# created per run and never removed, so a laptop quietly collected a gigabyte of
# dead profiles: the workspace keeps one per installation now and stale ones are
# swept at start. The shared /tmp of the network profiles was a private mount
# nothing could read back, which broke tools that hand a file to a sibling
# process (a colour scan, sips); it is the real temporary directory the run may
# write to now. The read-deny list named the whole data directory, so a skill or
# a dialog attachment looked unreadable to a profile that had every right to
# read it - the denial is narrowed to the databases and the credential storage
# it was meant for, while the dialog files folder and the working memory join
# the workspace as roots a path may address. A run already inside a sandbox
# inherits it instead of nesting a second one. Writing to .git is allowed again
# (hooks, config and the object store stay closed), because refusing it broke
# the documented sync flow while the closed paths still keep a write from
# running code on the next git command. The system prompt now states the mode in
# force: profile, provider, real guarantees, write boundaries, network and
# limits, taken from the same policy decision the run makes. The set_workspace
# description tells the model when to call it instead of asking for a path it
# was already given.

# 2.43.0 establishes the trust anchor. The release key pair exists and its
# public half ships in ``keys/ed25519-public.pem``, so an installation can check
# a signature without having to download the key that vouches for it: until now
# the mechanism was built but nothing vouched for anything, and the stable
# channel refused every release while the development channel merely warned.
# ``file_versions.json`` now carries a detached ``.sig`` next to it. The
# signature is a sidecar by construction - it cannot be listed inside the
# manifest it signs, or the first release would need the signature of the
# previous one - and the manifest verifier skips it explicitly. A security
# policy (``SECURITY.md``) states the supported line, the private reporting
# channel, the channel policy and what the sandbox does and does not guarantee.
# ``sign_release.py keyring`` accepts the folder positionally again, the form
# every document about it shows.

# 2.44.0 gives agents and assistants multilingual names. An entity carries four
# name slots - the user-defined name plus en, ru and zh-CN translations - and
# one resolver picks the label to show: the user slot first, then the interface
# language, then English, then any non-empty slot, so a record never degrades to
# a bare slug. The slots live in the ``orchestrators`` and ``assistants``
# tables (migration 0011), mirror into ``orchestrator.json`` and
# ``manifest.json``, travel through the marketplace catalog, and a catalog
# update merges package translations without overwriting a name the user chose.
# Shipped employees and assistants carry translations, and already-installed
# ones are backfilled by slug.

# 2.44.1 fixes how agents arrive from the catalog. A package that names no
# model now gets the platform basis at install time - the same provider the
# runtime already falls back to - so the chat page opens the agent instead of
# blocking it on a key nobody was asked for; one resolver answers "which
# provider does this agent run on" for both the page and the runtime. Name
# translations from the catalog card reach the installed slots while an
# author's own name is kept as given. The package of the installed version
# stays cached as the update baseline, so an update months later still knows
# what the user changed.

# 2.44.2 ships the Yandex 360 Mail MCP preset. The server at
# ``https://mcp.360.yandex.net/v1/mail/mcp`` speaks the platform's MCP revision
# and authorizes with the ``OAuth`` scheme rather than ``Bearer``, which the
# header-template resolver already supports: a template without a ``Name:``
# prefix becomes the Authorization value as written. The preset declares one
# credential field, so the draft installs without secrets and the user pastes
# only the OAuth token; the memory seed records the tool surface, the
# confirmation rule for changing actions and the fact that sending mail is not
# supported. The catalog publishes the same preset as an ``mcp`` entity, so the
# server is installable without upgrading the platform.

# 2.44.3 keeps test data out of the installation. A test that created an
# entity resolved the real ``core.paths.DATA_DIR`` instead of a temporary
# one, so every run of the suite left a connection behind and the Connectors
# page showed it next to the user's own. The writing test now points DATA_DIR
# at a throwaway folder, and a second AST guard in the isolation test fails
# on any module that calls a writing API without doing the same.
#
# 2.45.0 turns an MCP entity from the catalog into a preset rather than a
# ready-made connection. Installing one used to create a single connection
# behind the user's back, so a server they wanted two accounts on had to be
# set up by hand the second time, and an uninstall could take away a
# connection that already held credentials. The install now writes a preset
# into the user's own preset folder, the tile appears on the MCP servers tab
# next to the bundled ones, and every connection the user makes from it is
# theirs - with its own token, and untouched by an uninstall. A server the
# platform already ships installs as a no-op, and registry rows written by
# earlier versions keep their old uninstall rule.

# 2.45.1 hands the user's toolbar choice to every executor. The sandbox and
# confirmation switches were applied to the chat dialog only: a delegated
# subagent and a scheduled run built their dispatcher without either value,
# so they kept running isolated with the gate on, and a child - which has no
# Allow button - stopped on a refusal nobody could grant. One resolver in
# core/sandbox/resolve.py now answers for the dialog, the child and the
# schedule alike. The command scanner also stops asking about ordinary build
# work: interpreters, test runners, linters, git and in-project file tools
# run in list form without a prompt, while the shell string form and the
# destructive or network deny list keep asking.

# 2.46.0 turns the sandbox switch into one access setting. "Is the code
# isolated?" and "does it get the platform environment?" were two answers to a
# question the user asks as one - may the agent reach the machine - and only
# one of them was visible in the chat toolbar. The toolbar now shows a
# read-only badge of the access mode and leads to the setting; the setting
# itself is the isolated / full-access choice stored in ``config.env_isolation``
# (isolated by default). Full access copies the platform environment into the
# child - provider keys included - and forces the ``off`` profile, so the code
# runs with the rights of the platform. What the child prints is still
# redacted from the tool result, so the grant lets code USE a key without
# letting the model read it. The stored ``config.chat_sandbox`` keeps its old
# meaning and is NOT read as full access: an installation that cleared it gets
# the OS isolation off but no environment, a state the page names explicitly
# as partial access and offers to resolve. A run child keeps the real HOME
# under full access, and a temporary HOME is only removed when it carries the
# marker of the run that created it. The system prompt states the access mode
# with the same wording the run enforces.

# 2.47.0 gives an employee a declared long-term memory. Until now a role's
# memory was prose in its prompt plus whatever files it happened to write: the
# reading cost grew with the history, nothing said which files matter at
# startup, and a delegated child could append to its parent's registries. The
# structure is now declared in ``config.memory_profile`` - always, on_demand
# and search levels with read budgets - and rendered into the prompt as
# ``## Memory profile`` by core/memory_profile.py, so every employee reads one
# declaration instead of a hand-written copy that drifts. Five tools
# (memory_status / memory_read / memory_append / memory_search / memory_rotate)
# work only with the declared levels: append finds the insertion point itself
# and validates a row against the declared columns, search answers without
# loading the file, rotate keeps the reading cost flat. A delegated child gets
# the opposite block - it has no levels of its own - and the role-data barrier
# in dev_agent/tools/role_guard.py refuses its writes into the folder of the
# employee that launched it. The task-journal rule moves to the same footing:
# the platform appends ``## Task journal (task_state)`` to every employee that
# holds the whole journal tool set, so the applicability rule (three or more
# steps, several files) replaces the demand to journal every task.

# 2.48.0 fixes how the task journal is kept. A journal lived in the project's
# ``.dev_agent/task_states`` folder, so a dialog started in one project and
# continued in another lost its active task, and two dialogs in one folder
# could mix their journals up. The journal now belongs to the dialog
# (``<data_dir>/history/<thread_id>/task_states``), and a journal left in a
# project runtime folder by an earlier version moves there with its per-task
# working folder on first use. A step also pins its thread for its whole
# duration: ``ACTIVE_THREAD_ID`` is process-wide, so interleaved steps of two
# dialogs used to overwrite it and a section or an archive could land in the
# other journal. The archive itself used to keep a step counter (``2/3``)
# instead of the plan, so what the task did could not be recovered - it now
# keeps the plan text, the verification line of every step and the working
# folder. Finally, a step marked done without a verification line is an
# unproven claim: the injected working block names such steps and the archive
# reports them instead of carrying the claim into history as checked.

# 3.0.0 opened the 3.x line, which stayed a pre-release until 3.7.0: between
# its minor releases behaviour, UI and data formats could change. The 2.x releases from
# 2.35.0 to 2.48.0 shipped the release pipeline and the agent runtime as one
# system - typed API contracts with golden tests, a single CI entry point,
# scheduled runs, the code-execution sandbox with its access switch,
# Ed25519-signed updates, catalog entities with multilingual names, declared
# long-term memory for employees and a task journal that belongs to the dialog.

# 3.1.0 puts security management in one place: the access mode is a single
# choice with the facts of its profile, command confirmation is off by
# default, save confirmations appear under the button that saved, and the
# default step limit is 1000 while retired defaults are raised only once.

# 3.1.1 closes a publication-consistency defect of 3.1.0: the project map
# changed on its generation timestamp alone, so the sha256 recorded in the
# manifest disagreed with the published bytes and the updater discarded the
# file. The map is byte-stable now, the generator has a real --check mode,
# and the manifest matches the published tree.

# 3.2.0 replaces the GigaChat provider with Cloud.ru Foundation Models. The
# transport module, the service definition, the bundled Russian Trusted Root
# CA certificate, the request and connection-test branches, the payload
# format, the tests and the documentation that served GigaChat are removed:
# the service is an OpenAI-compatible gateway with a plain Bearer key, so it
# needs no transport of its own. Its catalog keeps the GigaChat line next to
# the verified models of the major vendors. Retired-service migration
# (core/service_migration.py) moves stored orchestrator models, assistants and
# orchestrators over to the replacement on cold start and is idempotent. The
# retired API key is deleted rather than copied: a key authenticates only
# against the gateway that issued it, so handing it to the replacement would
# turn an honest "key not set" into an authorization failure. The
# chat/completions request body is now built by _wire_messages
# (core/api_payload.py), which drops the fields such an endpoint does not
# accept. A custom CA bundle is set with the standard REQUESTS_CA_BUNDLE
# variable instead of a provider-specific one.

# 3.2.1 fixes tool calling through the Cloud gateway. Native function tools
# left the platform in the Responses API shape - the function fields at the
# top level of the tool object - while a chat/completions endpoint expects
# them nested under a ``function`` key. GigaChat therefore saw no tools at
# all and imitated a call in plain text, and the OpenAI and DeepSeek routes
# rejected the request with HTTP 400. An assistant also had no loop to feed a
# tool result back: the transport returned the first response as the answer.
# Both are closed now. core/api_chat.py assembles the chat/completions body
# for the single-request transport and the function-calling loop alike: it
# nests the tools, merges the provider-specific fields a service catalog
# declares while protecting the platform's own request keys, and reports
# token usage. run_bearer_tool_loop executes every call the model asks for
# and returns the final answer; a gateway that rejects tools outright is
# retried once without them, so the assistant degrades to a plain reply
# instead of failing. The Cloud catalog declares one such field -
# ``chat_template_kwargs.enable_thinking`` - verified against all twenty
# models of the catalog.

# 3.3.0 adds GigaChat AI Studio as a provider of its own. The service is
# an OpenAI-compatible gateway (api.aistudio.giga.chat) with a plain Bearer
# key, so it reuses the chat/completions transport and the nested tool shape
# that Cloud already goes through; no code of its own is needed. The catalog
# carries the seven chat models the gateway serves with the context window
# each one actually enforces - the limits differ per checkpoint and were read
# from the provider's own CONTEXT_TOO_LONG answers - and offers as vision
# models only the four that accept an image. Image generation and
# vectorization stay empty rather than promised: the gateway serves no image
# endpoint, and RAG vectorization is still bound to the Yandex embedding
# client. The service is named gigachat_ai_studio because the API-key
# environment variable is derived from the service name
# (SAGAAI_GIGACHAT_AI_STUDIO_KEY).

# 3.3.1 fixes GigaChat answers on both channels. GigaChat (Cloud.ru and AI
# Studio alike) keeps only the last ``system`` message of a request and drops
# every earlier one. The platform sends the orchestrator prompt first and its
# hidden state snapshots (task journal, thread artefacts folder, the economy
# header) after it, so the provider saw a short snapshot instead of the prompt
# and lost the role, the tools and the rules - measured on AI Studio, one
# ``system`` message gave 28599 prompt tokens and a correct answer, three gave
# 43 tokens and an empty reply. A service catalog now declares the trait as
# ``single_system_message`` (true for the whole service or a list of model
# prefixes) and only the matched models go through
# ``collapse_system_messages``: every ``system`` text is merged into the
# leading message in arrival order, a snapshot behind a ``[PLATFORM CONTEXT]``
# marker, while the user and assistant turns travel unchanged. The flag
# reaches the body through both bearer paths - the single request and the
# function-calling loop. DeepSeek, Yandex and the OpenAI, Anthropic and Google
# models of Cloud keep the full system chain: the normalisation is switched on
# by a catalog, not by the transport protocol.

# 3.4.0 keeps the provider-side prompt cache usable on a long dialogue and
# corrects the one-system-message rule to what the models actually do. A
# service catalog may now declare HTTP headers that bind the provider's cache
# to one conversation (``extra_headers``, for example
# ``{"X-Session-ID": "{session_id}"}``): the placeholder is filled from the
# current dialogue, and a template that needs an identifier is dropped rather
# than sent with a literal placeholder, because a bogus identity would put
# unrelated dialogues into one cache slot. The identifier is read on every
# send, so switching the dialogue never binds the new conversation to the
# previous slot. ``collapse_system_messages`` no longer merges the snapshots
# into the leading message: the leading ``system`` keeps the orchestrator
# prompt alone and every later ``system`` text becomes a ``user`` message
# behind a ``[PLATFORM CONTEXT]`` marker in its own place. Merging rewrote the
# first bytes of every request, so a prefix cache had nothing to reuse no
# matter how long the dialogue ran; the prompt is now byte-identical from one
# step to the next while every snapshot still reaches the model. The
# ``single_system_message`` rule is narrowed to the models that were measured
# to keep one ``system`` message - ``GigaChat/GigaChat-4-708B-A41`` on Cloud
# and the ``GigaChat`` prefix in AI Studio - while
# ``ai-sage/GigaChat3.5-432B-A28B``, which handles several correctly, is
# declared outside it. The cached-token share is computed by one function,
# ``core.statistics.cache_pct``: the token line in the chat used to divide the
# same numbers on its own, and two independent counters of one share drift
# apart at the first edit.

# 3.4.1 ties the declared output limit of every catalog model to its context
# window: max_tokens is a tenth of context_window, and the service-wide
# max_tokens_default a tenth of context_window_default. One constant of 32768
# for the whole catalog left a quarter of the window for the answer on the
# smallest model and three percent on the largest, so the ceiling is now
# proportional to what each model can actually hold.

# 3.4.2 brings the GigaChat AI Studio context windows in line with the
# provider's published catalog: four models carry the published values, while
# the three checkpoints that catalog does not list keep the windows
# established by probing the gateway. The probed numbers disagreed with the
# catalog in both directions - one checkpoint was understated fourfold and
# another overstated fourfold - so a single source has to win, and the
# published catalog is the one a reader can verify.

# 3.4.3 fixes three regressions of the GigaChat family. The Cloud.ru catalog no
# longer switches ``enable_thinking`` on: the models then inline their
# chain-of-thought into the answer text, and it reached the chat feed as part of
# the reply. The ``single_system_message`` rule covers the whole GigaChat family
# again - ``GigaChat/`` and ``ai-sage/GigaChat`` on Cloud.ru, the ``GigaChat``
# prefix in AI Studio - because a model that loses the system prompt falls back
# to the DSML dialect and stops closing its argument tags. That dialect is now
# parsed in the shape those models actually emit: a closing parameter tag with
# no element name is accepted, and the arguments of one call are bounded by the
# next ``invoke`` opener so a call never absorbs its neighbour's arguments.
# Reasoning is stripped in one place, ``core.api_reasoning``, shared by the
# transport layer and the chat feed, so prose before the reasoning survives
# while an unfinished block never truncates a real answer.

# 3.4.4 makes a delegated tool call survive the markup dialect. A tree call
# (``spawn_agent`` and its siblings) written as markup instead of fenced JSON
# never reached the delegation phase: the loop routed it by its dialect, the
# dispatcher refuses tree tools by design, and the step ended with a refusal
# the model could not act on. The route now depends on whether the arguments
# are complete, not on the dialect. Three parsing defects widened the damage:
# a closing parameter tag carrying the ``tool`` prefix (``</toolparameter>``)
# ended no parameter, the matching opening spelling was not recognised at all,
# and a structured argument such as ``request`` arrived as raw text where its
# contract expects a mapping - so even a routed call had nothing to start a
# child with.
#
# The same 3.4.4 release closes four ways a single structural mistake cost a
# step. A ``<json>`` wrapper missing one closing brace is closed by the
# structural repair before parsing; the same wrapper is visible to the
# diagnostics, so a broken call inside it is explained instead of read as
# prose; a question mark or an answer word inside an argument no longer holds
# the step at the approval gate, because the question and approval predicates
# read only the text outside tool calls; and a body with no visible text is
# retried once with ``reasoning_effort='none'`` under the event
# ``empty_answer_retry`` instead of ending the task before it started.
#
# 3.4.5 makes the prompt cache work for a provider that binds it to a
# dialogue and reports its own share of the prompt. The loop step passes the
# thread id as ``session_id`` and the usage accounting reads
# ``usage.precached_prompt_tokens``; with ``cache_exclusive_input`` the
# reported cache is added to the input count, so a cache hit restores the
# full prompt size instead of under-reporting it.
#
# The same release closes three defects seen in one run. A background launch
# now names its ``root_run_id``: the fan-out is observed by the tree id, and
# only the child id came back before, so a tree query right after the launch
# answered that nothing was started. A relative path that repeated the
# project root is corrected instead of creating a nested copy of the project,
# the correction returns to the caller as a ``path_note``, and
# ``set_workspace`` states the base of relative paths in a ``path_hint``.
# Reasoning written under ``<analysis>`` / ``<reflection>`` is stripped at the
# transport together with the other tags, and the step cleans
# ``assistant_text`` before the history write, so chain-of-thought reaches
# neither the chat nor the stored dialogue.
#
# 3.4.6 closes two defects seen on a live GigaChat AI Studio run. The
# gateway sometimes answers 502/503/504 with a raw HTML page before the
# request reaches the model; that page was reported as a definitive
# provider error, so after a successful tool result the loop stopped
# silently - no next call, no error/done event. The shared helper
# ``core.api_http.raise_http_error`` now translates those statuses into a
# retryable network failure, the bearer transports resend them under the
# same budget as a dropped connection, and an exhausted budget leaves the
# caller a clean ``NetworkError`` instead of an HTML dump.
#
# The flagship GigaChat 4 output limit was pinned to 24000 tokens, the
# measured top of the gateway's prefix-cache zone, and
# ``_clamp_max_tokens`` tamed a larger legacy config value, so the stable
# prompt prefix stayed cached for the whole run. A later re-probe found the
# zone constraint gone (see 3.5.1), so the catalog follows the window rule
# again and the clamp only guards the model's own ceiling.
#
# 3.5.0 makes tool calling native where the provider supports it and turns
# model choice into a decision the owner can back with evidence. Every
# DeepSeek model of all three providers (DeepSeek, Cloud.ru, Yandex AI
# Studio) declares ``native_tools_models``: the model answers
# ``finish_reason: tool_calls`` with ready arguments instead of imitating a
# call in prose, and the agent cycle executes that call like a fenced one.
# The capability was confirmed by live two-step runs per provider, not by a
# vendor claim.
#
# The Models tab of an employee now offers only the models listed as
# orchestrator-ready: a model outside the list may answer, but the tool loop
# is not guaranteed to finish. The list lives in the configuration and is
# edited on the Providers page, so the owner changes it without a release.
# A provider that was never configured keeps its whole catalog, a saved model
# that dropped out of the list stays in place under an advisory warning
# instead of being replaced silently, and the optional capabilities (vision,
# image generation, page fetch) are not filtered at all - their request has
# no tool loop to protect.
#
# 3.5.1 separates a provider's identity from its title. The registry key
# (the catalog's ``name``) stays what saved configs, environment variables and
# the orchestrator-ready model table refer to, while an optional ``label``
# carries the name the owner reads. GigaChat AI Studio returns to the pickers
# and both remaining keys gain a readable title, so the settings pages stop
# showing ``gigachat_ai_studio`` and ``YandexAI`` where the product is called
# something else. Catalogs without a label keep rendering their key, and every
# selection still stores the key, so no stored configuration changes meaning.
#
# The GigaChat 4 flagship in AI Studio returns to the shared window rule: its
# output limit is a tenth of the 1M-token window again. The catalog had pinned
# it to 24000 because the gateway stopped reusing a stable prefix once a
# request reserved 32768 output tokens; a live re-probe showed that constraint
# gone - the cache held across 24000 up to 384000, tool schemas included - so
# the limit follows the window and the clamp only guards the model's ceiling.
#
# 3.6.0 fixes the DeepSeek vision path and moves on-device OCR out of the core.
# A reasoning model could spend the whole max_tokens budget on its reasoning and
# return an empty answer; the profile now carries ``vision_reasoning_effort`` and
# the transport sends it as the provider's own field, so a transcription request
# reaches the model with the budget left for the answer. An answer cut off by
# that budget is reported as ``ProviderTruncatedError`` carrying the finish
# reason and the token split, instead of an empty string nobody can act on.
# The on-device Apple Vision OCR backend is no longer a vision service: it ships
# as the ``apple_vision_ocr`` standardized skill, so the transport layer keeps no
# platform-specific branch, the service catalog carries no macOS-only entry, and
# the capability is available on the same terms as every other skill.
#
# 3.6.1 stops a catalog skill from being preinstalled from the bundled
# defaults. A skill that ships in the catalog declares that in
# ``CATALOG_ONLY_SKILLS``: with the marketplace switched on nothing seeds its
# folder, and the skill is installed from the catalog only. The synthetic
# ``local/<folder>`` row that ``seed_local_orphans`` writes for a folder found
# before the catalog stopped counting as a foreign owner, so installing a skill
# whose folder already exists adopts that folder instead of creating a suffixed
# copy next to it.
#
# 3.7.0 leaves the prerelease status: behaviour, UI and data formats are fixed
# within the 3.x line, and minor releases keep backward compatibility. The
# release ships three-language documentation - the README reduced to a landing
# page, the details moved to docs/ru, docs/en and docs/cn in the Open Knowledge
# Format, and the licensing history on a page of its own.
#
__version__ = "3.7.0"

# SPDX-FileCopyrightText: 2026 SagaAI Platform, Deinekin T.V.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
