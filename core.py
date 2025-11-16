# core.py
import re
import json
import time
import requests
import config
from utils import is_valid_text

# --- TRÍCH XUẤT FILE ---
def extract_all_translatable_lines(lines):
    matches = []
    pattern = re.compile(r'"((?:[^"\\]|\\.)+)"')
    seen = set()
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("old "): continue
        match = pattern.search(line)
        if match:
            text = match.group(1)
            if is_valid_text(text) and text not in seen:
                matches.append(text)
                seen.add(text)
    return matches

def extract_missing_lines(lines):
    matches = []
    seen = set()
    comment_pattern = re.compile(r'^\s*#\s*"((?:[^"\\]|\\.)+)"')
    active_pattern = re.compile(r'^\s*"((?:[^"\\]|\\.)+)"')
    last_comment_text = None
    
    for line in lines:
        match_ref = comment_pattern.search(line)
        if match_ref:
            last_comment_text = match_ref.group(1)
            continue
        
        match_active = active_pattern.search(line)
        if match_active:
            current_text = match_active.group(1)
            if last_comment_text and current_text == last_comment_text:
                if is_valid_text(current_text) and current_text not in seen:
                    matches.append(current_text)
                    seen.add(current_text)
            last_comment_text = None 
    return matches

# --- GỌI API ---
def call_api_translate(text_list, api_key):
    system_prompt = (
        "You are a professional translator for Ren'Py visual novels. Translate the following English text to Vietnamese."
        "\nRULES:"
        "\n1. Return ONLY a JSON Array: [\"trans1\", \"trans2\"...]."
        "\n2. Preserve specific tags like {color}, {b}, {i}."
        "\n3. Do not translate technical IDs or code."
        "\n4. Use natural, context-appropriate Vietnamese matching the game's tone."
    )
    user_prompt = f"Translate JSON Array to Vietnamese:\n{json.dumps(text_list, ensure_ascii=False)}"
    payload = {
        "model": config.MODEL_NAME, 
        "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        "temperature": 0.3
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    try:
        response = requests.post(config.API_URL, json=payload, headers=headers, timeout=120)
        if response.status_code != 200: return (False, f"HTTP {response.status_code}", None)
        data = response.json()
        if 'choices' in data:
            raw = data['choices'][0]['message']['content']
            match = re.search(r'\[.*\]', raw, re.DOTALL)
            if match:
                try: return (True, json.loads(match.group(0)), raw)
                except: return (False, "JSON Decode Error", raw)
            else: return (False, "No JSON Array", raw)
        return (False, "Empty choices", None)
    except Exception as e: return (False, str(e), None)

def translate_list_batch_smart(batch_texts, api_key, batch_id):
    for attempt in range(3):
        success, result, raw = call_api_translate(batch_texts, api_key)
        if success:
            if len(result) == len(batch_texts): return (True, dict(zip(batch_texts, result)), None)
            time.sleep(2)
        else: time.sleep(3)
    
    # Fallback single line
    final_map = {}
    for text in batch_texts:
        sub_s = False
        for _ in range(2):
            s, r, _ = call_api_translate([text], api_key)
            if s and len(r) == 1:
                final_map[text] = r[0]
                sub_s = True
                break
            time.sleep(1)
        if not sub_s: final_map[text] = text
    return (True, final_map, "Single-Line Mode")

# --- GHÉP FILE ---
def apply_translations(lines, translation_map):
    new_lines = []
    pattern = re.compile(r'(")((?:[^"\\]|\\.)+)(")')
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("old "):
            new_lines.append(line)
            continue
        match = pattern.search(line)
        if match:
            orig = match.group(2)
            if orig in translation_map:
                safe_trans = translation_map[orig].replace('"', '\\"')
                start, end = match.span(2)
                new_lines.append(line[:start] + safe_trans + line[end:])
            else: new_lines.append(line)
        else: new_lines.append(line)
    return "".join(new_lines)