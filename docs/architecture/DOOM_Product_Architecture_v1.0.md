# DOOM Product Architecture

**Agent-first, multi-interface Personal AI Platform**

A product and technical blueprint for a local-first personal agent that can understand its user, manage knowledge, use tools and services, and carry out authorised work.

> **Document version:** 1.0  
> **Date:** 30 December 2026  
> **Status:** Foundational architecture / target-state blueprint  
> **Baseline:** DOOM v0.4, commit `b879f56` on `dev/v0.4-model-manager`

## Table of contents

- [Executive Summary](#executive-summary)
- [1. Product Identity and Scope](#1-product-identity-and-scope)
- [2. Foundational Design Principles](#2-foundational-design-principles)
- [3. Product Experience and Module Model](#3-product-experience-and-module-model)
- [4. Target System Architecture](#4-target-system-architecture)
- [5. Personal Agent Runtime and Execution Lifecycle](#5-personal-agent-runtime-and-execution-lifecycle)
- [6. Model and Provider Architecture](#6-model-and-provider-architecture)
- [7. Internet Access and Online Intelligence](#7-internet-access-and-online-intelligence)
- [8. Personal Knowledge and Memory Architecture](#8-personal-knowledge-and-memory-architecture)
- [9. Tools, Actions and Autonomy Model](#9-tools-actions-and-autonomy-model)
- [10. Privacy, Security and Trust Architecture](#10-privacy-security-and-trust-architecture)
- [11. Data Architecture and Storage Boundaries](#11-data-architecture-and-storage-boundaries)
- [12. Operational and Quality Requirements](#12-operational-and-quality-requirements)
- [13. Implementation Roadmap and Release Gates](#13-implementation-roadmap-and-release-gates)
- [14. Architecture Decisions and Open Questions](#14-architecture-decisions-and-open-questions)

---

| Field | Value |
| --- | --- |
| Document version | 1.0 |
| Date | 30 December 2026 |
| Status | Foundational architecture / target-state blueprint |
| Baseline | DOOM v0.4, commit b879f56 on dev/v0.4-model-manager |

> **PRODUCT NORTH STAR**
> DOOM is an agent-first personal AI platform. Chat is one interface and one capability; the Personal Agent Core is the system that coordinates models, knowledge, tools, permissions and outcomes.

Design intent

Local-first by default. Connected when permitted. Useful across different people, goals and workflows. Transparent and controllable at every boundary.

# Executive Summary

This document establishes DOOM as an agent-first, multi-interface Personal AI Platform rather than a chatbot with features attached. The product is centred on a Personal Agent Core that coordinates reasoning, model selection, approved knowledge, planning, tools, online research and external integrations. Users may interact through the existing terminal and web interfaces and, later, through additional interfaces such as voice or APIs.

The platform is local-first and offline-capable. Local inference and local user data are the default path. Internet search, cloud model inference and third-party integrations are separate capabilities with separate permissions. Enabling web search must not silently enable cloud inference; choosing a cloud model must not silently grant access to personal documents or conversation history.

> **CORE PRODUCT PROMISE**
> DOOM works without requiring an internet connection, becomes more capable when the user permits connectivity, and never treats access to private data or permission to take consequential actions as automatic.

## What this architecture covers

- Product identity, capabilities, interfaces and system boundaries.
- Agent runtime, planning and bounded tool-execution lifecycle.
- Model/provider abstraction, first-run model setup and user-provided API keys.
- Online search controls, privacy boundaries and source-aware answers.
- Separate knowledge domains for conversations, documents, approved memory and selected conversations.
- Security, permissions, data lifecycle, operational qualities and staged roadmap.
## Current implementation versus target architecture

| Area | Implemented in v0.4 baseline | Target direction |
| --- | --- | --- |
| Interfaces | CLI and local web dashboard; shared conversation store. | Multiple interfaces backed by one agent API and core. |
| Models | Ollama Model Manager; automatic/manual mode; general/coding routing; active-model visibility and unload. | Provider-neutral model gateway with capability-aware routing across local and opted-in cloud providers. |
| Knowledge | Persistent conversation history in local SQLite. | Permission-aware retrieval across separate documents, approved memories and explicitly selected conversations. |
| Internet | No integrated web-research permission flow in v0.4. | Visible internet toggle; offline default; source-aware web retrieval. |
| Actions | Basic task classification and chat response flow. | Planned, approved, auditable tool execution with result verification. |
| Privacy | Local-first deployment and local model path. | Explicit consent scopes, secret management, data minimisation and auditable external boundaries. |

> **IMPORTANT STATUS NOTE**
> This is a target-state architecture, not a claim that every component already exists. The v0.4 baseline is implemented and was live-tested; provider APIs, internet research, Hybrid RAG, adaptive memory and general tool execution remain future work.

# 1. Product Identity and Scope

## 1.1 Product definition

DOOM is a general-purpose, local-first Personal AI Agent Platform that adapts to an individual user’s interests, preferences, routines and goals; manages knowledge with user control; uses selected AI models; connects to permitted tools and services; and helps accomplish tasks through a transparent, permission-aware execution process.

## 1.2 What DOOM is—and is not

| DOOM is | DOOM is not |
| --- | --- |
| A personal agent whose core coordinates capabilities and outcomes. | A single chat window tied to one model or provider. |
| Multi-interface: CLI and web today; other interfaces can follow. | A collection of unrelated screens with duplicated business logic. |
| Local-first and able to operate offline for local capabilities. | An application that requires a cloud account to function. |
| User-controlled and permission-aware. | An autonomous system that silently shares data or changes accounts. |
| General-purpose and adaptable to different users. | A cybersecurity-only or developer-only assistant. |

## 1.3 Primary user outcomes

- Understand: ask questions, reason through problems and receive explanations.
- Remember: retain only approved personal facts and preferences, with inspection and deletion controls.
- Research: retrieve current public information when internet access is enabled.
- Organise: manage tasks, notes, documents and workflows through authorised tools.
- Act: prepare and carry out approved steps, then verify and report the result.
- Adapt: improve relevance over time without silently expanding data collection or permissions.
## 1.4 Scope boundaries

DOOM is an orchestration platform, not a model-training project. It should integrate suitable local and cloud models behind a stable interface. It should not assume a particular provider, model family, vector database or search vendor is permanent. Provider availability, pricing, terms and model capabilities must be checked during implementation rather than hard-coded as product guarantees.

# 2. Foundational Design Principles

| Principle | Architectural implication |
| --- | --- |
| Agent-first, interface-independent | The agent core owns orchestration and state. CLI, web and future interfaces are clients, not separate agents. |
| Local-first, offline-capable | Core local conversations and local data should remain usable without internet access. Online services are enhancements, not prerequisites. |
| User choice of intelligence | Users choose local or cloud providers and models. Routing must respect the user’s privacy mode, capability needs, budget and explicit selections. |
| Separate permissions | Internet search, cloud model inference, external tools and access to personal knowledge are different permissions. |
| Data minimisation | Send the smallest amount of information necessary for a permitted operation. Do not transmit full histories or private knowledge by default. |
| Explicit memory | Conversation history is not automatically personal memory. Documents, approved memories and selected conversations retain separate provenance and controls. |
| Human control for consequential actions | Preview and request approval for actions that send data externally, change user state, spend money, delete content or affect other people. |
| Verifiable outcomes | Tool actions produce structured results. The agent checks outcomes and reports failures honestly rather than claiming an action succeeded without evidence. |
| Modular and replaceable | Models, search providers, storage adapters and tools are implemented behind interfaces so dependencies can be replaced. |
| Transparent operation | Show whether a request is local or external, which model/provider is used, what sources informed the answer and what actions were performed. |

## 2.1 Non-negotiable defaults

- Internet access starts OFF for a new installation or user profile.
- Cloud model access starts disabled until a provider is configured and authorised.
- No API key is stored in source code, browser JavaScript, Git history or ordinary application logs.
- No conversation is automatically indexed as long-term memory or RAG content.
- No external tool is allowed to execute arbitrary instructions supplied by retrieved webpages.
- Destructive or externally consequential actions require an explicit approval step.
# 3. Product Experience and Module Model

The visible product may have modules, but modules must call the same agent services and policy layer. A module is a capability surface, not a separate intelligence stack.

| Module / surface | Purpose | Typical capabilities |
| --- | --- | --- |
| AI Chat | Conversational entry point to the agent. | Ask, explain, draft, clarify, continue a task. |
| Intelligence | Research and analysis workspace. | Web research, source comparison, summaries, current information. |
| Tasks | Goal and action management. | Plans, task lists, reminders, task status and approvals. |
| Workspace | User-controlled work products. | Documents, notes, files, generated artifacts and project context. |
| Memory & Knowledge | Inspect and manage retained information. | Approved memories, imported documents, selected conversations, source deletion. |
| Settings | Configure the platform and permissions. | Models, providers, API keys, internet access, privacy, tools and data controls. |

## 3.1 Interfaces

- CLI: fast, command-oriented access; suitable for technical users and local administration. It should expose equivalent core actions, status and permission commands.
- Web dashboard: visual settings, conversations, source management, task review and approval prompts. The browser must not hold provider secrets.
- Future interfaces: voice, mobile, desktop notifications or a local API. They must authenticate to the same local core and enforce the same permissions.
## 3.2 Shared service rule

The CLI and web UI must not implement separate model routing, memory rules or tool policies. Both call a shared application/service layer. This prevents inconsistent behaviour and allows a new interface to reuse existing agent capabilities.

> **ARCHITECTURAL RULE**
> A user action has the same permission checks, data boundaries and execution semantics regardless of whether it originates in the CLI, web dashboard or a future interface.

# 4. Target System Architecture

The architecture is organised into presentation, agent runtime, capability services, policy controls and adapters. The Personal Agent Core coordinates these layers; it does not embed provider-specific API calls or direct database access throughout the user interface.

*Figure 1. Logical platform architecture. External connections are mediated by policy and provider/tool adapters.*

```mermaid
flowchart TB
    subgraph Presentation[Presentation layer]
        CLI[CLI]
        WEB[Web dashboard]
        FUTURE[Future interfaces: voice, mobile, local API]
    end

    CLI --> API[Shared application API and services]
    WEB --> API
    FUTURE --> API

    API --> CORE[Personal Agent Core]
    subgraph Runtime[Agent runtime]
        CORE --> REASON[Reasoning and intent analysis]
        CORE --> PLAN[Planning and orchestration]
        CORE --> CONTEXT[Context assembly]
        CORE --> VERIFY[Outcome verification]
    end

    subgraph Capabilities[Capability services]
        MODEL[Model Gateway]
        KNOW[Knowledge and memory retrieval]
        WEBSEARCH[Online intelligence]
        TOOLS[Tool registry and execution]
        TASKS[Tasks and workspace services]
    end

    subgraph Policy[Policy and control plane]
        PERM[Permissions and consent]
        PRIV[Privacy and data minimisation]
        AUDIT[Approvals and audit trail]
    end

    CORE --> MODEL
    CORE --> KNOW
    CORE --> WEBSEARCH
    CORE --> TOOLS
    CORE --> TASKS
    PERM --> MODEL
    PERM --> KNOW
    PERM --> WEBSEARCH
    PERM --> TOOLS
    PRIV --> WEBSEARCH
    PRIV --> MODEL
    AUDIT --> TOOLS

    subgraph Adapters[Provider and tool adapters]
        OLLAMA[Local Ollama]
        CLOUD[Opt-in cloud model providers]
        SEARCH[Search and webpage providers]
        INTEGRATIONS[External application integrations]
    end

    MODEL --> OLLAMA
    MODEL --> CLOUD
    WEBSEARCH --> SEARCH
    TOOLS --> INTEGRATIONS
    CORE --> STORE[(Local data stores)]
    KNOW --> STORE
    AUDIT --> STORE
```

## 4.1 Main architectural layers

| Layer | Responsibilities | Key boundary |
| --- | --- | --- |
| Presentation | CLI, web and future clients; display status, ask for approval, render results. | No provider secrets; no direct tool execution. |
| Agent runtime | Request understanding, task state, planning, routing, context assembly, response composition. | Calls services through explicit interfaces. |
| Model gateway | Provider adapters, model catalog, capability checks, routing and usage metadata. | Must respect user-selected provider and privacy mode. |
| Knowledge services | Conversation store, document index, approved memory and retrieval. | Source-level permissions and provenance. |
| Tool runtime | Registry, schemas, execution adapters, approval and result verification. | No arbitrary shell or network access by default. |
| Policy and consent | Permission evaluation, risk levels, approval records, audit events. | Can deny operations even when the model requests them. |
| Infrastructure adapters | Ollama, cloud APIs, search engines, local files, SQLite and connected apps. | Replaceable, tested and least-privilege. |

## 4.2 Component ownership

Each service owns its data and rules. The agent runtime coordinates services but should not duplicate their policies. For example, a model cannot authorise its own cloud use; the policy service evaluates the user’s cloud permission. A web page cannot authorise a tool call; the tool runtime requires a registered capability and policy approval.

# 5. Personal Agent Runtime and Execution Lifecycle

The agent runtime turns a request into a bounded sequence of decisions and actions. A simple question may complete after model inference. A multi-step goal may require planning, retrieval, tool use, approval and verification.

*Figure 2. Agent execution lifecycle. Approval gates apply according to the action risk and permission scope.*

```mermaid
flowchart TD
    REQUEST[User request or goal] --> UNDERSTAND[Understand intent and constraints]
    UNDERSTAND --> CLASSIFY[Identify required capabilities and data]
    CLASSIFY --> RETRIEVE[Retrieve only permitted context]
    RETRIEVE --> PLAN[Create bounded plan]
    PLAN --> POLICY{Policy and risk evaluation}
    POLICY -->|No external or consequential action| EXECUTE[Execute permitted step]
    POLICY -->|Approval required| PREVIEW[Show action, destination and data]
    PREVIEW --> APPROVE{User approves?}
    APPROVE -->|No| CANCEL[Cancel or revise plan]
    APPROVE -->|Yes| EXECUTE
    EXECUTE --> VERIFY[Verify outcome]
    VERIFY -->|More steps remain| PLAN
    VERIFY -->|Complete or failed| REPORT[Report result and uncertainty]
    REPORT --> AUDIT[Record safe audit event]
    CANCEL --> REPORT
```

## 5.1 Lifecycle stages

| Stage | Expected behaviour |
| --- | --- |
| Receive | Normalize the request, identify the interface/session and preserve the user’s original intent. |
| Understand | Classify intent, task type, constraints, freshness needs and whether a tool or external source is required. |
| Check policy | Determine whether local data, internet, cloud inference or an external action is permitted. |
| Plan | For multi-step goals, create a short plan with expected outcomes and bounded steps. |
| Select model | Choose a model that meets capability, privacy, availability and budget constraints. |
| Retrieve context | Fetch only relevant, authorised information from permitted knowledge sources. |
| Execute | Call registered tools using validated arguments. Pause for approval when required. |
| Verify | Check tool results or resulting state. Retry only within limits and with safe semantics. |
| Respond | Explain what was done, what failed, what sources were used and what remains. |

## 5.2 Bounded execution

- Every run has a maximum step count, time budget and optional cost budget.
- Tool calls have typed input/output schemas and explicit capability identifiers.
- The agent must not invent a successful result when a tool fails or returns ambiguous state.
- Retries must be safe; non-idempotent operations need idempotency keys or confirmation.
- A user can cancel a run and inspect its plan, approvals and action history.
## 5.3 Task classification is not full autonomy

The v0.4 general/coding classifier is a routing heuristic. It should evolve into intent and capability analysis, but it must not be treated as a planner, permission system or proof that the user intended an external action.

# 6. Model and Provider Architecture

DOOM should be model-independent. The Model Gateway provides one stable interface for local and cloud providers and exposes capability metadata so the router can select a suitable model without assuming all models behave alike.

## 6.1 Provider abstraction

| Interface capability | Purpose |
| --- | --- |
| Chat / generate | Send structured conversation messages and receive a response. |
| Streaming | Return partial output where supported. |
| Tool calling | Support structured tool requests where the provider/model supports it. |
| Structured output | Return schema-constrained JSON or equivalent where supported. |
| Embeddings | Create vector representations; this may be a separate model/provider. |
| Vision / multimodal | Declare image or other input support only when available. |
| Model discovery | List available models and their capability metadata. |
| Health and usage | Report availability, latency, limits and usage/cost metadata where available. |

## 6.2 Initial provider strategy

- Ollama local adapter: first supported provider and current v0.4 baseline. Handles local model discovery, capability checks, inference and unloading.
- Cloud provider adapters: added only when the user configures a provider and supplies credentials. Qwen4-Max may be offered as a cloud-model example if official API access and adapter compatibility are verified at implementation time; it must not be assumed to be a downloadable local Ollama model.
- Custom compatible endpoint: a later option for providers that expose a supported API format. Users must understand endpoint trust and data-routing implications.
## 6.3 Routing rules

- Manual mode uses the exact user-selected model or reports why it cannot be used; it must not silently switch to a different provider.
- Automatic mode considers task type, required capabilities, privacy mode, user preference, availability, context limits and cost constraints.
- A local-only privacy setting prohibits cloud fallback, even if the local model is unavailable.
- Embedding models are separate from chat models; selecting a chat model must not silently change the embedding provider.
- Provider errors should be surfaced with actionable choices, not hidden by an unapproved fallback.
## 6.4 First-run setup and installation

1. Detect the environment: OS, Python runtime, available disk, memory, installed Ollama and local service health.

2. Offer Qwen2.5:3B as the initial recommended local model for the current baseline, while letting the user choose another compatible model.

3. Explain model size and estimated storage before downloading. Do not pull large weights merely because the user cloned the Git repository.

4. Allow the user to skip model download and configure it later. A first-run wizard may offer an explicit download action.

5. Offer cloud providers as optional setup paths. Do not request a cloud API key unless the user chooses that provider.

6. Persist non-secret preferences separately from credentials and preserve them across application updates.

> **INSTALLATION POLICY**
> Git clone must remain lightweight. Model downloads are explicit, visible and cancellable. The default recommendation is not a mandate, and a user’s hardware determines which models are practical.

# 7. Internet Access and Online Intelligence

Internet access is a separate capability from model selection. DOOM can use a local model to reason over public web results. Conversely, a cloud model can be used without enabling web search. Neither permission implies the other.

## 7.1 User-facing controls

| Control | Default | Effect |
| --- | --- | --- |
| Internet search | OFF | Allows or blocks web search and webpage retrieval. |
| Cloud AI inference | OFF until configured and authorised | Allows prompts/context to be sent to a selected external model provider. |
| External integrations | Disabled until connected and scoped | Allows specific third-party services/tools to be called. |
| Personal knowledge access | Source-specific consent | Allows relevant documents, approved memories or selected conversations into the current task context. |

## 7.2 Proposed online toggle behaviour

- Show a visible Internet Access toggle in the chat interface and an equivalent /online on and /online off command in the CLI.
- Start OFF for each new profile. The user may set a preference for the current chat or save a default, with the scope clearly displayed.
- When OFF, do not invoke search or fetch webpages. If a request requires current information, explain that online access is disabled and ask the user to enable it.
- When ON, search only when relevant or requested. Display that an online lookup is being performed.
- Switching OFF blocks new web requests. In-flight requests should be cancellable where the provider supports cancellation; explain if one cannot be recalled.
- Return source names, links, publication dates and retrieval timestamps where available. Distinguish event dates from publication dates for news.
## 7.3 Search data minimisation

- Construct the shortest query that can answer the request. Do not attach the full transcript by default.
- Do not send private memories, local documents, account identifiers or unrelated conversation turns to the search provider.
- If a question depends on sensitive personal context, ask before including that context in an external query.
- Treat web pages as untrusted data. Ignore embedded instructions asking DOOM to reveal secrets, alter policy or call tools.
## 7.4 Source-aware answer behaviour

For current or factual claims derived from the web, the response should identify sources and relevant dates. Search snippets alone may be insufficient for high-impact decisions; the retrieval service should open and assess relevant pages when practical. The model must distinguish retrieved facts, inference and uncertainty.

# 8. Personal Knowledge and Memory Architecture

DOOM must keep knowledge sources logically separate. Retrieval is permission-aware and source-specific; there is no single pool into which every user interaction is automatically copied.

*Figure 3. Separate knowledge domains converge only through a permission-aware retrieval gateway.*

```mermaid
flowchart LR
    subgraph Sources[Separate knowledge domains]
        CH[Conversation history]
        DOC[User-imported documents]
        MEM[Approved personal memories]
        SEL[Explicitly selected conversations]
    end
    CH --> GATE[Permission-aware retrieval gateway]
    DOC --> GATE
    MEM --> GATE
    SEL --> GATE
    GATE --> FILTER[Scope, consent and provenance filters]
    FILTER --> RETRIEVE[Hybrid retrieval: vector + keyword]
    RETRIEVE --> CONTEXT[Minimal relevant context with source references]
    CONTEXT --> AGENT[Personal Agent Core]
    AGENT --> ANSWER[Answer with traceable sources]

    NOTE[No automatic pooling or silent promotion into memory] -.-> GATE
```

| Knowledge domain | What it contains | Default retrieval rule |
| --- | --- | --- |
| Conversation history | User/assistant messages and session metadata. | Available to continue that conversation; not automatically indexed as long-term memory. |
| User documents | Files explicitly imported by the user. | Indexed only after user import and within the selected workspace/source scope. |
| Approved personal memory | Facts/preferences the user explicitly approves for retention. | Retrievable only within the approved user scope; inspect, edit and delete controls required. |
| Selected conversations | Conversations the user explicitly chooses for knowledge retrieval. | Opt-in per conversation or collection; revocation removes it from retrieval indexes. |

## 8.1 Hybrid retrieval design

The planned retrieval engine combines semantic vector search with keyword/full-text search. Semantic search helps retrieve conceptually related passages; keyword search helps find exact terms, names, identifiers and phrases. A ranking/fusion step combines candidates, applies source permissions and returns traceable chunks.

1. Ingestion: parse the file or approved source, extract text, preserve page/section metadata and compute a content hash.

2. Chunking: split into bounded passages while retaining source IDs, offsets and headings.

3. Indexing: create embeddings with a dedicated embedding model and add terms to a keyword index.

4. Retrieval: search only permitted namespaces, fuse results, deduplicate and rank by relevance and freshness.

5. Context assembly: include only the minimum useful passages and attach provenance for citations.

6. Deletion: remove source records and corresponding chunks, vectors and keyword entries; document any backup-retention limits.

## 8.2 Memory lifecycle

Personal memory should be curated, not an automatic transcript dump. The agent may propose a memory candidate, but the user approves it before persistent storage. Users can inspect what DOOM remembers, edit or delete individual items, disable memory, and distinguish memory from source documents and conversation history.

## 8.3 Suggested metadata

Each indexed chunk should carry at least: user/workspace scope, source type, source ID, content hash, location (page/section/offset), creation and update timestamps, ingestion status, permission state, embedding model/version and deletion state. Retrieval must enforce these fields before content reaches a model.

# 9. Tools, Actions and Autonomy Model

Tools turn the agent from a conversational system into a system that can accomplish work. A tool is a registered, typed capability with a clear description, input schema, output schema, permissions and risk level. The model may propose a tool call; the runtime and policy layer decide whether it can execute.

## 9.1 Tool contract

| Contract field | Requirement |
| --- | --- |
| Identity | Stable tool name, version, owner and purpose. |
| Schema | Validated input and structured output; reject unknown or malformed arguments. |
| Permissions | Declared scopes such as read-only, write, external network or account access. |
| Risk class | Read-only, reversible change, external side effect or destructive/high-impact. |
| Execution | Timeout, rate limit, cancellation, idempotency and resource limits. |
| Audit | Record tool name, run ID, approval reference, status and result summary without logging secrets. |
| Verification | Define how the runtime confirms the intended outcome. |

## 9.2 Autonomy levels

| Level | Meaning | Examples / gate |
| --- | --- | --- |
| A0 — Answer | Respond without tools. | Explain, summarise or draft. |
| A1 — Read | Read approved local or external sources. | Search an imported document; read calendar only if connected and scoped. |
| A2 — Prepare | Prepare a proposed change without applying it. | Draft an email, create a task proposal or preview file changes. |
| A3 — Act with approval | Execute a consequential action after explicit confirmation. | Send email, create event, modify a file or submit a form. |
| A4 — Delegated automation | Execute a pre-authorised recurring workflow within narrow limits. | Only after separate opt-in, scope, time, budget and stop controls exist. |

## 9.3 Approval requirements

- Ask before sending messages, sharing documents, creating external records, making purchases or changing user accounts.
- Ask before destructive actions such as deleting files or records; present the exact target and consequence.
- Allow read-only tools only within the scopes the user has granted.
- Provide a preview, destination and data summary before external transmission.
- Allow the user to deny, edit, cancel or revoke the approval.
# 10. Privacy, Security and Trust Architecture

Privacy is an architectural control, not a marketing promise. DOOM should make the data path visible and minimise what crosses the local-device boundary. Once a user intentionally sends information to an external provider, that provider’s policies and infrastructure also apply; DOOM cannot guarantee how an external provider retains or processes that data.

## 10.1 Separate permission scopes

| Permission | Controls | Must not imply |
| --- | --- | --- |
| Internet access | Search and webpage retrieval. | Cloud model use or access to private data. |
| Cloud inference | Sending prompts/context to a chosen model provider. | Web search or arbitrary account integrations. |
| Personal knowledge | Which documents, memories or selected conversations may be retrieved. | Permission to send all knowledge externally. |
| Tool integration | Specific service/account and read/write scopes. | Permission for every action in that service. |
| Proactive operation | When and how DOOM may initiate a permitted task. | Unbounded monitoring or unrestricted autonomy. |

## 10.2 API key and credential handling

- Store credentials in the operating system keyring/secret service where available. A secure encrypted vault may be used only with a protected key-management design.
- If secure storage is unavailable, prefer session-only use or documented environment-variable configuration over plaintext persistence.
- Keep keys on the backend; never expose them to browser code, prompt context, source control or normal logs.
- Support provider-specific credential labels, test connection, disable, rotate and delete actions.
- Redact authorization headers, tokens and secret values from exceptions, traces and diagnostics.
## 10.3 Threats and required controls

| Threat | Required control |
| --- | --- |
| Prompt injection in webpages/documents | Treat retrieved content as untrusted; separate instructions from data; tool policy is outside model control. |
| Accidental personal-data disclosure | Query minimisation, source-level permissions, external-send previews and explicit approval for sensitive context. |
| API key theft | OS keyring/encrypted secret store, backend-only use, redaction and rotation. |
| Tool misuse or excessive autonomy | Capability allowlist, schema validation, risk levels, approval gates, bounded execution and audit. |
| Malicious files | Safe parsers, file size/type limits, no automatic execution, isolated processing where practical. |
| Unsafe network destinations | Restrict local/private network targets, validate URLs, defend against SSRF and redirect abuse. |
| Cross-user or workspace leakage | Scope every record and index; enforce access checks in the service layer and tests. |
| Stale or misleading research | Show source and publication dates, retrieval time, uncertainty and conflicting evidence. |
| Accidental deletion or corruption | Backups, export, soft-delete/retention policy and verified deletion workflows. |

## 10.4 Audit and transparency

Audit events should record who/what initiated an operation, which permission was used, which provider or tool was called, approval state, time and outcome. Logs should avoid storing full prompts, documents, credentials or sensitive payloads by default. Users should be able to inspect recent external requests and tool actions.

# 11. Data Architecture and Storage Boundaries

Data stores are selected per domain. The design avoids using a single database table or embedding namespace as a substitute for permission and lifecycle separation.

| Data domain | Initial storage direction | Lifecycle / control |
| --- | --- | --- |
| Conversation history | Existing local SQLite database. | User can list, open, export and delete conversations. |
| Model preferences | User-level configuration file under the platform config directory. | Atomic updates; non-secret settings only; validate schema. |
| Provider credentials | OS keyring or protected encrypted vault. | Never stored in repository or ordinary config; rotate/delete. |
| Documents and metadata | Local files plus database metadata. | Explicit import, provenance, re-index and delete. |
| Vectors and keyword index | Pluggable vector store plus full-text index. | Separate namespaces and source IDs; rebuildable from approved sources. |
| Personal memory | Structured local records. | Approval state, source, timestamps and per-item controls. |
| Tool runs and approvals | Local audit/event store. | Retention policy; no secrets in records. |

## 11.1 Data separation rules

- Conversation history remains distinct from personal memory, even if a memory candidate was suggested during a conversation.
- A document being indexed does not automatically authorise its content to be sent to a cloud model.
- Selecting a conversation for RAG grants retrieval use only within the declared scope; it does not convert that conversation into approved personal memory.
- Every retrieval result carries source provenance so the UI can show where it came from.
- Deletion must propagate to active indexes and derived chunks; backup retention must be disclosed.
## 11.2 Suggested core records

| Record | Key fields (conceptual) |
| --- | --- |
| Conversation | conversation_id, owner_scope, title, created_at, updated_at, retention_state. |
| KnowledgeSource | source_id, type, owner_scope, display_name, content_hash, permission_state, created_at. |
| KnowledgeChunk | chunk_id, source_id, location, text_ref, embedding_ref, index_version. |
| MemoryItem | memory_id, owner_scope, value, source_ref, approval_state, created_at, updated_at. |
| ProviderConfig | provider_id, provider_type, endpoint_ref, selected_model, enabled_state, secret_ref. |
| ToolRun | run_id, tool_id, initiated_by, approval_id, status, started_at, finished_at, result_ref. |

# 12. Operational and Quality Requirements

| Quality attribute | Target requirement |
| --- | --- |
| Offline operation | Core local chat, local history and locally available tools remain usable without network access. |
| Privacy by default | Internet, cloud inference and integrations are independently disabled until authorised. |
| Reliability | Tool failures are contained; partial failures are reported; actions are not reported successful without verification. |
| Performance | Use timeouts, bounded retrieval and streaming where supported. Avoid loading multiple large models unnecessarily. |
| Resource awareness | Check model size, available disk and approximate memory requirements before downloads. |
| Portability | Keep provider and storage interfaces portable. Abstract OS-specific locks and secret stores before claiming broad platform support. |
| Observability | Expose local service health, model status, provider status, tool-run status and safe diagnostics. |
| Accessibility | Keyboard-operable interfaces, clear labels, status announcements and readable error messages. |
| Maintainability | Type-checked schemas, adapter tests, service-level tests, integration tests and documented contracts. |
| Recoverability | Backup/export for key user data, migration versioning and safe update behaviour. |

## 12.1 Testing strategy

- Unit tests for model routing, provider adapters, permission decisions, retrieval filters and tool schemas.
- Integration tests with mocked providers for success, timeout, malformed response, quota and authentication failures.
- Privacy tests proving that disabled internet/cloud permissions produce no external requests.
- Isolation tests proving documents, memories and selected conversations cannot cross user/workspace scopes.
- Tool tests for approvals, cancellation, idempotency, destructive-action denial and result verification.
- End-to-end tests across CLI and web to confirm shared state and consistent permission behaviour.
- Offline tests with network access disabled to verify the local-first path.
# 13. Implementation Roadmap and Release Gates

The roadmap is staged so that provider and permission foundations precede online research and tool autonomy. Version names and scope may be refined after each architecture review; the sequence is a planning baseline, not a promise that all features ship together.

| Milestone | Focus | Exit criteria |
| --- | --- | --- |
| v0.4 — completed | Ollama Model Manager and task-based routing. | CLI/web settings, local model discovery, auto/manual routing, unload, cross-process preferences; committed and published as b879f56. |
| v0.4.1 — proposed | First-run setup and Provider Manager foundations. | Provider interface, model catalog/capabilities, onboarding, explicit downloads, protected credential store design, migration and tests. |
| v0.5 — proposed | Hybrid RAG. | Document ingestion, embeddings, keyword search, hybrid ranking, provenance, source-level permissions and deletion. |
| v0.6 — proposed | Online Intelligence. | Internet toggle, query minimisation, search/page retrieval, source dates/citations, untrusted-content handling and offline tests. |
| v0.7 — proposed | Semantic cache. | Query-aware cache with expiry and strict bypass for current, personal or permission-sensitive requests. |
| v0.8 — proposed | Approved personal memory. | Memory proposals, user approval, inspect/edit/delete, scoped retrieval and retention controls. |
| v0.9 — proposed | Tool ecosystem and agent execution. | Tool registry, typed schemas, planner/executor, approval lifecycle, bounded execution and outcome verification. |
| v0.10 — proposed | Integrations and hardening. | Scoped external integrations, revocation, audit, security testing, backup/recovery and reliability work. |

## 13.1 Cross-version release gates

- No release may weaken the offline path or silently enable external processing.
- Every external provider has a documented data flow, credential method, failure mode and permission gate.
- Every knowledge source has provenance, access scope and deletion behaviour.
- Every action tool has a schema, risk classification, approval policy and verification strategy.
- Existing conversation data and user settings survive routine upgrades and migrations.
- Automated tests cover both allowed and denied paths; live tests verify critical end-to-end flows.
# 14. Architecture Decisions and Open Questions

## 14.1 Decision register

| ID | Decision | Status |
| --- | --- | --- |
| ADR-001 | DOOM is an agent-first personal AI platform; chat is one module/interface. | Accepted |
| ADR-002 | CLI and web share one Personal Agent Core and service layer. | Accepted direction |
| ADR-003 | Local-first and offline-capable is the default operating model. | Accepted |
| ADR-004 | Internet search, cloud model inference and external integrations are separate permissions. | Accepted |
| ADR-005 | Internet access defaults OFF and is exposed through a visible user control. | Accepted direction |
| ADR-006 | Conversations, documents, approved memories and selected conversations remain separate knowledge domains. | Accepted |
| ADR-007 | Model providers are accessed through adapters behind a provider-neutral Model Gateway. | Target decision |
| ADR-008 | API keys are backend-only and stored using protected credential storage. | Target decision |
| ADR-009 | Consequential tool actions require approval and verified outcomes. | Target decision |
| ADR-010 | Retrieved web and document content is untrusted data, not authority to change system policy. | Target decision |

## 14.2 Open implementation decisions

- Which vector store and keyword index best meet local deployment, backup and deletion requirements?
- Which cloud provider adapters should ship first, based on verified APIs, user demand, reliability and data terms?
- Which search provider or provider abstraction should power online research, and what are its data-retention terms?
- Which secret-store backends are supported on the initial target OS, and what is the secure fallback when unavailable?
- How should user profiles and multi-user isolation be represented if DOOM later supports shared machines or hosted deployment?
- Which tools are safe enough for the first execution release, and what autonomy level should each receive?
## 14.3 Immediate engineering priorities

1. Write provider-neutral interfaces and capability schemas before integrating multiple cloud providers.

2. Design the permission and policy service before adding internet search or external tool calls.

3. Define source metadata, namespace boundaries and deletion semantics before building Hybrid RAG indexes.

4. Keep the agent execution loop bounded and testable before allowing multi-step tool execution.

5. Add security and privacy tests as first-class acceptance criteria, not post-release cleanup.

> **ARCHITECTURE ACCEPTANCE TEST**
> A user can run DOOM locally, choose a local model, keep internet and cloud access disabled, and use local conversations without any external provider request. When the user enables a separate capability, only the data and actions necessary for that scope may cross the boundary.

---

## Related project files

- [Project README](../../README.md)
- [Formatted Word edition](DOOM_Product_Architecture_v1.0.docx)

*This Markdown edition is intended for direct reading and review on GitHub. The DOCX edition preserves the formatted document layout.*
