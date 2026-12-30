part of 'npc_compiler.dart';

/// Private art direction swatches. These are creative design choices for
/// composites. No reference supplies behavior, age, allegiance or personality.
const portraitKeys = ['frameRef', 'faceRef', 'accentRef'];
const moods = [
  'Seductive',
  'Playful',
  'Regal',
  'Guarded',
  'Pragmatic',
  'Serene'
];
const _swatches = '''
Lena Paul|Full hourglass|Full cheeks and rounded chin|Loose honey waves
Mia Malkova|Long athletic curves|Soft oval with high cheeks|Champagne lengths
Angela White|Full compact curves|Sculpted brows and rounded jaw|Espresso waves
Gianna Michaels|Statuesque full figure|Wide smile and lifted cheeks|Chestnut curls
Honey Gold|Petite athletic|Tapered jaw and warm smile|Dark tousled layers
Abigail Mac|Toned hourglass|High cheeks and almond eyes|Glossy brunette layers
Riley Reid|Petite slender|Soft cheeks and expressive brows|Loose light brown hair
Mia Khalifa|Compact hourglass|Strong brows and oval jaw|Long raven hair
Eva Lovia|Balanced athletic curves|Refined cheekbones and wide eyes|Dark chocolate waves
Sasha Grey|Slender angular|Long oval and level brows|Straight ink-black hair
Natasha Nice|Soft full figure|Round cheeks and defined lips|Warm brunette curls
Adriana Chechik|Compact athletic|Small chin and arched brows|Dark side part
Brandi Love|Tall toned hourglass|Defined cheeks and long jaw|Golden layers
Alexis Texas|Full hips and strong legs|Rounded jaw and bright eyes|Pale gold waves
Belle Knox|Petite balanced|Heart-shaped face and high brows|Long brown waves
Vanna Bardot|Slender athletic|Fine jaw and wide-set eyes|Auburn waves
Sophie Rain|Soft hourglass|Full lips and rounded cheeks|Glossy brown lengths
Emily Ratajkowski|Long lean hourglass|Prominent lips and angular cheeks|Dark center part
Belle Delphine|Petite fine frame|Rounded eyes and pointed chin|Rose curls
Salma Hayek|Petite full hourglass|High rounded cheeks and strong arches|Thick midnight waves
Ana de Armas|Compact graceful curves|Soft heart shape and broad smile|Chestnut bob
Sydney Sweeney|Petite hourglass|Wide-set eyes and delicate jaw|Wheat-blonde layers
Monica Bellucci|Statuesque soft curves|Full lips and sculpted oval|Dark side-swept waves
Alexandra Daddario|Tall athletic curves|Broad cheekbones and wide eyes|Deep brown waves
Christina Hendricks|Full sculpted hourglass|High rounded cheeks and small chin|Copper pin curls
Ashley Graham|Full broad curves|Strong jaw and arched brows|Brunette blowout
Sofia Vergara|Long full hourglass|High cheeks and broad smile|Caramel waves
Kelly Brook|Soft balanced hourglass|Softly sculpted cheeks and dimples|Chestnut side part
Kate Upton|Tall full athletic|Round cheeks and a small dimple|Sunlit blonde waves
Kat Dennings|Compact soft curves|Defined lips and expressive eyes|Long mahogany curls
Denise Milani|Compact full hourglass|Defined cheek line and short jaw|Dark glossy curls
Hayley Atwell|Strong balanced curves|Oval cheeks and a defined brow|Brown rolled waves
Iskra Lawrence|Strong full hips|Soft cheeks and rounded chin|Warm gold waves
Barbie Ferreira|Full rounded frame|Wide eyes and full brows|Black layered bob
Ariana Grande|Petite slender|Delicate jaw and arched brows|High chestnut ponytail
Jenna Ortega|Compact slender|Sharp chin and defined cheeks|Dark cropped fringe
Lily Collins|Fine angular frame|Bold brows and tapered face|Short glossy brown waves
Lucy Hale|Petite balanced|Wide eyes and angled brows|Dark blunt bob
Emma Roberts|Long fine frame|Fine cheekbones and small mouth|Pale blonde lob
Vanessa Hudgens|Petite toned|Rounded cheeks and almond eyes|Thick black curls
Natalie Portman|Delicate balanced frame|Oval face and precise jaw|Neat brown chignon
Mila Kunis|Compact graceful|Large almond eyes and full cheeks|Silky espresso layers
Camila Mendes|Petite athletic curves|Straight bold brows and small chin|Dark polished part
Victoria Justice|Long slender frame|High cheeks and balanced jaw|Straight dark lengths
Gal Gadot|Tall lean athletic|Long cheek line and strong jaw|Dark swept-back knot
Jessica Biel|Broad athletic shoulders|Square jaw and high cheeks|Caramel layered waves
Scarlett Johansson|Compact athletic curves|High cheeks and full lips|Champagne swept bob
Jessica Alba|Lean toned curves|Oval jaw and luminous smile|Warm brown highlights
Michelle Rodriguez|Compact muscular|Strong jaw and hooded eyes|Loose black waves
Alicia Vikander|Fine muscular frame|Tapered oval and wide-set eyes|Chestnut low knot
Brie Larson|Strong athletic|Broad smile and angular chin|Sandy waves
Charlize Theron|Tall statuesque|High flat cheekbones and angular jaw|Platinum crop
Katheryn Winnick|Athletic hourglass|Defined brow and angular cheeks|Golden side braids
Ronda Rousey|Broad muscular|Strong jaw and rounded cheeks|Blonde tight braids
Eva Green|Long elegant curves|High arches and deep-set eyes|Jet black waves
Penélope Cruz|Compact curvaceous|Almond eyes and defined nose|Dark voluminous layers
Rachel Weisz|Balanced soft curves|Strong brows and sculpted jaw|Rich mahogany waves
Catherine Zeta-Jones|Statuesque hourglass|Angular cheeks and full smile|Sleek raven lengths
Angelina Jolie|Tall sinewy|Angular jaw and full lips|Swept-back brown waves
Rebecca Ferguson|Lean balanced frame|High cheeks and narrow eyes|Copper brown layers
Elizabeth Hurley|Long toned curves|Long oval and high arches|Honey brown waves
Jessica Chastain|Elegant hourglass|High cheeks and fine chin|Long red waves
Rosamund Pike|Tall slender|Cut-glass cheekbones and fine jaw|Ash blonde bob
Halle Berry|Compact muscular curves|High cheekbones and tapered chin|Tousled dark pixie
Megan Fox|Petite toned hourglass|Defined cheekbones and lifted brows|Black satin waves
Madison Beer|Fine curving frame|Full lips and heart-shaped jaw|Long cocoa waves
Irina Shayk|Long athletic|Heavy-lidded eyes and strong cheeks|Slicked dark part
Adriana Lima|Tall athletic hourglass|Lifted eyes and strong arches|Dark loose lengths
Barbara Palvin|Soft athletic curves|Round cheeks and wide eyes|Soft brown waves
Margot Robbie|Long balanced curves|Broad cheekbones and square chin|Sun-gold layers
Eiza González|Tall lean curves|High cheeks and tapered jaw|Espresso bob
Jasmine Tookes|Long toned frame|Defined cheeks and almond eyes|Sleek dark bun
Priyanka Chopra Jonas|Strong hourglass|Full lips and strong brow|Dark cascading waves
Beyoncé|Powerful full curves|Soft cheeks and long oval|Golden curls
Ruby Rose|Lean angular frame|Chiseled jaw and bold brows|Short dark undercut
Zoë Kravitz|Petite angular|Sharp cheeks and narrow chin|Fine dark braids
Halsey|Compact lean|Defined lips and pointed chin|Cobalt crop
Kristen Stewart|Long wiry frame|Angular jaw and hooded eyes|Tousled ash layers
Anya Taylor-Joy|Long fine frame|Wide-set eyes and high cheekbones|Long pale blonde hair
Cara Delevingne|Tall slim athletic|Heavy brows and pointed chin|Ash blonde shag
Mary Elizabeth Winstead|Long graceful frame|Wide smile and defined chin|Short dark waves
Karen Gillan|Tall long-limbed|High forehead and rounded jaw|Long copper hair
Elizabeth Olsen|Soft slender frame|Rounded cheeks and arched brows|Sandy brown waves
Florence Pugh|Compact strong curves|Rounded jaw and bold brows|Short blonde sweep
Doja Cat|Compact fluid curves|High cheeks and lifted eyes|Close silver crop
Megan Thee Stallion|Tall powerful hourglass|High cheeks and full smile|Long polished waves
Cardi B|Compact full curves|Strong cheek line and full lips|Sharp black bob
Shakira|Petite athletic curves|Soft oval and wide smile|Wild golden curls
''';

final portraitPalette =
    _swatches.trim().split('\n').map((s) => s.split('|')).toList();

RecordMap designPortrait(Rolls roll, RecordMap locks, String faction,
    String role, List<String> traits, bool combat, bool former, String base) {
  final available = List.of(portraitPalette);
  final selected = <String, List<String>>{};
  for (final k in portraitKeys.where(locks.containsKey)) {
    final entry = available.where((r) => r[0] == locks[k]).firstOrNull;
    if (entry == null) throw FormatException('Unknown or duplicate $k');
    selected[k] = entry;
    available.remove(entry);
  }
  for (final k in portraitKeys) {
    if (!selected.containsKey(k))
      selected[k] = available.removeAt(roll.num(k, 0, available.length - 1));
  }
  final witch = faction == 'NIGH' && !former;
  final guarded =
      traits.any(['Reserved', 'Stoic', 'Guarded', 'Disciplined'].contains);
  final lively =
      traits.any(['Playful', 'Charismatic', 'Witty', 'Romantic'].contains);
  final mood = locks['demeanor'] ??
      (guarded
          ? 'Guarded'
          : roll.rand('allure') <
                  (witch
                      ? .62
                      : lively
                          ? .39
                          : .12)
              ? 'Seductive'
              : lively
                  ? 'Playful'
                  : traits.contains('Sophisticated')
                      ? 'Regal'
                      : traits.contains('Compassionate')
                          ? 'Serene'
                          : 'Pragmatic');
  if (!moods.contains(mood)) throw const FormatException('Invalid demeanor');
  final field = combat ||
      RegExp('Huntress|Guardian|Soldier|Trooper|Guard|Assassin|Commando|Scout|Warrior|Raider')
          .hasMatch(role);
  final practical =
      RegExp('Pilot|Mechanic|Engineer|Medic|Healer|Herbalist|Technician|Miner')
          .hasMatch(role);
  final (detail, expression) = switch (mood) {
    'Seductive' => (
        'sculpted waist, sweeping diagonal lines, satin accents',
        'knowing half-smile, chin slightly lowered, steady eye contact'
      ),
    'Playful' => (
        'asymmetric folds and bright contrast piping',
        'one lifted brow, a smile just forming'
      ),
    'Regal' => (
        'high sculpted collar and sweeping vertical pleats',
        'level chin, calm appraisal'
      ),
    'Guarded' => (
        'overlapping high collar and quiet matte layers',
        'watchful sideways glance, shoulders angled'
      ),
    'Serene' => (
        'soft cross folds and tonal stitching',
        'open posture, quiet warmth'
      ),
    _ => (
        'clean pressed seams and a close practical cut',
        'alert eyes, economical posture'
      )
  };
  final attire = switch ((witch, field, practical)) {
    (true, true, _) =>
      'Dathomiri hunting robes, fitted wine-red leather with articulated black guards, a low hood and bound sleeves',
    (true, _, true) =>
      'Dathomiri working robes, belted madder linen, rolled sleeves and a soot-dark apron',
    (true, _, _) => mood == 'Seductive'
        ? 'Dathomiri ceremonial robes, off-shoulder oxblood silk over an opaque wrapped bodice with a black cinched waist and silver crescent clasp'
        : 'Dathomiri ritual robes, layered garnet and charcoal with bone-white embroidery',
    _ when faction == 'JEDI' && !former =>
      'Jedi robes, layered earth-toned tunic and woven obi',
    (_, true, _) =>
      'Field uniform, fitted reinforced panels and flexible articulated sleeves',
    (_, _, true) => 'Tailored work suit with secured cuffs and a utility belt',
    _ when role.contains('Broker') => mood == 'Guarded'
        ? 'Tailored charcoal suit with a stand collar and concealed fastenings'
        : 'Midnight teal velvet suit with sweeping gold lapels over fitted satin',
    _ => mood == 'Seductive'
        ? roll.text('finery',
            'Midnight teal velvet suit with sweeping gold lapels over fitted satin|Backless amethyst evening gown with an opaque draped front|Fitted black high-slit coat over a bronze silk jumpsuit')
        : base
  };
  return {
    'sources': {for (final k in portraitKeys) k: selected[k]![0]},
    'physique': selected['frameRef']![1],
    'face': selected['faceRef']![2],
    'hair': selected['accentRef']![3],
    'demeanor': mood,
    'expression': expression,
    'presentation': '$attire, $detail'
  };
}
