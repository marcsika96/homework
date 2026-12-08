# Demo video

**Link:** https://drive.google.com/file/d/1LaFx0tgulPerqjVmg1QhocnPjtty1_r-/view?usp=drive_link

- **Length:** 4:57. English voice-over, with English subtitles burned in.
- **Content:** a screen capture of the real system. No slides.

## Chapters

| Time | Part |
|---|---|
| 0:00 | The problem: reviewing a commit of code that AI coding agents wrote |
| 0:33 | Architecture: the LangGraph state graph (`docs/architecture.md`) and why `create_agent` was not enough |
| 2:12 | Live demo: `reviewgraph review --verbose` on a real commit of the target repository |
| 3:23 | Edge case: a commit without Python changes is not reviewed, and no model is called |
| 3:37 | Evaluation: the main results from `EVALUATION.md` and one failure case |
| 4:47 | What I would change |

## The demo run

```
reviewgraph review --repo C:/Work/dance-studio-webapp --commit 13680ed --verbose --out out/video
```

- **What it reviews:** the agent reviews `app/studio/database/classes.py` at commit `13680ed`, with `gemini-3.5-flash` on the free tier.
- **What `--verbose` shows:** every graph step as it runs:
  - three look-ups (`search_code`, `read_file`, `search_code`), each executed by `run_tools` and counted against the budget;
  - then `write_findings` and `finalize`.
- **Result:** no findings. 6 LLM calls, 3 tool calls, 27,697 tokens in and 1,200 out.
- **Edge cases on screen:** an unknown commit (`0000000`: one-line error, exit code 2) and a commit with no Python code under `app/studio/` (`807a50a`: "Nothing to review"). The voice-over explains the second. Neither one calls the model.
- **Cuts:** the run took 541 s, so the waiting time is cut out of the video. Nothing else in the run was changed.

The numbers in the evaluation part come from `EVALUATION.md`. That evaluation uses `qwen3.5:9b` on Colab, not Gemini; the reason is under "Changes from the specification" in `EVALUATION.md`.
