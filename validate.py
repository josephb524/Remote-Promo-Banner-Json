#!/usr/bin/env python3
"""Checks apps.json and appsAndroid.json before they are pushed. Run: python3 validate.py

The apps lists are live data: pushing one changes what every installed hymnal
shows within minutes, with no app update and no review. There is no build to
catch a mistake, so the rules live here. See README.md for what they mean.

apps.json is the iOS hymnals' list (App Store links, tracker beacons);
appsAndroid.json is the Android hymnals' (Google Play links, no beacons).
"""

import json
import sys

HYMNAL_SLUGS = {
    "adventist-hymnal",      # Official Adventist Hymnal (English)
    "himnario-adventista",   # Himnario Adventista (Spanish)
    "chantsdesperance",      # Chants d'Espérance (Haitian French)
    "harpacrista",           # Harpa Cristã (Brazilian Portuguese)
}
ADVENTIST_SLUGS = {"adventist-hymnal", "himnario-adventista"}
# Which interface language each hymnal reads (AppStoreConfig/HymnalConfig languageKey).
HYMNAL_LANGUAGE = {
    "adventist-hymnal": "en",
    "himnario-adventista": "es",
    "chantsdesperance": "fr",
    "harpacrista": "pt",
}
# AppsListView caps the pitch at three lines (lineLimit(3)); on a 6.1"
# screen that is about 55 characters of French or Portuguese.
PITCH_CLAMP = 55
REQUIRED = ["id", "isActive", "icon", "store", "clickURL", "name", "pitch",
            "audience", "languages"]
LANGS = ["en", "es", "fr", "pt"]

# The Android hymnals: English (com.josepimentel.adventisthymnal) and Spanish
# (com.josepimentel.himnario). They keep the iOS slugs and send no beacons.
ANDROID_SLUGS = {"adventist-hymnal", "himnario-adventista"}
ANDROID_REQUIRED = [k for k in REQUIRED if k != "clickURL"]
ANDROID_LANGS = ["en", "es"]
PLAY_PREFIX = "https://play.google.com/store/apps/details?id="

FILES = [
    # (file, hymnal slugs, required keys, languages, store URL prefix)
    ("apps.json", HYMNAL_SLUGS, REQUIRED, LANGS, "https://apps.apple.com/"),
    ("appsAndroid.json", ANDROID_SLUGS, ANDROID_REQUIRED, ANDROID_LANGS, PLAY_PREFIX),
]

errors: list[str] = []
warnings: list[str] = []


def hymnals_showing(app: dict, slugs: set = HYMNAL_SLUGS) -> set:
    """The hymnals this entry can appear in, ignoring the country filter."""
    only_in = app.get("onlyIn") or []
    reach = {s for s in only_in if s in slugs} if only_in else set(slugs)
    return reach - {app["id"]}


def check(path: str, slugs: set, required: list, langs: list, store_prefix: str) -> int:
    """Checks one list; returns how many apps it holds, or -1 when it doesn't parse."""
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{path} does not parse: {exc}")
        return -1

    seen = set()
    for app in data.get("apps", []):
        aid = f"{path}: " + str(app.get("id", "<no id>"))

        for key in required:
            if key not in app:
                errors.append(f"{aid}: missing required key {key!r}")
        if aid in seen:
            errors.append(f"{aid}: duplicate id")
        seen.add(aid)

        if not str(app.get("store", "")).startswith(store_prefix):
            errors.append(f"{aid}: store must start with {store_prefix}")

        for field in ("name", "pitch"):
            for lang in langs:
                if not app.get(field, {}).get(lang):
                    errors.append(f"{aid}: {field} has no {lang!r} text")

        for slug in app.get("onlyIn") or []:
            if slug not in slugs:
                errors.append(f"{aid}: onlyIn names an unknown hymnal {slug!r}")

        audience = app.get("audience")
        if audience not in ("adventist", "general"):
            errors.append(f"{aid}: audience must be 'adventist' or 'general'")
        elif audience == "adventist":
            # Rule 1. An Adventist-only app must never reach a hymnal of
            # another denomination. Harpa Cristã is Assemblies of God and
            # Chants d'Espérance is a Haitian French hymnal. The entry names
            # its hymnals even where every reader of the file is Adventist
            # (appsAndroid.json), so a new reader can't inherit it.
            stray = hymnals_showing(app, slugs) - ADVENTIST_SLUGS
            if not app.get("onlyIn"):
                errors.append(
                    f"{aid}: audience 'adventist' needs onlyIn: {sorted(ADVENTIST_SLUGS)}")
            elif stray:
                errors.append(
                    f"{aid}: audience 'adventist' but it would show in "
                    f"{sorted(stray)}. Add onlyIn: {sorted(ADVENTIST_SLUGS)}")

        # Rule 2. Do not pitch an app in a language its interface does not
        # speak without saying so in that pitch.
        languages = app.get("languages") or []
        if not languages:
            errors.append(f"{aid}: languages is empty")
        for slug in sorted(hymnals_showing(app, slugs)):
            lang = HYMNAL_LANGUAGE[slug]
            if lang in languages:
                continue
            pitch = app.get("pitch", {}).get(lang, "")
            spoken = [n for lg, n in (("en", "anglais|inglês|English|inglés"),
                                      ("es", "espagnol|espanhol|Spanish|español"),
                                      ("fr", "français|francês|French|francés"),
                                      ("pt", "portugais|português|Portuguese|portugués"))
                      if lg in languages]
            if not any(any(word in pitch for word in group.split("|"))
                       for group in spoken):
                errors.append(
                    f"{aid}: shows in {slug} ({lang}) but the app is "
                    f"{'/'.join(languages)} only, and the {lang} pitch does "
                    f"not say so")
            elif len(pitch) > PITCH_CLAMP:
                # AppsListView clamps the pitch to three lines, so a long
                # pitch hides the very disclosure the rule just demanded.
                errors.append(
                    f"{aid}: {lang} pitch is {len(pitch)} chars; over "
                    f"{PITCH_CLAMP} the three-line clamp cuts off the "
                    f"language note. Shorten it.")

    return len(seen)


def main() -> int:
    counts = {path: check(path, *rules) for path, *rules in FILES}

    for line in warnings:
        print(f"warning: {line}")
    for line in errors:
        print(f"error:   {line}")

    if errors:
        print(f"\n{len(errors)} error(s). Do not push.")
        return 1
    for path, count in counts.items():
        print(f"{path} is valid ({count} apps).")
    print(f"{len(warnings)} warning(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
