# Nordic runtime repair verification

Victoria 3 1.15.2 (Steam build 26763837, unmodded checksum `fb14`), Apple M4, macOS 27.0.1. This port targets **new games**. Earlier campaign saves were used to reproduce specific bugs. The installed game and subscribed Workshop original served as read-only references.

The test profiles used Low user settings, disabled rendering and sound, and loaded only the standalone port. The unmodded control used zero mods. The 14 engine DLC entries were American Buildings Pack, Charters of Commerce, Dawn of Wonder, Free Trains Pack, Iberian Twilight, Melodies for the Masses, National Awakening, Region Pack 1, Songs of the Homeland, Sphere of Influence, Trade Ships Bonus Pack, Victoria 2 Remastered Soundtrack, Voice of the People and Voice of the People Preorder.

## What changed

- **Iceland.** The Scandinavian unification weight uses the installed game's optional country comparison. Its −25 applies only to Iceland. A probe checked that the comparison was false with Iceland absent and true for a country given the Iceland tag.
- **Ideology.** The engine evaluates group-leader selection in interest-group scope and other character selection in character scope. Group tests now run on the group directly or the character's affiliated group. The Romantic check visits the group's leader or the character. The country ruler bonus remains separate. The non-leader path now reads ideological choice flags on the affiliated group, as the installed native ideologies do. Both paths look for promotion, suppression and defeat on the Scandinavian movement carrying those modifiers. The existing laws, group eligibility and numerical weights were retained.
- **Denmark.** A controlled test with a Radical interest-group leader showed that the original group-level Radical check was false. The petition now tests the leader and draws from the same eligible groups it advertised. The local unrest event requires the Danish journal. For cross-border propagation the eligibility test excludes leaders the native recipient event would reject. The Danish journal calls native victory or defeat once and honors a verdict the native chain already delivered. Failure and timeout use the native defeat handoff consumed by event `peoples_springtime.8`. Removed the unused Danish recipient and European ending event IDs, the obsolete cooldown check and private completion markers. The native European dispatcher retains control of the worldwide ending.
- **Law and artwork.** The installed build accepts enactment speed. A speed factor of 0.83333 gives approximately 1.20 times the neutral enactment duration. Other speed modifiers stack normally. The Scandinavian flag retains its 150 × 150 dimensions, eight mip levels, alpha and sRGB encoding in uncompressed RGBA. The Sundsvall harbour remains BC3-compressed. Its width increased from 975 to 976 by repeating its last column. A decoded pixel comparison verified the original image area.
- **Journal text and unused state.** Added display-only English activation descriptions to 31 inherited journals. Removed three write-only event flags for the Consulate Question, the Norwegian flag and the Storting. Kept the Norwegian option effects, notifications and scope saved for the Storting event.

## Comparison

The matched 1890 input was the same 1 January autosave (SHA-256 prefix `4e7fabea6eb6`). Both sessions ran to 3 September 1890. The old build was the clean century-campaign export. The corrected release was tested without diagnostic events. Counts come from the engine error log.

| Error or warning | Old | Corrected |
| --- | ---: | ---: |
| Iceland country lookup or comparison | 2 | 0 |
| Nordic leader ideology script errors | 9 | 0 |
| Missing journal activation descriptions | 31 | 0 |
| Unknown Danish law modifier | 1 | 0 |
| Invalid compressed texture dimensions | 2 | 0 |
| Orphaned Danish Springtime events | 2 | 0 |
| Unused or unset variables | 4 | 0 |

## New game, historical saves and functional tests

The compatibility source is `1c478fb`. The integrated standalone source is `cd4eb67`. All 84 files in the staged runtime directories matched the integrated project byte for byte. The separately developed civic-unification work stayed on its own branch. The native game data and test saves stayed outside Git.

| Input | Check |
| --- | --- |
| New Sweden, 1 January 1836 | Reached 3 January 1837. The January save retained Sweden’s original Jernkontoret journal, dated 1 January 1836, in domestic preparation. |
| New campaign's 1 January 1837 save | Reloaded in another private profile and reached 3 February. The original journal and preparation phase persisted. |
| 1 January 1890 Swedish checkpoint | Compared with the pre-repair build through 3 September. The original input had 12 concluded mod journals. |
| 1 January 1914 Scandinavian checkpoint | Checked the 15 inherited journal outcomes across the February autosave. |
| 1 January 1936 Scandinavian checkpoint | Loaded the prior century campaign’s end save with 16 different concluded journals and advanced one diagnostic day. |

Controlled copies exercised the Iceland comparison and both ideology scopes. The role checks returned 125 for the Armed Forces and an affiliated character without Romantic, 175 with Romantic, and 75 for Landowners without Romantic, relative to a base of 100 in the isolated conditions. For both role paths, applying the movement modifiers in turn produced adjustments of 0, +25, −25 and −50. Ordinary replays used the complete weights and no instrumentation.

In matched copies of the 1866 save, Denmark began at +27.000% aggregate law enactment speed. The control remained at +27.000% on days 1, 3, 7 and 14. With the concessions, the engine reported +10.333% on all four dates, a difference of −16.667 percentage points.

The Danish petition selected a group whose leader was Radical. Danish local unrest ran on the 1866 fixture, where Denmark owned the active Danish journal and had no active native Springtime journal of its own. In the 1836 case the local journal was inactive, and the same event did not fire. Both setups supplied discontent and a Radical leader. In the new 1836 fixture a Danish defeat consumed the native handoff marker and recorded the conservative verdict. The separate Norwegian victory case recorded the native Radical verdict. The April saves retained one verdict per country after the opposite handoff was attempted.

The compatibility branch passed 32 source tests and the standalone branch passed 35. The installed-game checker reported zero errors. All 15 externally referenced Springtime English localization keys were present in the game files. The private checkpoint collector now opens a single save handle across rotation. Its March 1837 capture matched the completed monthly save byte for byte.

## Remaining diagnostics

These were short replays of the repaired build. The full 1836–1936 campaign is recorded separately on the earlier build.

The fresh unmodded control also reported 1,224 missing particle-entity messages with rendering disabled. The engine continued to report blank key references when loading saves. The unmodified 1890 input contained 1,164 empty objective-subgoal fields, and the before and after loads each logged 1,164 blank-key messages. Other messages named installed game scripts. The Mac executable still raised its shutdown mutex exception after the requested final tick and quit. A macOS crash report places termination in the executable’s property-cache destructor during process exit, followed by the crash reporter. Interactive frame rate and Steam cloud delivery were outside these tests.
