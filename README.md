# llang-i18n

Python CLI tool to evaluate, verify, and order Laravel translation files. 

`llang` helps you keep your Laravel localization (`lang/` or `resources/lang/`) perfectly in sync with your codebase. It scans your Blade and PHP files to find missing translations, identifies unused translation keys in your JSON files, and automatically alphabetizes everything to keep your Git diffs clean.

## Features

- **Evaluate:** Scans `.blade.php` files for hardcoded text that hasn't been wrapped in translation helpers.
- **Verify:** Checks `__()`, `@lang()`, and `trans()` calls against your `.json` translation files. It flags missing and unused keys.
- **Auto-Sync:** Automatically adds missing keys and removes unused keys with a simple `--write` flag.
- **Order:** Alphabetizes JSON translation files to ensure uniform structure across all supported languages.
