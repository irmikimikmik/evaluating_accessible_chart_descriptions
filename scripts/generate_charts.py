"""Regenerate charts from their descriptions with a Gemini image model.

Each call is a single stateless request containing only the prompt below:
no system prompt, no chat history, no project context.

Study setting: all four levels concatenated (the default), temperature 1.0.
A run makes up to 3 attempts per chart (--max-attempts). The first 3 attempts
of a chart are image-only; from the 4th on, text output is also allowed so the
model can explain why it returns no image. Re-running the script continues the
same log until an image comes back.

Usage:
    export GEMINI_API_KEY=...
    python scripts/generate_charts.py --dry-run
    python scripts/generate_charts.py --model gemini-2.5-flash-image
    python scripts/generate_charts.py --levels L1 L2          # ablation
    python scripts/generate_charts.py --charts 1111 2231      # subset
"""

import argparse
import csv
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DESCRIPTIONS = REPO / "dataset/Bayir_Machado/derived/chart_descriptions.csv"
OUTPUTS = REPO / "outputs"

PROMPT = (
    "Generate a chart from the following description. Use only the information "
    "in the description. Do not use outside knowledge about the topic, the "
    "dataset, or real-world events, even if you recognize them. Output only one "
    "chart.\n"
    "Description: {Description}"
)


def build_description(row, levels):
    return " ".join(row[level].strip() for level in levels)


def generate_image(client, model, prompt, temperature, seed, modalities):
    from google.genai import types

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=modalities,
            temperature=temperature,
            seed=seed,
        ),
    )
    candidate = response.candidates[0] if response.candidates else None
    content = candidate.content if candidate else None
    parts = (content.parts if content else None) or []
    images = [p.inline_data for p in parts if p.inline_data]
    text = " ".join(p.text for p in parts if p.text)
    return (images[0] if images else None), text, response


def describe_failure(response):
    """Why Gemini returned no content: block reason, finish reason, message."""
    candidate = response.candidates[0] if response.candidates else None
    return {
        "finish_reason": str(candidate.finish_reason) if candidate else None,
        "finish_message": getattr(candidate, "finish_message", None),
        "prompt_feedback": str(response.prompt_feedback),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemini-2.5-flash-image")
    ap.add_argument("--levels", nargs="+", default=["L1", "L2", "L3", "L4"],
                    choices=["L1", "L2", "L3", "L4"])
    ap.add_argument("--charts", nargs="+", help="chart IDs; default all")
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--repeats", type=int, default=1,
                    help="samples per chart (files are <chart>_<n>.png)")
    ap.add_argument("--max-attempts", type=int, default=3,
                    help="tries per chart per run; each is logged in the .json")
    ap.add_argument("--text-from-attempt", type=int, default=3,
                    help="attempt number from which TEXT is also allowed in "
                         "the response (0 = first try)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the prompts and exit without calling the API")
    args = ap.parse_args()

    with open(DESCRIPTIONS, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.charts:
        rows = [r for r in rows if r["chart"] in args.charts]

    condition = "".join(args.levels)
    out_dir = OUTPUTS / args.model / f"T{args.temperature}" / condition
    out_dir.mkdir(parents=True, exist_ok=True)

    client = None
    if not args.dry_run:
        from google import genai
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    for row in rows:
        prompt = PROMPT.format(Description=build_description(row, args.levels))
        for n in range(args.repeats):
            stem = out_dir / f"{row['chart']}_{n}"
            if args.dry_run:
                print(f"--- {stem.name} ---\n{prompt}\n")
                continue
            if stem.with_suffix(".png").exists():
                print(f"skip {stem.name} (exists)")
                continue
            json_path = stem.with_suffix(".json")
            meta = (json.loads(json_path.read_text()) if json_path.exists()
                    else {"chart": row["chart"], "model": args.model,
                          "levels": args.levels, "temperature": args.temperature,
                          "prompt": prompt, "status": None, "attempts": []})
            # seeds continue from earlier runs so a re-run never repeats one
            first = len(meta["attempts"])
            for attempt in range(first, first + args.max_attempts):
                # image-only at first; later attempts also allow text so the
                # model can explain why it returns no image
                modalities = (["TEXT", "IMAGE"]
                              if attempt >= args.text_from_attempt else ["IMAGE"])
                record = {"attempt": attempt, "seed": attempt,
                          "modalities": modalities,
                          "time": datetime.now(timezone.utc).isoformat()}
                image = None
                try:
                    image, text, response = generate_image(
                        client, args.model, prompt, args.temperature, attempt,
                        modalities)
                    record.update(response_text=text,
                                  **describe_failure(response))
                    record["outcome"] = "image" if image else "no_image"
                except Exception as e:
                    record.update(outcome="error", error=repr(e))
                meta["attempts"].append(record)
                meta["status"] = ("ok" if image else "failed")
                meta["retries_needed"] = len(meta["attempts"]) - 1
                json_path.write_text(json.dumps(meta, indent=2))
                if image:
                    stem.with_suffix(".png").write_bytes(image.data)
                    print(f"saved {stem.with_suffix('.png').relative_to(REPO)} "
                          f"(attempt {attempt})")
                    break
                print(f"{stem.name} attempt {attempt}: {record['outcome']} "
                      f"{record.get('finish_reason') or record.get('error')}")
                if record["outcome"] == "error":
                    time.sleep(5 * (attempt - first + 1))
            else:
                print(f"GAVE UP {stem.name} after {args.max_attempts} attempts")


if __name__ == "__main__":
    main()
