# Use Pose Links with an agent

Extract the archive into a trusted workspace. Keep the folder named `pose-links`, with SKILL.md at its root. Choose a location according to the host. A window showing a skill name is not proof the runtime is present.

| Host | Project location |
| --- | --- |
| Codex | `.agents/skills/pose-links/` |
| Claude Code | `.claude/skills/pose-links/` |
| Google Antigravity | `.agents/skills/pose-links/` |
| Another Agent Skills client | Its documented skills directory |
| An agent without skill discovery | Open `pose-links/SKILL.md` directly and resolve its relative paths |

For one shared project, keep one canonical folder and direct other agents to its SKILL.md, or copy it to the required locations. Reload skills or start a fresh session if the host caches discovery. The portable archive has no host-specific tool calls, background hooks or install script. Hosts without local execution can prepare instructions or review the files, but need a machine with command access to generate a take.

The Windows edition includes Rhubarb 1.14.0 for Windows, its speech data and upstream notices in tools/LICENSE.md. Keep executable packages out of source control unless the project explicitly distributes dependencies. The source edition works across platforms with a compatible local Rhubarb executable or previously aligned cues. Review the engine code and any executable before enabling it. This package never downloads an engine, speech model or dependency automatically.

Example request

> Use Pose Links to animate the speaker in my scene from this recording. Keep the eyes focused on the listener, use subtle brow accents, and let the smile appear on the last line. Save an editable copy with the audio.

See [Agent Skills specification](https://agentskills.io/specification), [Claude Code skills](https://code.claude.com/docs/en/skills), [Antigravity skills](https://antigravity.google/docs/skills/), [Codex skills](https://developers.openai.com/codex/skills/).
