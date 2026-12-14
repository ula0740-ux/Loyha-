# Takt Time — 3D remake

**Finished 2026-12-14:** `Takt_Time_3D_Sonet_1080p.mp4` (129 s, 1920×1080, 2-pass ~5.6 Mb/s to stay under GitHub's 100 MB; −14 LUFS).

The approved 129 s Takt Time film (`video/takt-film/`), remade with Higgsfield Seedance 2.5 3D-animated footage.

- **Cars:** the user's white Kia Sonet (Higgsfield ref `ceb22917…`), always ONE single row on the conveyor.
- **Foreman:** Usta (Magnific ref, Higgsfield `69b40745…`).
- **Locations:** varied per scene (drone exterior, body-shop robots, paint shop, control room, inspection tunnel, sunset yard). Background workers chat and joke while they work (user request, 2026-12-13).
- **Graphics:** the original formulas and numbers as a transparent HOLOGRAM layer: glow, chromatic split, scanlines, flicker and glitch, floating 3D perspective, light-scan transitions instead of lime wipes. The user chose "gologramma grafika".
- **Audio:** the approved mix of the original film is unchanged (Sarah, eleven_v4). The terms Takt Time / Uptime / Actual Takt Time stay in English: the user confirmed this on 2026-12-13 after trying Uzbek terms.
- **Scene prompts:** `scenes.json` (style + 9 scenes; Seedance 720p 16:9, `generate_audio:false`, use_unlim).

## Notes
- The 9 Seedance jobs are listed in `higgsfield_jobs.json`; each took ~1–1.5 h in the trial (Unlimited) queue in the evening (Tashkent), with one job at a time.
- The "REJA BAJARILDI" stamp was shrunk (166 px, ls 4) because its last "I" fell outside the frame. The original `takt-film` has the same issue.
- The overlay's final 3 s were re-rendered to `overlay_end.mov` (frames 3780–3870). `assemble.py` splices it in.

## Build
1. `cd overlay && python3 render.py render ../overlay.mov 0 129 4` (RGBA qtrle, ~5 GB, not committed; ROOT = this folder).
2. Put clips in `build/../clips/s1.mp4 … s9.mp4` (paths are relative to `assemble.py`'s folder; adjust `D`).
3. `python3 build/assemble.py OUT.mp4`: fits each clip to its narration window, overlays the holograms and copies the original audio.
