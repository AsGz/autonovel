#!/usr/bin/env python3
"""4-reader panel for full-arc novel evaluation."""
import json
import re
from datetime import datetime

from autonovel.config import get_settings
from autonovel.json_utils import parse_json_response
from autonovel.llm import AnthropicClient
from autonovel.prompts import READER_PERSONAS, build_reader_prompt
from autonovel.schema import validate_reader_panel_answer

SETTINGS = get_settings()
BASE_DIR = SETTINGS.base_dir
CLIENT = AnthropicClient()

READERS = {
    "editor": {
        "name": "The Editor",
        "system": READER_PERSONAS["editor"],
    },
    "genre_reader": {
        "name": "The Genre Reader",
        "system": READER_PERSONAS["genre_reader"],
    },
    "writer": {
        "name": "The Writer",
        "system": READER_PERSONAS["writer"],
    },
    "first_reader": {
        "name": "The First Reader",
        "system": READER_PERSONAS["first_reader"],
    },
}

def call_reader(reader_key, arc_summary):
    reader = READERS[reader_key]
    raw = CLIENT.complete(
        model=SETTINGS.judge_model,
        system=reader["system"],
        prompt=build_reader_prompt(arc_summary=arc_summary),
        max_tokens=4000,
        temperature=0.7,
    )
    return validate_reader_panel_answer(parse_json_response(raw))

def find_disagreements(results):
    """Find where readers disagree -- that's where the editorial decisions live."""
    disagreements = []
    
    for question in ["momentum_loss", "cut_candidate", "thinnest_character", "worst_scene"]:
        answers = {k: v.get(question, "") for k, v in results.items()}
        # Extract chapter numbers mentioned
        chapters_mentioned = {}
        for reader, answer in answers.items():
            chs = set(re.findall(r'Ch(?:apter)?\s*(\d+)', answer, re.IGNORECASE))
            chapters_mentioned[reader] = chs
        
        # Find chapters where only some readers flagged an issue
        all_chs = set()
        for chs in chapters_mentioned.values():
            all_chs.update(chs)
        
        for ch in all_chs:
            flagged_by = [r for r, chs in chapters_mentioned.items() if ch in chs]
            not_flagged = [r for r, chs in chapters_mentioned.items() if ch not in chs]
            if flagged_by and not_flagged:
                disagreements.append({
                    "question": question,
                    "chapter": int(ch),
                    "flagged_by": flagged_by,
                    "not_flagged": not_flagged,
                    "details": {r: answers[r][:200] for r in flagged_by}
                })
    
    return disagreements

def main():
    arc_summary = SETTINGS.arc_summary_path.read_text()
    
    results = {}
    for reader_key, reader_info in READERS.items():
        print(f"\n{'='*50}")
        print(f"READING: {reader_info['name']}")
        print(f"{'='*50}")
        
        try:
            result = call_reader(reader_key, arc_summary)
            results[reader_key] = result
            
            # Print highlights
            print(f"  Momentum loss: {result.get('momentum_loss', '')[:150]}...")
            print(f"  Best scene: {result.get('best_scene', '')[:150]}...")
            print(f"  Would recommend: {result.get('would_recommend', '')[:150]}...")
        except Exception as e:
            print(f"  ERROR: {e}")
    
    # Find disagreements
    disagreements = find_disagreements(results)
    
    # Print consensus and disagreement
    print(f"\n{'='*60}")
    print("READER PANEL RESULTS")
    print(f"{'='*60}")
    
    for question in ["momentum_loss", "earned_ending", "cut_candidate", "missing_scene", 
                      "thinnest_character", "best_scene", "worst_scene", "would_recommend",
                      "haunts_you", "next_book"]:
        print(f"\n--- {question.upper()} ---")
        for reader_key in READERS:
            if reader_key in results:
                answer = results[reader_key].get(question, "N/A")
                print(f"  [{READERS[reader_key]['name']}]: {answer[:300]}")
    
    if disagreements:
        print(f"\n{'='*60}")
        print("DISAGREEMENTS (editorial decisions needed)")
        print(f"{'='*60}")
        for d in disagreements:
            print(f"\n  {d['question']} -- Ch {d['chapter']}")
            print(f"    Flagged by: {', '.join(d['flagged_by'])}")
            print(f"    Not flagged: {', '.join(d['not_flagged'])}")
    
    # Save full results
    output = {
        "readers": results,
        "disagreements": disagreements,
        "timestamp": datetime.now().isoformat()
    }
    SETTINGS.edit_logs_dir.mkdir(parents=True, exist_ok=True)
    out_path = SETTINGS.edit_logs_dir / "reader_panel.json"
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nSaved to {out_path}")

if __name__ == "__main__":
    main()
