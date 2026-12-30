// @exec: {"yield_time_ms": 120000}
await yield_control()
const args={prompt:`Create an original wide 3:2 cinematic establishing painting for the Night Freight chapter of a dark science fantasy roleplaying game. Use the uploaded portrait sheet solely for brushwork, lit fabric, copper highlights and glowing atmosphere. One uninterrupted widescreen shot, not panels. No text, no UI, no logos. None of the three people from the sheet appear here.

The freight lift has stopped one deck below customs. Both torn ends of the upper braided steel lift cable hang apart, their brightly lit, frayed silver wires clearly visible through an open patch of industrial mesh high against the blue night. The lift car is inexplicably still rising. Beyond the cage, vertical ribbons of turquoise spaceport light fall away into the depths. A huge, battered rectangular freight crate with a vivid vermilion numbered-style seal but no lettering dominates the right foreground. Make its worn metal seams, small dark ventilation slots, waxy orange-red seal and edges catch a warm work light. Whatever is inside remains unseen. The crate has just knocked three times.

On the left, a completely original 32-year-old adult freight pilot in a worn, fully closed russet flight jacket, practical trousers and work boots crouches in profile, holding a palm a finger's width from the crate as she listens for another knock. Slight low angle, strong diagonal leading lines, believable scale. Short dark coiled hair, warm medium brown skin, tense attentive expression. Read her face in a narrow triangle of amber light. Keep her clear of the severed cable silhouette. No magic, weapons, armor, monsters or reveals.

Detailed digital oil painting for a prestige RPG with sharp facial focus, moody chiaroscuro, believable skin texture, bold art-directed silhouettes, luminous rim light. Deep petroleum blues, a single orange practical lamp, atmospheric steam, rich darks and cool colored perspective. Let the quiet gesture carry the suspense.`,transparent_background:false,referenced_image_paths:["/workspace/scratch/ab64a3e46dc8/v160/assets/concept/portrait-direction.png"]}
store('freight-args',args)
const result=await tools.image_gen__imagegen(args)
store('freight-output',result.image_url)
generatedImage(result)

// SGR ASSET SKILL 1
// night-freight@31455d0c1364fe52b9228a2f53f80b820d2f46b667897376b4dc1de7ea33de01
// Output SHA-256 ea4526024d30f34f36eaf1749e9c87acfb7f7757d2a03d873b80cb62b8eda13c
// Tool image_gen__imagegen
// Source status source
// How Apply the painted style to a wide narrative scene. Use the supplied art for technique alone. The pilot design is a concept.
// Use portrait-study@03f4cf6ff7e3c03f484a3d21d783c151d346df3d0ffdc6bc6fc553c5caa70364 [style] Transfer brushwork, edge light and textile detail without copying faces or a panel layout.
// Use freight-opening@f5025e1fd9ab42a4d25a3c5bf0be90ee1217623abc6cc8873eec648c406b7d58 [setting] Keep the torn cable visible through mesh above the freight lift.
// Use freight-opening@f5025e1fd9ab42a4d25a3c5bf0be90ee1217623abc6cc8873eec648c406b7d58 [story] Show the pilot listening at the sealed crate after three knocks. Preserve the mystery.
// Provides [layout] A low diagonal view with a listening figure at left and an oversized crate at right.
// Provides [lighting] One warm cage lamp against cold falling ribbons of light.
// Provides [palette] Petroleum blue shadows, amber practical light and vermilion seal.
// Provides [prop] Riveted rectangular freight crate with scuffed dark seams and red seal.
// See stamp.json for settings, input order and exact source hashes.
