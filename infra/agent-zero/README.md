# Agent Zero deployment — SomaFoodTracking profile & project

Versioned definitions of the dedicated Agent Zero profile and project created
for SomaFoodTracking on the SOMA AI agent (`agente.soma.lat`, container
`soma-agent-zero` on the Loyallia server). **Only these two paths are owned by
this repository** — nothing else on the agent is touched:

| Repo path | Deployed to (container) |
|---|---|
| `profiles/somafoodtracking/` | `/a0/usr/agents/somafoodtracking/` |
| `projects/somafoodtracking/project.json` | `/a0/usr/projects/somafoodtracking/.a0proj/project.json` |

## Deployment (manual, from a machine with access to the server)

```bash
tar -cf - usr | ssh <server> 'docker exec -i soma-agent-zero sh -c "cd /a0 && tar -xf -"'
# then remove macOS AppleDouble files if created:
# find /a0/usr/agents/somafoodtracking /a0/usr/projects/somafoodtracking -name "._*" -delete
```

## Profile layout (Agent Zero conventions)

```
somafoodtracking/
├── agent.yaml                              # title / description / context (identity)
├── prompts/agent.system.main.specifics.md  # role spec (the canonical override slot)
└── plugins/_model_config/config.json       # model preset selection
```

Rules followed (from the Agent Zero docs):
- User profiles live in `/a0/usr/agents/<name>/` — bundled `/a0/agents` is never modified.
- `agent.yaml` carries only `title`, `description`, `context`.
- Behaviour goes in `prompts/agent.system.main.specifics.md`.
- Profile directory name (`somafoodtracking`) is the key used by `api_message`
  `agent_profile` and by `call_subordinate` delegation.

## Project

`somafoodtracking` — activated via `api_message` `project_name`. Title
"SomaFoodTracking", brand color `#FF4D00`, instructions embedded in
`project.json`.

## Interaction hygiene (ADR-SFT-006)

The platform deletes agent chats it no longer needs:
- one-shot capabilities (assist_capture / lot_story / recall_risk) call
  `api_terminate_chat` immediately after their reply;
- multi-turn `ask` conversations are deleted via `POST /api/v1/ai/ask/end`
  (which calls `api_terminate_chat`).
