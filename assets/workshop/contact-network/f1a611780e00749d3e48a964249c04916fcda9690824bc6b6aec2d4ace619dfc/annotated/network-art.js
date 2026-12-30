// @exec: {"yield_time_ms": 120000}
await yield_control()
const args={prompt:`A cinematic painted contact sheet of twenty original adult science fantasy NPC headshot portraits for a space opera, portrait-oriented 4:5 poster. Exactly 4 equal columns, 5 equal rows with no gutters, edges touch at even intervals. The sheet has no text and no borders. Each panel is a square. Each cell has one fully visible head upright, face at the center and shoulders, with consistent scale. High quality realistic oil portraiture with restrained brush textures, authentic ages and textile details, a warm key light across faces and a subtle blue rim, softly blurred richly colored varied industrial backgrounds of starship interiors. Stoic, alert, believable individual people with their own expressions. All fully dressed in high-collared work clothing. No repeated heads. Read left to right within each row.
Row 1: (1) human woman dispatcher, 42, warm skin, angular cheeks, platinum pixie crop, charcoal pleated standing collar, slight smile. (2) Male blue alien captain, 51, hairless bulbous cranium, hazel eyes and small scar, coveralls. (3) Adult copper-skinned alien woman pilot, 34, rounded jaw and two thick long head tendrils instead of hair, ear jewelry, flight suit. (4) male mechanic 36, pale face, short silver hair with small ring of forehead horns, gold eyes, coveralls.
Row 2: (1) Blue-skinned alien woman 39, heavy brows and pointed chin, sandy wavy hair, bronze silk and black collar. (2) fair-skinned human man 44 rugged salt and pepper hair, green eyes, utility vest. (3) green-skinned woman librarian 48, dark brown waves and sharp cheeks, subtle black geometric cheek tattoos, earth tone woven robes. (4) copper skinned human man 30, auburn curls grey eyes, beige monk robes.
Row 3: (1) mature female alien healer 55 orange skin, white face patterns and striped navy/white head horns and tendrils, earth colored robes. (2) human male artisan 61 with copper toned skin and short black hair, prominent cheekbones, heavy brows, brown monk robes. (3) Green reptilian alien woman 37 with tapered tubular snout, large amber eyes, two short antennae, travel coat. (4) Dark brown skinned middle-aged human man 46 with dark wavy hair, violet eyes, ear cuff, formal attire.
Row 4: (1) Adult sea-green alien woman courier 28 with freckles, large amber eyes and flowing head tentacles, dark coat over bronze shirt. (2) Bald blue-green male alien with long domed skull, amber eyes and freckles, travel coat. (3) Deep brown skinned human woman interpreter 33, jet black waves, hazel eyes, formal jacket with white piping. (4) human male engineer 58 with a rounded fair face, straight dark graying hair, expressive brows, work jacket.
Row 5: (1) olive-skinned alien woman 35, short black bob parted to show small crown of horns, sharp chin, freckles, matte high collar. (2) olive-green alien man 32, fine geometric small cheek markings, salt and pepper hair, violet eyes, professional jacket. (3) smiling deep brown skinned human woman physician 41 with soft brown wavy hair, amber eyes, small cheek scar, slate coat. (4) light blue-skinned stern male alien journalist 53, silver hair, blue eyes, dark formal coat.
Each row has FOUR different people evenly spaced. Fill the whole frame. No lettering anywhere.`,transparent_background:false}
store('network-art',args)
const result=await tools.image_gen__imagegen(args)
generatedImage(result)

// SGR ASSET SKILL 1
// contact-network@f1a611780e00749d3e48a964249c04916fcda9690824bc6b6aec2d4ace619dfc
// Output SHA-256 60d442adb2f603ab00d64d714e3d6e144b8548ccc560b86a1bddbe8bb96ae4f0
// Tool image_gen__imagegen
// Source status source
// How Paint twenty newly generated characters as four columns and five rows, in network order.
// Original source. No parent asset skills.
// Provides [identity] Twenty original spaceport, workshop, Temple and intelligence contacts. Preserve the subject order.
// Provides [style] Warm portrait illumination, realistic age, fine brush textures and cool edge light.
// See stamp.json for settings, input order and exact source hashes.
