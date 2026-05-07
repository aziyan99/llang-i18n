import argparse
import json
import re
from pathlib import Path

def get_lang_dir(base_path: Path) -> Path | None:
    if (base_path / 'lang').exists():
        return base_path / 'lang'
    elif (base_path / 'resources' / 'lang').exists():
        return base_path / 'resources' / 'lang'
    return None

def get_files_to_scan(project_path: Path, extension: str) -> list[Path]:
    """Helper to strictly scan only 'app' and 'resources/views' directories."""
    target_dirs = ['app', 'resources/views']
    files = []
    
    for dir_name in target_dirs:
        target_path = project_path / dir_name
        if target_path.exists() and target_path.is_dir():
            files.extend(target_path.rglob(extension))
            
    return files

def cmd_eval(project_path: Path):
    """Scan codebase for potentially untranslated hardcoded strings."""
    print(f"Scanning 'app' and 'resources/views' in {project_path} for untranslated strings...\n")
    
    blade_files = get_files_to_scan(project_path, '*.blade.php')
    pattern = re.compile(r'>([^<]+)<')
    
    found_strings = []
    for file in blade_files:
        content = file.read_text(encoding='utf-8', errors='ignore')
        matches = pattern.findall(content)
        for match in matches:
            cleaned = match.strip()
            if cleaned and re.search(r'[a-zA-Z]', cleaned) and '{{' not in cleaned and '{!!' not in cleaned:
                found_strings.append((file.relative_to(project_path), cleaned))
    
    if found_strings:
        for file, string in found_strings:
            print(f"[{file}] {string}")
    else:
        print("[✓] No hardcoded strings found.")

def cmd_verify(project_path: Path, write: bool):
    """Verify extracted translation keys, add missing, and remove unused."""
    print(f"Verifying translations in 'app' and 'resources/views' for {project_path}...")
    lang_dir = get_lang_dir(project_path)
    
    if not lang_dir:
        print("Error: Language directory not found.")
        return

    php_files = get_files_to_scan(project_path, '*.php')
    
    # Split regex to handle single and double quotes accurately, including escaped characters
    key_pattern_single = re.compile(r"(?:__|@lang|trans)\(\s*'((?:[^'\\]|\\.)*)'")
    key_pattern_double = re.compile(r'(?:__|@lang|trans)\(\s*"((?:[^"\\]|\\.)*)"')
    
    extracted_keys = set()
    for file in php_files:
        content = file.read_text(encoding='utf-8', errors='ignore')
        
        # Extract and unescape single-quoted strings
        for match in key_pattern_single.findall(content):
            cleaned_key = match.replace("\\'", "'").replace("\\\\", "\\")
            extracted_keys.add(cleaned_key)
            
        # Extract and unescape double-quoted strings
        for match in key_pattern_double.findall(content):
            cleaned_key = match.replace('\\"', '"').replace("\\\\", "\\")
            extracted_keys.add(cleaned_key)

    json_files = list(lang_dir.glob('*.json'))
    if not json_files:
        print("No JSON translation files found to verify against.")
        return

    for json_file in json_files:
        print(f"\n--- Analyzing {json_file.name} ---")
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                translations = json.load(f)
        except json.JSONDecodeError:
            print(f"Error: Could not parse JSON in {json_file.name}")
            continue

        missing_keys = [key for key in extracted_keys if key not in translations]
        unused_keys = [key for key in translations if key not in extracted_keys]
        file_modified = False

        if missing_keys:
            print(f"[!] Missing Keys ({len(missing_keys)}):")
            for key in missing_keys:
                print(f"  + {key}")
            if write:
                for key in missing_keys:
                    translations[key] = key
                file_modified = True
        else:
            print("[✓] No missing keys.")

        if unused_keys:
            print(f"\n[!] Unused Keys ({len(unused_keys)}):")
            for key in unused_keys:
                print(f"  - {key}")
            if write:
                for key in unused_keys:
                    del translations[key]
                file_modified = True
        else:
            print("[✓] No unused keys.")

        if write and file_modified:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(translations, f, indent=4, ensure_ascii=False)
            print(f"\n-> Successfully updated {json_file.name} (Added: {len(missing_keys)}, Removed: {len(unused_keys)}).")
        elif not write and (missing_keys or unused_keys):
            print("\n-> Run with '--write' to automatically apply these changes.")

def cmd_order(project_path: Path, write: bool):
    """Sort JSON translation files alphabetically."""
    print(f"Ordering JSON translations in {project_path}...\n")
    lang_dir = get_lang_dir(project_path)
    
    if not lang_dir:
        print("Error: Language directory not found.")
        return

    json_files = list(lang_dir.glob('*.json'))
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                translations = json.load(f)
            
            ordered = dict(sorted(translations.items(), key=lambda item: item[0].lower()))
            
            if write:
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(ordered, f, indent=4, ensure_ascii=False)
                print(f"[✓] Sorted and saved: {json_file.name}")
            else:
                print(f"--- Sorted Output for {json_file.name} (Dry Run) ---")
                print(json.dumps(ordered, indent=4, ensure_ascii=False))
                print(f"\n-> Run with '--write' to save this ordered structure to {json_file.name}.\n")

        except Exception as e:
            print(f"Error processing {json_file.name}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Laravel Translation Manager CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    parser_eval = subparsers.add_parser("eval", help="Scan targeted directories for hardcoded strings")
    parser_eval.add_argument("path", type=str, help="Path to the Laravel project")

    parser_verify = subparsers.add_parser("verify", help="Check translations, find unused keys, and optionally sync them")
    parser_verify.add_argument("path", type=str, help="Path to the Laravel project")
    parser_verify.add_argument("--write", action="store_true", help="Add missing and remove unused strings in JSON files")

    parser_order = subparsers.add_parser("order", help="Alphabetize translation keys in JSON files")
    parser_order.add_argument("path", type=str, help="Path to the Laravel project")
    parser_order.add_argument("--write", action="store_true", help="Write the sorted dictionary back to the JSON files")

    args = parser.parse_args()
    project_path = Path(args.path)

    if not project_path.exists() or not project_path.is_dir():
        print(f"Error: The path '{args.path}' does not exist or is not a directory.")
        return

    if args.command == "eval":
        cmd_eval(project_path)
    elif args.command == "verify":
        cmd_verify(project_path, args.write)
    elif args.command == "order":
        cmd_order(project_path, args.write)

if __name__ == "__main__":
    main()