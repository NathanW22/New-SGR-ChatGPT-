// @exec: {"yield_time_ms": 120000}
await yield_control()
const r=await tools.image_gen__imagegen({prompt:`Create a spectacular polished cinematic dark sci-fi fantasy game character portrait TRIPTYCH, wide horizontal 3:2 canvas, edge to edge three vertical panels of exactly equal width, no margins, no divider lines or labels. No text. Each is a separate mid-thigh-up portrait with her entire head in frame, in a different location. Three entirely original, strikingly beautiful mature adult women, each visibly 30-40, distinct faces, glamorous, confident and magnetic with elegant sensuality. Detailed digital oil painting for a prestige RPG with sharp facial focus, moody chiaroscuro, believable skin texture, bold art-directed silhouettes, luminous rim light, designer costume, fully clothed in opaque tailored fabric.
LEFT: A Dathomiri coven ritualist in a misty crimson forest with eerie jade fireflies. Porcelain ash-grey complexion, precise charcoal geometric markings curving along high cheekbones, golden eyes, long black hair tightly braided into a high crown, sculpted hourglass silhouette. A knowing sideways smile, chin lowered, holds our gaze. Deep oxblood asymmetrical off-shoulder draped silk robes, fitted black corseted waist over wrapped opaque crimson bodice, polished crescent-shaped silver clasp. Her raised hand twirls an ethereal strand of green flame.
CENTER: A charismatic human interstellar cardsharp and information broker with rich dark brown skin, full elegant figure, long voluminous copper curls, softly arched brows, warm hazel eyes and mischievous grin. In a neon cantina, cool blue violet evening bokeh. Sharp, fitted midnight teal formal velvet trouser suit with gold piping, plunging lapels over an opaque fitted satin top. She rolls a single golden gaming token across her knuckles.
RIGHT: A lean athletic and powerful adult coven huntress with angular features, silver short swept-back hair, pale lavender skin and thin black graphic forehead markings. Steely grey eyes, watchful aloof expression, head turned over her shoulder to look at viewer. Rich carmine hood laid down, fitted weathered wine-red layered leather hunting tunic with black segmented armor, narrow cross straps and strapped bracers, practical hunting bow over her back. Misty dark evergreen alien marsh at moonrise with vivid red crescent moon behind her. Clearly different faces, colors, poses and costumes across the three highly finished portraits. No modern elements, no likeness of celebrities or existing characters.` ,transparent_background:false})
store("art150",r.image_url);generatedImage(r)

// SGR ASSET SKILL 1
// portrait-study@03f4cf6ff7e3c03f484a3d21d783c151d346df3d0ffdc6bc6fc553c5caa70364
// Output SHA-256 db28bb93ffd2c1b76864fc422330208e75fe2ceb0965385afc67801d8a90cbb1
// Tool image_gen__imagegen
// Source status source
// How Render three original character studies as one image. Preserve the study as the visual reference.
// Original source. No parent asset skills.
// Provides [layout] Three equally wide portraits across a single 3:2 frame.
// Provides [lighting] A shaped three-quarter key catches the eyes and cheek planes. Deep colored shadows, narrow complementary rim light separating hair and shoulders, atmospheric depth and small out-of-focus lights. Keep the face sharper than the setting. Preserve natural skin tones under colored light. Render different textile, leather and metal surfaces with distinct highlights.
// Provides [style] Detailed digital oil painting for a prestige RPG with sharp facial focus, moody chiaroscuro, believable skin texture, bold art-directed silhouettes, luminous rim light, designer costume, fully clothed in opaque tailored fabric.
// See stamp.json for settings, input order and exact source hashes.
