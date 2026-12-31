# Kubo Keepers – project notes

Source of truth for decisions. Update on every change.

## Basics
- Repo: `gnotesamsung7-hue/kubo-keepers` (public). Package name: `com.markdave.kubokeepers`. Do not change it (installed copies would need an uninstall).
- Version: `const VERSION` in `docs/index.html` (shown on the title screen, boot screen, settings and the QR card). Current: **1.2.0** (31 Dec 2026).
- The game is `docs/` only. GitHub Pages serves it for computers, the workflow copies it into the APK, and the same folder is the Claude artifact.

## Layout
```
docs/index.html        the game (all game code)
docs/qr-card.html      printable A6 QR card (APK latest-release link)
docs/models.js         Blender models, packed (made by tools/pack_models.py)
docs/three.min.js, GLTFLoader.js, qrcode.min.js, jsQR.js, fonts/   libraries, all offline
models/make_models.py  Blender script that builds every hero, enemy and hut model
models/glb/*.glb       the models (welded + quantized), models/kubo-keepers-models.blend for editing
tools/pack_models.py   packs models/glb into docs/models.js
app/                   Android WebView wrapper (LanBridge = phone-to-phone Wi-Fi, permissions for camera + mic)
.github/workflows/main.yml   builds the signed APK on every push to main
ART_PROMPTS.md, USER_GUIDE.md
```

## Build and signing
- APK is built only on GitHub Actions. Nothing is installed on the XP laptop.
- Release asset is always `kubo-keepers.apk` on the `apk-latest` release, so this link always works:
  `https://github.com/gnotesamsung7-hue/kubo-keepers/releases/latest/download/kubo-keepers.apk`
- Signing comes from GitHub Secrets: `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`.
  The keystore is no longer in the repo (from v1.1.0). The real files live only in `Documents/Secrets/kubo-keepers/` on the personal laptop, with a USB backup.
- Same key as earlier builds, so updates install over the old app.

## Co-op
- Two APK phones: native Wi-Fi (TCP 47321, UDP discovery beacon 47322), host is the authority.
- Phone + computer, or two computers: WebRTC data channel, offer/answer swapped by QR code (or copy and paste). No STUN/TURN needed on a local network. In the APK this is behind **Play with a computer (QR codes)**.
- Host and guest must run the same version (snapshot format changed in 1.1.0: enemies carry a flags field).

## Enemy AI (1.1.0)
- One behavior-tree runtime shared by all enemies; every timer/cooldown lives on the enemy. Decisions at about 8 Hz, movement every frame.
- Regular enemies: stunned → hurt + healer near → seek healer; hurt → panic (hug the far side of the path from the nearest tower, faster); drone aiming at runner/flyer/swarm/scam → dodge (3 s cooldown kept across resets); lonely swarm → regroup 2 s (6 s cooldown); else walk.
- Support: Healer (Moss Mender / Ang Interes) heals 8% (bosses 3%) every 1.5 s within 2 tiles. Shield carrier (Shellback / Sekyu) halves damage to allies within 1.5 tiles; Tesla lightning ignores it. Healers from level 6, shields from level 9; healer also in TUPAD.
- Bosses: utility scoring with compensation and a 0.05 stickiness bonus. Summon from 66% HP, shield from 66% when focused, charge from 33% near the end. Each move has a cooldown.
- Tests: `node test/ai_test.js` (18 checks), balance bot `node test/bot.js` (both kept outside the repo).

## Click to move (1.2.0, desktop only)
- Click the ground: the player walks there (gold ring marks the target). Click a build spot or tower: walk to 0.75 from it, then the tower menu opens. Standing next to it already: the menu opens at once.
- Ray from the camera to the ground plane (y = 0). Spots highlight under the cursor. Any WASD/arrow key cancels the walk. In the drone, clicks fire instead.
- Works for the co-op guest too (movement is local, same as keys).

## Endless level (1.2.0)
- Key `E1`, both editions, always unlocked (level select → Endless tab). Fixed map (seed 4242, stage 1 theme: Ember Coast / Katapusan).
- Waves are made as you go: new enemy types join at waves 1, 3, 4, 5, 7, 9, 12; a boss every 10th wave (2 bosses from wave 40).
- Enemy HP grows 8% per wave (geometric); kill bounty grows 4% per wave. Never wins; ends when the hut is overrun.
- Score = wave reached, best saved per edition (`save.endless`). 1 gem per 5 waves. HUD shows "Wave N · Best B".
- Bot test: no towers loses at wave 4; a near-perfect bot (all towers, upgrades, research) reaches wave 41 in about 22 minutes.

## Balance
- Wave curve check (tower-defense skill) shows early spikes and easy late waves on most levels. This was already there before 1.1.0; the new enemies barely change it. Not changed yet: open decision.

## Models
- 28 smooth models: 4 heroes + 2 TUPAD heroes, 2 huts, 20 enemies (both editions, incl. healer/shield). 1,000 to 4,400 triangles each, 2.2 MB packed.
- Flyers have `wingL`/`wingR`, shield carriers have `shield` as separate parts. Models face +Z in three.js.
- Towers, kids, drones and decor are still built in code.

## What works / not tested
- Tested in a headless browser: click to move (ground, spot, tower, key cancel, drone, co-op guest), endless (HUD, end screen, best), desktop and phone layouts, boot, cursor, hologram, background, settings, sound studio (fake mic), share QR (decoded), Wi-Fi co-op (mocked bridge), desktop ↔ APK-page WebRTC.
- Not tested: real phones, two real devices on Wi-Fi or hotspot, camera and mic inside the APK, the APK build itself until the Actions run is green.
