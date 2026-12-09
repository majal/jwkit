# `slverse`

[← Back to README](../README.md#table-of-contents)

`slverse` finds, extracts, overlays, and interpolates Sign Language Bible videos, verse by verse. It's the successor to the original [`ffv`](https://github.com/majal/maj-scripts-archive-2026/blob/master/SL/ffv), rebuilt around JW.org's own verse-marker data instead of manual timestamping. Run `slverse setup` for a guided walkthrough of the choices below — plain-language prompts, sane defaults.

## What It Does

- Fetches JW.org API metadata to track available Sign Language Bible videos (NWT) — including the per-verse timestamps JW.org already publishes, so it doesn't need to download a video just to find out where a verse starts.
- Extracts specific verses by streaming just the needed seconds directly from the source URL by default, so a one-verse pull doesn't cost a whole chapter's worth of disk space. Use `--cache` when you'd rather download the full chapter once and reuse it for more verses from the same chapter.
- Optionally applies translated text overlays for book names and chapter/verse numbers.
- Interpolates the extracted clip to 60fps for smoother sign language playback using `ffmpeg` (minterpolate or framerate) or `rife-ncnn-vulkan` (GPU-accelerated AI).
- `--slow`/`--fast` split the extracted verse into alternating normal/retimed sections at one or more boundary times, the same sectioned retiming the standalone `ffslow`/`fffast` tools do (`--slow` retimes the 2nd/4th/... section, `--fast` the 1st/3rd/...) - with `interpolation_engine = rife`, the retimed sections get RIFE-interpolated first via `ffrife` for smooth (not choppy) slow-motion. If a source has audio, the matching audio pieces are pitch-preserving retimed and concatenated too.
- Syncs and extracts across your whole language list in parallel (`slverse sync all`, `slverse extract all "Rev 13:1, 2"`), instead of one language at a time.
- `slverse extract any ...` tries that configured language list in priority order and stops at the first language that has the requested verse.
- Resolves book names case-insensitively and without requiring diacritics. Set `api_language` to a priority list such as `VT,E` to accept Vietnamese names first and fall back to English.
- Refreshes your language index automatically, about once a day, whenever you run `extract`/`find`/`bulk` — no need to remember to run `sync` yourself. Skips silently if there's no internet, and never runs more than once a day even if the previous attempt failed or got interrupted.
- Maintains a local cache of downloaded full-chapter videos, capped by size with oldest-used chapters evicted first, so it can't quietly fill your disk.
- `slverse find <book> <chapter>:<verse>` (or the older `slverse find <book> <chapter> <verse>`) searches every language you've already synced for who has a given verse and, by default, also opens a preview of each match - pass `--list-only`/`-l` to just list without previewing. `<verse>` also accepts a range (`25-27`) or comma list (`1,3,5`). Default output is a compact ✅/❌ table grouped by language; `--verbose` shows full details, and `--json` gives scripts a machine-readable array. Previewing opens one paused window per language and contiguous requested run, not one per verse: `ffv all Matthew 13:16,17`, for example, opens four two-verse windows when four languages have both verses. A missing or unrequested verse always breaks a run, so a combined preview never spans it silently. Segment downloads run in parallel and each window opens as soon as its own segment is ready; `preview_max_parallel`/`--preview-max-parallel`/`-j` controls the bound (default 4). `--play`/`-p` still works but is a no-op now that previewing is the default.
- `slverse bulk <lang>` precomputes whole chapters ahead of time (optionally interpolated to 60fps), for when you'd rather batch-process a language than extract on demand.
- Auto-detects a drawtext-capable `ffmpeg` build (looks for a `-full` variant before falling back to the stock formula), so overlays work without hand-picking a binary.
- Trims the trailing fade-out/copyright-endscreen off a chapter's or paragraph's last verse automatically (`trim_end_transition`, default on), using JW's own `endTransitionDuration` marker field rather than guessing from the video.
- Skips the verse-reference swap (delogo + replacement text) whenever the source and target sign languages already caption in the same spoken language (`sign_lang_ref_language`, e.g. ASL→FSL, both English) — only the small source-SL label still draws, so you're not covering an already-correct caption. Configurable per language pair, since which languages share a reference language isn't derivable from the sign-language code itself.
- Sizes the delogo box against the source video's *own* burned-in caption text (from JW's marker metadata), not the replacement text being drawn over it — a caption in a language whose words simply run wider than the replacement no longer leaves a visible sliver of the original.
- `-s`/`--trim-start` and `-e`/`--trim-end` differ from `ffrife`'s absolute timestamps: these are non-negative amounts removed from the natural verse window's front and tail. They accept `SS.sss`, `MM:SS.sss`, or `HH:MM:SS.sss` — e.g. `-s 1:05.302` skips the first 65.302s. Negative values are rejected.
- `--window START-END` is the compact form for one relative slice: `--window 1:03.567-1:10.003` keeps exactly that interval within the natural verse window. The older seconds-only `3.567:10.003` form remains accepted.
- Output filenames compact contiguous verse ranges (`Rev_13_1-3_ASL.mp4`) and append the meaningful edits: `_cut`, `_slow`, `_fast`, and the enabled interpolation engine (`_rife`, `_minterpolate`, or `_framerate`). Combined edits remain ordered and readable, such as `Rev_13_1-3_ASL_cut_slow_rife.mp4`. An explicit `-o/--output` is always used exactly as supplied. Files also include provenance/edit metadata and carry seekable MP4 chapters for each included verse.
- `slverse inspect <file>` prints an output's duration, provenance, edit status, and verse chapters without requiring raw `ffprobe` commands.
- `--keep-end-transition` overrides `trim_end_transition` for one run (keeps the trailing fade/endscreen instead of cutting it); `--trim-mid-transitions` overrides `trim_mid_transitions` for one run (also cuts any paragraph transition in the *middle* of a multi-verse range, not just the trailing one — off by default, since a range spanning multiple paragraphs is normally meant to play through continuously). Automatically detects whether the source has an audio track at all (JW's own Sign Language videos usually don't) and only maps/re-encodes audio when there actually is one to concatenate.

## What It Doesn't Do (Yet)

- **Lossless inpaint + RIFE relay.** Optional E2FGVI-HQ inpainting is available through [`ffinpaint`](ffinpaint.md), but the unmodified upstream runner emits MP4, so it cannot yet share RIFE's lossless PNG relay. The integration is opt-in because E2FGVI-HQ is CC BY-NC 4.0 and needs a separately installed GPU/PyTorch checkout.

## Supported Platforms

- macOS
- Linux
- Windows

## Dependencies

- [Python](../README.md#python)
- `ffmpeg` (requires `freetype` and `fontconfig` support for text overlays — the stock Homebrew `ffmpeg` formula does not include these; `slverse setup` installs a build that does, and `slverse` auto-detects an existing `ffmpeg-full`-style build if you already have one)
- `rife-ncnn-vulkan` (optional, for ultra-fast GPU interpolation)
- `mpv` (optional, only for `slverse find`'s preview - or `--play` on `extract`)

## Install / First Run Summary

Make the script executable:

```bash
chmod +x slverse
```

Run the interactive setup — it installs `ffmpeg`, asks which sign languages you watch, how much disk space to cache, which 60fps engine to use, offers to benchmark this machine's video encoders (see `benchmark` below) to pick `hardware_encoder`/`video_codec`, whether to add `slverse` to your `PATH`, and whether to keep jwkit itself updated automatically (on by default; every jwkit tool checks for updates at most once a day, only when you actually run one, never in the background):

```bash
./slverse setup
```

Run it again on every machine you use `slverse` on — settings are per-machine, not synced.

Prefer to skip the questions and just install dependencies:

```bash
./slverse setup --non-interactive
```

You can also set individual options by hand at any time:

```bash
./slverse config set cache_max_size 5G
./slverse config set interpolation_engine rife
./slverse config set interpolate true
./slverse config set languages ASL,FSL,BVL,INI,SPE
./slverse config set api_language VT,E
./slverse config set mpv_options "--screen=1 --speed=1.15"
```

## Configuration

Nearly every behavior is a config key, not a fixed default meant for one setup. `./slverse config list` prints every key, its current value, and a one-line description; `./slverse config get <key>` prints just one, description included. A few worth knowing about beyond the obvious cache/encode ones:

| Key | Default | What it's for |
| --- | --- | --- |
| `interpolate` | `false` | Whether saved clips are interpolated. Override with `--interpolate` or `--no-interpolate`. |
| `interpolation_engine` | `rife` | Engine used when interpolation is enabled: `rife`, `minterpolate`, or `framerate`. Use `interpolate` to enable or disable it. |
| `rife_scene_detection` | `false` | Detect hard cuts before RIFE. Verse clips are continuous, so this is off here even though standalone `ffrife` defaults it on. Override with `--rife-scene-detection` or `--no-rife-scene-detection`. |
| `rife_cadence_detection` | `false` | Detect animation drawn on twos/threes before RIFE and interpolate its true frames. Verse clips are live action, so this is off here even though standalone `ffrife` defaults it on. Override with `--rife-cadence-detection` or `--no-rife-cadence-detection`. |
| `smooth_slow_motion` | `true` | Synthesize extra frames in `--slow` sections even when whole-clip interpolation (`-i`) is off. Override with `--smooth-slow-motion` or `--no-smooth-slow-motion`. |
| `trim_end_transition` | `true` | Cut the trailing fade-out/copyright-endscreen off a chapter's/paragraph's last verse. `--keep-end-transition` overrides for one run. |
| `trim_mid_transitions` | `false` | Also cut paragraph transitions in the *middle* of a multi-verse range (a jump cut, straight to the next paragraph's first kept frame). Off by default — a range spanning multiple paragraphs is normally meant to play through as one continuous scene. `--trim-mid-transitions` overrides for one run. |
| `verse_end` | `label` | Where a verse's first and last frames are cut. `label` scans the burned-in verse-number label around each JW marker and cuts where the label really changes: the clip ends at the change to the next verse and starts at the change from the previous one. JW's markers often lag the real change by 1 to 10 frames (FSL Psalm 119:97 ends 9 frames into verse 98, and verse 98 starts 10 frames late), so without this a clip ends in the next verse and misses its own first frames. The window never grows past the label scan's confirmed change; when the scan is unsure the marker is kept. `off` uses the markers as-is. Override once with `--verse-end label\|off`. Each decision is recorded in the ledger below. |
| `verse_end_search` | `1.5` | Seconds scanned before the marker end and before the marker start for the label change (`verse_end=label` only); also how much source before the marker start is fetched. Override with `--verse-end-search`. |
| `verse_label_crop` | `85,45,240,50` | `x,y,w,h` crop, in source-video pixels, of the burned-in verse-number label used by the scan. Keep it tight: a wider crop picks up the signer and background and confirms fewer cuts. If a language's label is long enough to push the verse number past the crop (for example a long book name), widen only the width for that run with `--verse-label-crop`. Override with `--verse-label-crop`. |
| `min_transition_duration` | `0.5` | Seconds below which a marker's `endTransitionDuration` is treated as routine per-verse padding rather than a real fade — JW tags nearly every verse with a small nonzero value (empirically 0.000–0.300s in a real index) distinct from an actual paragraph/chapter fade (empirically 1.0s+). Below this floor, `trim_end_transition`/`trim_mid_transitions` don't cut it and the verse-reference overlay doesn't try to fade through it either — a fade shorter than a single video frame otherwise reads as a one-frame flash where the reference (and the small source-SL label, since it fades on the same schedule) both disappear. |
| `sign_lang_ref_language` | `ASL=en,FSL=en,BVL=es,SPE=es,INI=id` | Which spoken language each sign language's burned-in caption is actually written in — used to skip the reference-swap when source and target already match. Add an entry for any other language you use; an unlisted one always gets the full overlay. |
| `show_source_lang_label` | `true` | The small "which SL this came from" label under the reference — independent of `overlay_source_label_alpha`, which only controls its opacity. |
| `fade_in_chapter_open` | `false` | Opt-in. When a window starts before the chapter's first verse marker (the head scan found the chapter intro in front of it, so the intro is part of the clip), the verse reference and SL label ramp in from nothing over that intro, up to 1.5 s, instead of showing at full opacity over the intro's fade-in from black. Normal verse-start windows are unaffected, since they begin at the marker. Override once with `--fade-in-chapter-open` or `--no-fade-in-chapter-open`. |
| `mpv_show_osc` | `true` | mpv's on-screen controller that appears on mouse movement, for every mpv window `slverse` opens. `slverse` always passes `--no-config` to mpv (for reproducibility across machines), so a personal `mpv.conf` that already disables this doesn't apply — set `false` here instead to match a "nothing shows on hover" setup. This is a per-user preference, not something worth defaulting off for everyone. |
| `mpv_options` | _(empty)_ | Extra arguments for every mpv launch, e.g. `--screen=1 --speed=1.15`. Parsed without invoking a shell; override once with `--mpv-options`. |
| `preview_max_parallel` | `4` | Maximum simultaneous segment downloads for `find`'s preview / `ffv all ...`. Override once with `-j N` or `--preview-max-parallel N`. |
| `api_language` | `E` | Priority-ordered book-name metadata languages. Use `VT,E` for Vietnamese names with English fallback; matching ignores case and diacritics. |
| `book_name_language` | _(empty)_ | Language of the book name drawn in the new reference and used in the file name, e.g. `VT`. Empty draws the name in whatever language you typed it in; `VT` turns both `Proverbs 2:11` and `Châm-ngôn 2:11` into `Châm-ngôn 2:11`. Falls back to the typed name if that language has no entry for the book. |
| `bible_book_path_overrides` | _(empty)_ | `MEPS_CODE=url-path` manual escape hatch — normally unnecessary. jw.org translates each language edition's whole Study Bible "Books" page path (not just the leading locale segment), but every locale's own homepage embeds a `data-bible_data_api` attribute pointing at that language's API — the same mechanism jw.org's own site JS uses — so the correct path is auto-discovered per language and cached in `state.json`, with no per-language setup needed. Only add an entry here if a language you set in `api_language` fails to resolve despite having a real Study Bible edition: open that language's own jw.org Study Bible "Books" page and copy everything after the locale segment. |
| `delogo_width_pad` / `delogo_height_pad` | `2` / `2` | Small antialiasing margin beyond the measured source-caption proxy. Two pixels avoids the fragility of a 1px edge while reducing the chance of touching a nearby hand. |
| `caption_detection` / `caption_detection_samples` | `true` / `3` | Measure the static near-white source caption from small upper-left frame crops. Three interior samples are majority-voted; uncertain detection falls back to proxy-font sizing. Disable once with `--no-caption-detection`, or change the 1-9 sample count with `--caption-detection-samples`. |
| `replace_words` | `false` | Opt-in; needs [tesseract](https://github.com/tesseract-ocr/tesseract) (`brew install tesseract`, `apt install tesseract-ocr`, plus the language data, e.g. `tesseract-ocr-spa`). Names shown as text in the picture ("Jacob" at the bottom left while it is signed) are read about every 0.8 s from a black-on-white copy of the frame's near-white text, matched to the verse text in the caption's language (`sign_lang_ref_language`), paired with the same name in the book-name language's verse without AI (where each name appears in the chapter, and how it sounds: "Rubén" ~ "Ru-bên"), removed by their own letter mask while they show and redrawn at the same size, place and grey. Every word found is printed; fix a wrong or missing one with `--words "Rubén=Ru-bên"` (kept for next time) or `slverse words set S>VT Rubén Ru-bên`, and see them with `slverse words list`. Not used with `--slow`/`--fast` or `trim_mid_transitions` yet. |
| `letter_line` | `true` | In the acrostic chapters (Psalms 9, 10, 25, 34, 37, 111, 112, 119, 145, Proverbs 31, Lamentations 1-4), when the video shows a Hebrew letter line under the reference ("א [Aleph]"), it is removed with the caption and redrawn as the book-name language's Bible prints it ("א [A-lép]" for `VT`), read once from that language's jw.org chapter page and cached. The Hebrew letter uses Noto Sans Hebrew (downloaded once); the SL label moves one line down. Local sources only. Disable once with `--no-letter-line`. |
| `caption_fade_detection` | `true` | In each verse-to-verse or closing transition, reads the source caption's own contrast frame by frame (15 a second) and makes the new reference fade out and back in on that same curve, instead of the fixed down/hold/up thirds. Kept only when the measurement looks right (caption fully shown before the fade, nearly gone inside it); otherwise, and for remote (`--onthefly`) sources, the fixed fade is used. Works through `--slow`/`--fast` and RIFE. Disable once with `--no-caption-fade-detection`. |
| `delogo_engine` | `blur` | `blur` is the normal fast filter; `mask` learns the source caption's own letter shape (glyph-like pixels steady across two samples in a row, about every 0.5 s) and removes only those pixels with ffmpeg's `removelogo`, so the backdrop and a signer's hand beside the letters stay sharp - it falls back to `blur` when no clear shape is found, and on remote (`--onthefly`) sources; `auto` detects likely foreground occlusion and calls configured `ffinpaint`; `inpaint` always tries it. |
| `delogo_mask_grow` | `2` | With `delogo_engine = mask`: pixels the learned letter shape is widened by, to cover antialiased edges and outlines (0-8). Raise it if a faint outline of the old caption stays; lower it to touch less of the picture. |
| `font_family` / `font_weight_main` / `font_weight_estimator` | `noto-sans-display` / `600` / `400` | Overlay typography — see `FONT_FAMILIES` in the script for the other Google Fonts options. |
| `download_max_attempts` / `download_retry_backoff` | `3` / `2` | Retry behavior for chapter/font downloads. |

Config lives in `~/.config/jwkit/slverse/config.toml`. Use `config list|get|set|path|edit|reset|diff|check`; unknown keys and invalid values are rejected by `config set`, while `config check` also catches bad hand edits, malformed mpv quoting, and missing configured executables.

### Verse-end ledger

Each label-based verse-end decision made on a cached segment (`verse_end=label`, local source only) is recorded to `~/.config/jwkit/slverse/verse_end_ledger.json`, one entry per verse window keyed by language, book, chapter, and the marker start and end. An entry records the source `url` and `checksum`, the settings and algorithm version used, the marker start and end, the label boundaries found at each end (`head_boundary`, `boundary`), and the frames added and cut. Each window keeps its latest decision.

The record is used, not just kept: a later run with the same source checksum, the same settings and the same algorithm version reuses a confirmed decision instead of scanning again (the run prints `from record`). Unconfirmed scans are redone. Any change to the checksum, the settings or the algorithm rescans.

Source updates are tracked. If the chapter's checksum differs from the one recorded earlier (for the same window or, for a window not seen before, any other window of that chapter, since a re-edited video usually moves its markers too), the entry is flagged `source_changed` with `previous_checksum`, so a re-cut after a source update is visible. `previous_checksum` is kept on later runs against the same new source; `source_changed` only describes the run that found the difference. When the source changes, the old cached chapter or segment files are discarded and replaced by the new ones. The label boundary is the midpoint between the last frame of one verse and the first frame of the next, taken from the source's real frame timestamps. A write failure never fails an extraction. Delete the file to reset it.

## Common Usage Examples

Extract a specific verse (Revelation 13:1, 2 in FSL) and interpolate to 60fps:

```bash
./slverse extract FSL "Rev 13:1, 2" --interpolate
```

Quoting the reference is optional, so this is equivalent:

```bash
./slverse extract FSL Rev 13:1, 2 --interpolate
```

Use Apple VideoToolbox and HEVC for one extraction, without changing saved configuration:

```bash
./slverse extract FSL "Rev 13:1, 2" --write --encoder videotoolbox --codec hevc
```

Every `slverse config list` setting has a matching `--<dashed-key>` flag on `extract`/`bulk` for a one-run override (e.g. `--delogo-engine inpaint`, `--overlay-fontsize 40`, `--cache-max-size 2G`) - `--encoder`/`--codec`/`--crf`/`--preset` above are just the ones with a shorter, dedicated name. Run `slverse extract --help` for the full list.

Save a single extraction under an explicit filename:

```bash
./slverse extract FSL "Psalm 16:11" --output psalm-16-11.mkv
```

Do the same for every language in your configured list, in parallel:

```bash
./slverse extract all "Rev 13:1, 2" --interpolate
```

Play or encode from the first configured language that has the verse:

```bash
./slverse extract any "phuc truyen luat le 6:4" --play
```

Pull a single verse without ever storing anything on disk:

```bash
./slverse extract FSL "Rev 13:1" --onthefly
```

Cache and keep just this verse window instead - cheaper than a whole chapter for a one-off or a few verses spread across languages:

```bash
./slverse extract FSL "Rev 13:1" --segment
```

Download and keep the WHOLE chapter instead, so more *different* verses from it are free to extract afterward:

```bash
./slverse extract FSL "Rev 13:1" --cache
```

Sync metadata (and verse timestamps) for your whole language list:

```bash
./slverse sync all
```

See who has already-synced coverage of a verse:

```bash
./slverse find Revelation 13:1
./slverse find Revelation 13 1   # same thing, three-argument form
```

Check cache usage and clear it:

```bash
./slverse cache list
./slverse cache clean
```

Precompute a whole book range ahead of time, interpolated to 60fps:

```bash
./slverse bulk FSL --books 40-66 --interpolate
```

Extract a verse with the middle 2 seconds slowed to half speed (RIFE-smoothed if `interpolation_engine = rife`):

```bash
./slverse extract FSL "Rev 13:1" --write --slow 3 5
```

Same, but sped up 2.5x instead, with an explicit `--speed` (accepts a decimal, a fraction like `1/3`, or a percent like `150%`):

```bash
./slverse extract FSL "Rev 13:1" --write --fast 3 5 --speed 2.5
```

Time every video encoder this machine's ffmpeg build actually has (real hardware encoders included) against a real cached sample or a synthetic one, sweeping 3 crf values per codec for a real size/quality tradeoff view (`--quick` for one value per codec instead, faster but coarser), and apply the recommendation:

```bash
./slverse benchmark --apply
```

The winner is the smallest file among everything at SSIM ≥ 0.98 - but ties within 15% of the smallest go to whichever is fastest, so a barely-smaller-but-3x-slower option doesn't win on noise-level size differences (see `docs/ffrife.md`'s codec comparison for a real example this changed the outcome on).

Know how a clip was made, and rebuild it when jw.org replaces its source:

```bash
./slverse inspect "02 Luke_4_6_FSL_cut_rife.mp4"          # source, md5, tool commit, rebuild command
./slverse rebuild --check "/path/to/talk/media"            # which clips' sources has jw.org replaced?
./slverse rebuild "/path/to/talk/media"                    # rebuild just those, in place
./slverse rebuild --force "02 Luke_4_6_FSL_cut_rife.mp4"   # rebuild regardless (e.g. after an ffrife improvement)
```

## Important Behavior / Defaults

- Global configuration is saved in `~/.config/jwkit/slverse/config.toml`. Sync state is split into a small `state.json` (sync timestamps, cached book-name lookups) plus one index file per synced language under `~/.config/jwkit/slverse/index/`, so it stays fast to load as you sync more languages.
- jwkit itself checks for updates automatically at most once a day, only when you run a real command (never `--help`, never in the background) — see [Quick Install](../README.md#quick-install). Controlled by the shared `auto_update` setting in `~/.config/jwkit/config.toml`, not this tool's own config.
- Extraction defaults to `extract_mode = segment`: on a cache miss it stream-copies and caches just the requested verse window while preserving the chapter timestamps used by downstream trimming and overlays. If the fetch fails it safely falls back to the remote source. Every cache-aware request - `extract` preview, `extract --write` (`segment`/`cache` modes), and `find`'s preview - shares one interoperable cache per chapter (`cache_dir/<lang>/<book>_<chapter>/`): a whole chapter, a verse range, or a single verse can all satisfy a *later, narrower* request that falls inside an already-cached window, regardless of which command or mode originally fetched it. Use `--cache` when extracting several different verses from one chapter, so one full-chapter download up front amortizes across all of them - it never becomes the default just because interoperable reuse exists. Cache entries are keyed by the source's own checksum (jw.org's pub-media API), not by filename/URL, so a still-in-progress chapter that gets new or re-recorded verses under the same URL has its stale cached bytes purged and replaced automatically the next time that chapter is used, rather than serving pre-update content indefinitely. Cached files live under `cache_dir` (default `~/.cache/slverse/`), capped at `cache_max_size` (default `1G`) with segments and whole chapters sharing the same LRU budget. Pass `--onthefly` only when you explicitly want no disk cache.
- The tool uses lazy loading: it only downloads or streams a chapter when a specific verse extraction is requested, and only syncs metadata for the languages you've configured (default `ASL,FSL,BVL,INI,SPE`) unless you name others.
- Verse start/end times come from JW.org's own API metadata (backfilled into the local index on first use), not from probing a downloaded video file. Book-name lookups are cached per `api_language` too, instead of hitting jw.org on every extract.
- Book references accept JW.org's standard, official, singular, plural, display-title, and numeric variants. The rendered overlay, output metadata, chapter titles, and default filename always use the matched book's `standardName`, regardless of which accepted variant you typed.
- Encoding quality is configurable (`video_codec`, `video_crf`, `video_preset`) and defaults to `av1` (`libsvtav1 -crf 30 -preset 6` in software - royalty-free and, measured directly, smaller *and* nearly as fast as h264 on this machine; see `docs/ffrife.md`'s codec comparison table for the numbers). This is intentionally higher quality than JW.org's own source encode (~1.07 Mbps H.264 Main@3.1 720p30, per a direct `ffprobe` of a sample video) rather than matching it bitrate-for-bitrate: overlays force a re-encode of an already-lossy source, and re-encoding a second generation at the source's own bitrate would compound visible compression loss. Since clips are short, the absolute file size stays small either way. `video_codec=av1` automatically falls back to `hevc` then `h264` if this machine/ffmpeg build can't actually encode av1 (no hardware AV1 encoder for the configured `hardware_encoder`, and no `libsvtav1`/`libaom-av1` in software) - it prints a one-line notice when that happens. These are still just defaults, not a claim they're best on every machine - GPU vendor/generation, ffmpeg build, and content all change the real answer; run `slverse benchmark` (or accept setup's offer to run it) for this machine's own numbers instead of guessing.
- The interpolation target frame rate is configurable via `interpolation_target_fps` (default `60`, e.g. `./slverse config set interpolation_target_fps 120` or `--interpolation-target-fps 120` for one run) and applies to all three engines (`rife`, `minterpolate`, `framerate`). With `interpolation_engine = rife`, `ffrife`'s `interpolate()` probes the source's real frame rate and computes the exact RIFE frame count needed to hit this target at the source's original duration - so it lands on the flat number you asked for (not a source-fps multiple like 59.94) with no speed change, for any source/target ratio.
- `slverse` sets `rife_scene_detection = false` by default because a verse clip is one continuous shot. Use `--rife-scene-detection` for unusual source material with cuts; standalone `ffrife` keeps detection enabled by default for arbitrary videos.
- Interpolation enablement is separate from engine selection: users default to `interpolate = false` and `interpolation_engine = rife`. Use `--interpolate` or `--no-interpolate` for one run and `-I`/`--interpolation-engine` to select the engine.
- Picks a drawtext-capable `ffmpeg` automatically: it prefers an `ffmpeg-full`-style build (or whatever `ffmpeg_binary`/`ffprobe_binary` you set explicitly) over the stock Homebrew `ffmpeg`, which doesn't include `freetype`/`fontconfig`.
- Book-name matching uses the configured `api_language` priority list and ignores case and diacritics. The default `E` accepts English abbreviations/full names or a plain book number; `VT,E` adds Vietnamese-first lookup with English fallback.
- Reference-language detection first compares a single source marker's exact normalized caption with the replacement caption; an exact match skips delogo/redraw automatically. `sign_lang_ref_language` remains the fallback for multi-verse ranges and spelling/abbreviation differences that cannot be inferred safely from one caption.
- Delogo sizing normally samples three interior frames and analyzes only a 500x105 crop around the known upper-left caption position. It detects persistent near-white, low-chroma glyph pixels without OCR or an image-library dependency, then uses the median box only when a majority agrees. On tested local 720p segments this costs about 0.2 seconds for three samples; the byte analysis itself is about 7ms per frame and FFmpeg startup/decoding is the rest. `font_weight_estimator` remains the automatic fallback for fades, unusual backgrounds, decode failures, or disagreeing samples.
- `extract`/`find`/`bulk` trigger a metadata refresh at most once every `auto_sync_interval_hours` (default 24), so verse availability stays current without ever running `slverse sync` by hand. By default (`auto_sync_background = true`) this refresh runs as a detached background process and never blocks the command that triggered it; set `./slverse config set auto_sync_background false` to sync inline and block instead. Disable the refresh entirely per-run with `--no-auto-sync`, or permanently with `./slverse config set auto_sync false`. A failed or offline attempt still resets the timer, so a bad connection doesn't retry (and pause) on every command for the rest of the day.
- `--slow`/`--fast` need `--write`/`-f` (no live preview for sectioned retiming); boundary times accept `SS.sss`, `MM:SS.sss`, or `HH:MM:SS.sss`, relative to the verse's own start, and must be strictly increasing and inside the verse's duration. `--speed` defaults to `0.5` for `--slow` (half speed / 2× duration) and `3` for `--fast`. Slow sections synthesize their full retimed frame count by default even without `-i`; disable that with `--no-smooth-slow-motion`. RIFE sections remain lossless PNG sequences until concat/overlay, while untouched sections feed directly from the source; the completed clip gets one video encode rather than encoding temporary sections. If the source has audio, each matching audio section is trimmed, zero-based, pitch-preserving `atempo`-retimed, and concatenated beside the video. RIFE absence follows `ffrife`'s existing fallback preference.
- Preview mode (`extract` without `--write`) and `find`'s preview both default to `preview_source = segment`: on a cache miss they fetch just the requested marker window (a contiguous multi-verse request is one combined file), but any request first checks the same per-chapter cache `extract --write` uses (see above) for an already-cached window - whole chapter, a range, or another verse - that covers what's being asked for, so a *different* verse range from an already-cached chapter is never a cache miss just because it doesn't match a prior request byte-for-byte. Set `preview_source = cache` to additionally download and reuse the whole chapter on a miss, or `preview_source = remote` to always stream without disk. `find`'s preview resolves up to `preview_max_parallel` segments concurrently (default 4; `-j`/`--preview-max-parallel` overrides one run) and opens each completed language window while other downloads continue.
- RIFE interpolation honors `--trim-mid-transitions`: each kept range stays lossless through interpolation and all ranges join in the one final encode. `--slow`/`--fast` combined with mid-transition trimming remains unsupported and keeps those transitions.
- Both preview players (`ffplay` by default, `mpv` with `--play`/`-m`) stay open on the last frame once playback ends instead of closing themselves, so you can seek back and review the clip; close the window yourself when you're done.
- Every mpv preview/playback window (`extract`'s live preview, `extract -m`/`--play`, `find`'s preview) is sized via `preview_window_size` (default `65%` of screen size, aspect preserved, via mpv's `--autofit`) rather than opening fullscreen. `find`'s multi-language cascade additionally offsets each window so they don't stack exactly on top of each other, and only the first window that opens takes focus - the rest open behind it, so you can start watching the first while the others keep loading.
- A multi-verse extraction can show more than one distinct source caption in sequence (each verse advances its own marker's label, e.g. "Psalm 16:10" then "Psalm 16:11") - the delogo box is sized to whichever is widest/tallest across the whole window, so it stays correctly sized throughout rather than only for the first verse. The replacement reference overlay follows the same per-verse rhythm - there is never a combined "5:23-24" label; each verse gets its own drawtext switched on exactly when the source moves into it (like old `ffv`), fades matching `overlay_alpha`'s existing paragraph-boundary dip/recovery (only for a *real* transition - see `min_transition_duration`). `--slow`/`--fast` retimes those per-verse switches, and the paragraph-boundary fade itself, along with the video - a boundary landing mid-verse just splits that verse's window across the retimed cut rather than losing the switch.
- Every clip written by `extract --write` carries a provenance record: the exact request (language, reference, window/trims, slow/fast, engine), the source file's URL and jw.org's own MD5 for it, the part of the source it was cut from, the settings that shape the pixels, the jwkit commit and RIFE build, the `slverse extract ...` command that reproduces it, and a hash of the video/audio packets. By default the record is **embedded in the clip itself** (`provenance_mode = embed`): an MP4 gets a small `uuid` box appended after the media data (nothing else in the file changes - title, comment and chapters stay where players read them - and every player skips unknown boxes); an MKV/WebM gets a native `jwkit_provenance` tag. A record over 8 KB is stored zlib-compressed. Read it with `slverse inspect <clip>` (or, for MKV, `ffprobe -show_entries format_tags`). It does not survive re-encoding or a re-mux in another tool, only a straight copy of the file. Other places, set with `provenance_mode` in `~/.config/jwkit/config.toml` or `--provenance` on `extract`/`rebuild`: `beside` (`<clip>.mp4.jwkit.json` next to the clip), `folder` (the same file in `provenance_dir` / `--provenance-dir`; empty means a hidden `.jwkit` folder beside each clip, an absolute path means one central folder), or `none`. A container that can't carry the record (or an embed that fails verification) falls back to `beside` with a warning. A rebuild keeps the previous build's commit/source MD5 in the record's `history`.
- `slverse rebuild` asks jw.org (live, not the saved index) which file it now publishes for each recorded chapter/language. A clip is out of date when that MD5 differs from the one it was cut from; `--check` only reports (exit status 1 if anything is out of date), otherwise those clips are rebuilt in place after refreshing the saved index entry. The old clip is set aside until the new one exists, then sent to the Trash; if the rebuild fails it is put back. `--force` rebuilds every clip found, and `--recorded-settings` replays each record's recorded settings instead of today's configuration. Clips made before records existed can't be rebuilt this way - extract them once with the current slverse to create one. `bulk` outputs get no sidecar.
- `slverse provenance <file-or-folder>... [--to embed|beside|folder] [--dry-run] [--force]` moves existing records between those places without touching their content - e.g. `slverse provenance ~/Talks --to embed` folds old `.jwkit.json` sidecars into the videos (the sidecars go to the Trash once the embedded copy reads back), and `--to beside` does the reverse. It works on records from any jwkit tool (`ffrife`, `jwvideo-mux`). A sidecar whose media file has changed since it was recorded is skipped unless `--force`.

## Notes / Caveats

- `minterpolate` through `ffmpeg` is CPU-bound and very slow. Using `rife-ncnn-vulkan` is highly recommended for users with a dedicated GPU; `slverse setup` tells you exactly what to download for your OS.
- `--onthefly` and `--segment` both seek directly against the CDN URL, which is a byte-approximate seek over the network rather than a local frame-accurate one — fine for casual viewing, and `--segment` avoids repeating that seek on a later request for any already-cached window (not just an identical one - see the cache section above). Use `--cache` (whole chapter) if you need frame-exact boundaries, or want one download to amortize several *different* verses from the same chapter up front.
- `slverse` replaces the legacy `SL/ffv`, `SL/ffvdl`, `SL/sldl`, `SL/sldl_nwt`, `SL/sldl_nwt_info`, and `SL/sl_findlang` scripts, kept for reference only in git history and a local archive, not part of this public repo's working tree.

[↑ Back to README TOC](../README.md#table-of-contents)
