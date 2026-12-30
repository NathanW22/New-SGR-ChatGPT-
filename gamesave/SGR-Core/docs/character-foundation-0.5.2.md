# Character foundation 0.5.2

Profiles now retain multiple newline-separated perks and explicit numeric attribute intentions alongside original text. Numeric entries use `Name: 90/100`; duplicates and out-of-range values are rejected. No default stats or bonuses are assigned. The creator validates numeric entries before advancing. Narrative policy distinguishes potential from granted abilities and avoids inventing committed assets.

Compatibility: additive JSON fields, no database migration. Existing profiles are not retroactively compiled. Origin, power resolution, inventory and autonomous world simulation remain pending. Flutter/Dart SDK was unavailable in the editing environment; added tests require execution in the normal build environment.
