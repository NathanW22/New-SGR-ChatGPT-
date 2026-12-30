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
