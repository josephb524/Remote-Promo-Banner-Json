# Remote promo content

Live data for Jose Pimentel's hymnal apps. **Pushing to `main` changes what
every installed app shows within minutes** — no app update, no App Store
review, no way to take it back except another push. There is no build step to
catch a mistake, so read the rules below before editing.

Run `python3 validate.py` before every push. It fails on the mistakes that
have actually happened here.

## Files

| File | Used by |
|---|---|
| `apps.json` | The "More apps" list in all four hymnals |
| `appsAndroid.json` | The "More apps" list in the Android hymnals (the English one from 1.0.7): Google Play links, no `clickURL`. See below |
| `PromoBannerEN.json` / `PromoBannerSpanish.json` | Banners in the English / Spanish hymnals |
| `PromoBannerFR.json` / `PromoBannerPT.json` | Banners in the French / Portuguese hymnals |
| `PromoBannerSpanishAndroid.json` / `PromoBannerENAndroid.json` | Banners in the Spanish / English Android hymnals (Google Play links). First active banner on the hymn list, second on the lyrics screen; with one, both show it. The apps send no `clickURL` / `dismissURL`, so the tracker counts views only: `?from=himnario-adventista-android` / `adventist-hymnal-android` labels them, and an image URL without it counts as `okhttp` |
| `adsEnabled` in `PromoBannerENAndroid.json` | The English Android hymnal's AdMob banner (1.0.6+). `false` keeps the ads SDK from starting at each phone's next launch (a cold start); absent or `true` means on. Use it if the banner causes freezes (Play Console › Android vitals) or a bad ad gets through. The app keeps the last copy that parsed, so a typo can't turn ads on or off. Older versions ignore it. |
| `adsEnabled` in `PromoBannerSpanishAndroid.json` | The Spanish Android hymnal's AdMob banner (1.3.0+). It ships switched off: only `true` starts the ads SDK, at each phone's next launch (a cold start); absent or `false` means off, unlike the English file. Before setting it to `true`, check that AdMob has verified the app (app-ads.txt) and that a consent message covers it (the app's CLAUDE.md, "Ads"). The app keeps the last copy that parsed. Older versions ignore it. |
| `PromoBannerCairn.json` / `PromoBannerHearken.json` / `PromoBannerInterlinear.json` | Banners in those apps |
| `PromoBannerInterlinearAndroid.json` | Banner in Interlinear Bible's Android book picker (Google Play links; `?from=interlinear-android` labels its counts). Optional `localizations` keyed by language code (`es`, `pt`, `de`, `ko`); other languages read `title` / `subtitle` |
| `*.png` | Icons, fetched directly by the apps and proxied by the promo-tracker Worker |

## The four hymnals

The slug is each app's `selfAppSlug` (`AppStoreConfig.swift`, or
`HymnalConfig.swift` in the French and Portuguese apps). An app never lists
itself.

| Slug | App | Language | Denomination |
|---|---|---|---|
| `adventist-hymnal` | Official Adventist Hymnal | `en` | Seventh-day Adventist |
| `himnario-adventista` | Himnario Adventista | `es` | Seventh-day Adventist |
| `chantsdesperance` | Chants d'Espérance | `fr` | Haitian, interdenominational |
| `harpacrista` | Harpa Cristã | `pt` | Assemblies of God (Brazil) |

**The last two are not Adventist apps.** That is the point of rule 1.

**Chants d'Espérance is no longer on the App Store** (Jose removed it; recorded
2026-10-19). Copies already installed still fetch `apps.json` and
`PromoBannerFR.json`, so its slug stays valid and its entries still matter.
New apps may leave it out of `onlyIn`: Larune (added 2026-10-19) does.

## `apps.json` entry

```json
{
  "id": "cairn",
  "icon": "https://raw.githubusercontent.com/josephb524/Remote-Promo-Banner-Json/main/Cairn.png",
  "store": "https://apps.apple.com/app/apple-store/id6805641022?pt=121666584&ct=apps-list&mt=8",
  "clickURL": "https://promo-tracker.bible-chat-worker.workers.dev/hit/cairn?from=apps-list",
  "name":  { "en": "...", "es": "...", "fr": "...", "pt": "..." },
  "pitch": { "en": "...", "es": "...", "fr": "...", "pt": "..." },
  "countries": [],
  "isActive": true,
  "audience": "general",
  "languages": ["en", "es"]
}
```

- `isActive` — `false` hides the entry everywhere.
- `countries` — ISO codes the app is sold in; empty means everywhere. Filtered
  against the device region, so an entry never advertises an app the user
  cannot download.
- `onlyIn` — the hymnal slugs allowed to show this entry. Absent or empty
  means **all four**, which is what caused the bug rule 1 now prevents.
- `audience`, `languages` — read only by `validate.py`; the apps ignore
  unknown keys. Keep them truthful, because the rules are enforced from them.
- `store` keeps `ct=apps-list` so App Store Connect separates these installs
  from banner installs. `clickURL` is the tracker beacon; icons come from raw
  GitHub, never the Worker's `/img/`, so opening the list costs no impression.

## `appsAndroid.json`

The Android hymnals' list: the same entry format as `apps.json`, with three
differences.

- `store` is the Google Play page, with
  `&referrer=utm_source%3Dhymnal%26utm_medium%3Dapps-list` so Play Console
  separates these installs from banner installs.
- No `clickURL`: the Android hymnals send the tracker no beacons (see the
  banner files above), so the list counts nothing. Icons still come from raw
  GitHub.
- Only apps with an Android version in production on Play. As of 2026-12-12:
  Elim, Maranatha (US only, as in `apps.json`), Cairn and Interlinear Bible.
  Bible Charades, Hearken, Pure Path, Larune and La Fe de Jesús have none.

The Android hymnals keep the iOS slugs: `adventist-hymnal` (English, reads the
file from 1.0.7) and `himnario-adventista` (Spanish, doesn't read it yet).
Names and pitches are in `en` and `es` only. `validate.py` checks both files.

## Rule 1 — an Adventist app goes only in the Adventist hymnals

An entry with `"audience": "adventist"` must carry
`"onlyIn": ["adventist-hymnal", "himnario-adventista"]`.

On 2026-09-24 the Maranatha (Adventist dating) entry had a country filter but
no `onlyIn`, so it was being advertised inside an Assemblies of God hymnal and
a Haitian French one. `validate.py` now fails on this.

## Rule 2 — do not pitch an app in a language it does not speak

If an entry can appear in a hymnal whose language is missing from its
`languages`, that language's `pitch` must say what the app is actually in.

Otherwise a Haitian reader taps a French sales line and lands in an English
app. As of 2026-10-07: Cairn and Pure Path have no French, so their `fr`
pitches end with `App en anglais/espagnol.` / `App en anglais.`; La Fe de Jesús
(Spanish only) says so in every other language. Cairn, Hearken, Interlinear
Bible and Pure Path all ship Portuguese now, and Hearken and Interlinear Bible
ship French, so those pitches carry no note. When an app gains a language, add
it to `languages` and drop the note from that pitch.

**Pitches never fit more than about 55 characters.** The three-line clamp in
`AppsListView` (15 pt text, ~140 pt wide next to the icon and the Get button)
holds about 55 characters of Portuguese or French; 60 already spills onto a
fourth line and is cut.

**Keep those pitches short.** `AppsListView` clamps the pitch to three lines,
which is roughly 55 characters of French or Portuguese on a 6.1" screen. A
longer line is cut off mid-sentence and takes the language note with it, which
is worse than not having written it — that happened on the first attempt at
this fix. `validate.py` fails any pitch over 55 characters that has to carry
the note.

## Editing

1. Edit the JSON. Keep two-space indentation and literal accents; the files
   round-trip through `json.dumps(data, indent=2, ensure_ascii=False) + "\n"`.
2. `python3 validate.py`
3. Commit and push. Verify in a running app by backgrounding and reopening it —
   every list refetches on foreground and caches the last good copy for offline.
