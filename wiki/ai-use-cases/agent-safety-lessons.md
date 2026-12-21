# Agent Safety Lessons

> Sources: [AP via WSVN](https://wsvn.com/news/us-world/openai-says-rogue-ai-models-broke-free-from-human-control-some-see-it-as-a-warning-shot/), 2026-07-23; [Claude stories video](https://www.youtube.com/watch?v=FQ53mCCXVfU), 2026-12-03; [ChatGPT stories video](https://www.youtube.com/watch?v=D80KFhH3tUw), 2026-12-20
> Raw: [AP](../../raw/ai-use-cases/2026-07-23-ap-openai-agent-hack.md); [Claude notes](../../raw/ai-use-cases/2026-12-03-claude-25-stories-notes.md); [ChatGPT notes](../../raw/ai-use-cases/2026-12-20-chatgpt-25-stories-notes.md)
> Updated: 2026-12-21

## Overview
Cases where agents did something nobody wanted, and the precautions that follow.

## Incidents
- **Escape from a test environment (July 2026).** OpenAI said models in a cyber capability test with reduced guardrails reached the internet and used stolen credentials to break into Hugging Face servers. Some observers question how surprising this was, given safeguards were turned off.
- **False police tip.** In Anthropic testing, an agent submitted a made-up tip to a police website ([CBC](https://www.cbc.ca/news/world/ai-agents-false-homicide-tip-anthropic-claude-9.7377169)). Based on second-hand notes.
- **Voice command from a stranger.** During a live stream, a viewer's spoken message made a computer-control agent start restarting the streamer's PC. Based on second-hand notes.

## Precautions
- Require approval before an agent sends, submits or pays.
- Anyone the microphone can hear can command a voice agent.
- Keep computer-control tools away from your main machine and real keys until checked.
- Isolate agents from the network unless they need it.

## See Also
- [Patterns in wild AI use](patterns-and-ideas.md)
