# Native campaign layout · 1221

Keep the linked campaign card in lib/campaign_deck.dart. Reuse the Play writer, saved menu order, contact projection and verified portrait lookup. The release recorder archives the source, render harness, interface and tests under native-campaign-1221. See [client gates](../docs/native-clients.md).

## Render a design review

From a verified development checkout with Flutter packages installed, set these environment variables locally.

- SGR_RENDER_SAVE points to a verified folder campaign. Use an isolated copy.
- SGR_RENDER_FONTS points to the Flutter SDK bin/cache/artifacts/material_fonts directory.
- SGR_RENDER_DIR names a new private directory outside the project.
- SGR_RENDER_REFERENCE optionally points to a player-provided 1125 × 1378 reference with a portrait at x 109, y 79, width 313 and height 420. This optional design viewport assumes a missing saved portrait. Omit it for faithful rendering of the saved image.

Run `flutter test --no-pub tools/native_preview_test.dart`. The harness renders the actual linked Play widget at 412 × 915, 1280 × 800 and 1440 × 900, then emits two-pixel-per-unit PNGs. The Preview label stands in for the provider. No network traffic, profile edits or save writes are needed. Reference artwork is an illustration for layout review only. Keep renders and inputs private. To adapt a new NPC use only authorized observed art with its own fingerprint. Never attach a layout render as evidence.

Validate compact, expanded and large-text layouts with test/native_deck_test.dart. Change menu scope only through the owner's saved layout and registered public projections. Keep view logic independent of simulation and AI. Update the archive and regenerate the index whenever the release changes.

For the 1.23.0 shelf follow [local campaigns](../docs/native-clients.md). Run flutter test test/campaign_shelf_test.dart test/native_deck_test.dart. The 18 authored native.layout.v1 cases are viewport test inputs only. Verify selection rechecks both digests and never publish private render inputs.
