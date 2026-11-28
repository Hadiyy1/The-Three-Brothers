# Fresh standalone campaign with the Nordic repairs

Sweden started on 1 January 1836 in Victoria 3 1.15.2, Steam build 26763837 on the Mac. The opening campaign and comparison used the standalone Three Brothers development port at `8149110`. The completed timeline used the Folkhemmet correction at `e01fc1c` from its 1 January 1900 save. The earlier-build comparison continued separately to April 1914 and was then stopped to keep a single game process running. Both ordinary playsets contained only Three Brothers. All 84 runtime files were copied from the working tree and checked by SHA-256. The run used the Low preset with rendering and sound disabled. The civic-unification branch and the subscribed Workshop version were outside the playset.

The game log listed 14 DLC entries in the opening session. They were American Buildings Pack, Charters of Commerce, Dawn of Wonder, Free Trains Pack, Iberian Twilight, Melodies for the Masses, National Awakening, Region Pack 1, Songs of the Homeland, Sphere of Influence, Trade Ships Bonus Pack, Victoria 2 Remastered Soundtrack, Voice of the People and Voice of the People Preorder. The save header lists eight of these. The engine load log supplies the full list.

## Jernkontoret

The first monthly save recorded Sweden’s journal with its 1 January 1836 start date. By 1 February the one-time commission had been consumed. The project was in domestic preparation with zero inspections, Sweden owned the Svealand iron mine, and there was no publication reward.

The August 1853 autosave was still in preparation. The September save held one funded trial. On 1 January 1856 its original date and zero inspections survived a fresh-profile reload. The engine first recorded an inspection in August 1863. A separate reload of that save advanced the same counter from one to three by 1 October.

The ordinary run reached five inspections in December 1863. Sweden switched away from the condensing pump, and January 1864 recorded zero inspections. After the mine restored the pump, the March–July saves recorded one through five again. On 1 August 1864 the journal completed once. The level-five mine employed 4.7 levels of workers. The save held one publication modifier worldwide, in Swedish Svealand, expiring on 27 July 1865. By 1 August 1865 the reward and project variables were absent.

## Natural journal outcomes

| Date | Evidence from this campaign |
| --- | --- |
| 2 March 1863 and 11 January 1866 | Sweden completed Scandinavism. Nordic Monarchy later took its timeout branch. Both remained in the same country’s history. |
| 9 May 1889 | Sweden completed Glasriket and recorded the glass milestone for Snilleindustri. |
| 10 May 1894 and 10 August 1896 | Folkhemmet opened under poor laws. Snilleindustri subsequently opened when Sweden had the Rotary Valve Engine. |
| 5–7 June 1898 | Sweden founded the monetary union. Denmark’s competing journal closed through its invalidation branch two days later. The 1900 save held the resulting modifier in both countries. |
| 4 February 1901 | Sweden completed Folkhemmet and gained one national modifier. Both 1900 continuations recorded the same completion date. |
| May 1917 to May 1918 | Sweden formed Scandinavia. The save records SWE as the previous tag and dates unification prestige to 5 May 1917. The Kalmar Constitution opened on 14 May and completed on 3 May 1918. |
| 1 January 1920 | The Scandinavian save contained 14 distinct mod journal outcomes, the original Folkhemmet reward and the Glasriket milestone. The Jernkontoret variables had been cleared. |

## Controlled late-game checks

Two diagnostic copies of the 1900 save tested individual prerequisites while the ordinary campaign continued independently. Both copies used the installed DLCs. The private events set prerequisites and read back results. The mod’s original outcome conditions and reward events ran in the engine.

- **Snilleindustri.** With Electrical Generation researched, the journal stayed open when each of Motala, Glasriket, timber or iron was withheld in turn for 40 days. With all four present, it completed once on 15 July 1900 and awarded one national modifier ending 15 July 1915. A separate 1880 copy lacked the Rotary Valve Engine and the journal was inactive. Granting that technology and the four milestones opened the journal. It waited for Electrical Generation and completed when electricity was granted.
- **Folkhemmet.** With pensions active and social-security investment at three, the journal stayed open. Changing investment to four completed it on 13 March 1900 and granted one national modifier without an expiry date.
- Fresh processes reloaded both successful saves with the ordinary standalone mod. Each retained exactly one conclusion and one reward with its original dates.

## Folkhemmet threshold defect

The 1900 input had an active Folkhemmet journal, poor laws and level-three social-security investment. In a diagnostic copy, pensions were enabled and the institution was raised directly to five. The original `value = 4` condition kept the journal open at five. The April save confirmed level five with no conclusion or reward.

The correction uses `value >= 4`, the comparison used in installed Victoria 3 institution triggers. Only this comparison changed in the runtime export. With the same 1900 input, the same diagnostic scripts and all DLCs, three remained ineligible. Both four and five produced exactly one conclusion and one reward. The level-four completion retained its prior date, 13 March 1900. The direct-to-five case now completed on 28 January 1900. Reloading the original stuck 1 April 1900 save under the clean corrected mod also completed it on 2 April, at level five, with one reward.

## Checkpoint continuity

| Campaign leg | Input autosave SHA-256 prefix | Six-hour ticks | Last tick |
| --- | --- | ---: | --- |
| New Sweden to 1856 | Fresh start | 29,208 | 3 January 1856 |
| 1856 to 1880 | `996a46a717e5` | 35,048 | 3 January 1880 |
| 1880 to 1900 | `308f23ff1c97` | 29,208 | 3 January 1900 |
| 1900 to 1920, corrected Folkhemmet | `800d9e2507cb` | 29,208 | 3 January 1920 |
| 1920 to 1936, corrected Folkhemmet | `5bb802988774` | 23,360 | 1 January 1936 |

Each reload input matched its source byte for byte, preserved the original playthrough ID and retained the prior Swedish or Scandinavian journal outcomes. Each intermediate leg ran two days past the January checkpoint to allow the game to finish saving. Counting those overlaps once gives 146,000 consecutive six-hour ticks over the century.

## At the end date

Scandinavia retained 14 distinct Three Brothers conclusions, including 13 normal completions and the Nordic Monarchy timeout. Social-security investment was five under poor laws. The country retained one Folkhemmet reward, the Glasriket milestone and the monetary union. Finland remained independent. The old pump grant and its temporary bonus were both absent.

**Snilleindustri remained open with one of four milestones.** Scandinavia had Electrical Generation. Svealand’s tooling workshop was level one and Motala requires four. Norrland’s iron mine was level one and roughly 12% staffed. The iron journal needs level four and over 50% staffing there. Norrland had a fully staffed level-33 logging camp but no furniture manufactory, so Sundsvall could not open the timber-export follow-up. The controlled tests above verified the remaining milestones and the reward.

The main engine session reached 1 January 1936 and quit before finishing the January autosave. Its last complete save was 1 December 1935. A separate process loaded that exact save, replayed the final month and ran through 3 January. It wrote the 1 January end save (SHA-256 prefix `7f9aecf46ff0`). A fresh profile loaded that 1936 save and advanced it four six-hour ticks to 2 January with all 14 DLC entries and the clean corrected mod.

## Engine diagnostics

The campaign and clean reloads showed zero errors pointing to a Three Brothers script or asset. The earlier Iceland lookup and leader-ideology errors did not recur. The Folkhemmet defect produced no engine error and was identified by comparing the journal, institution and reward in saves.

The engine continued to log vanilla-script warnings, blank-key messages on save loads and 1,224 missing particle-entity messages per headless launch. The scheduled quits also produced the previously reproduced Mac shutdown mutex crash after the last tick. The [unmodded control and crash analysis](nordic_runtime_repairs_2026_11_28.md) cover the same installed build.

## Method

The AI controlled Sweden throughout the main run. The test kept monthly project observations, annual journal histories, engine error logs and a record of six-hour simulation ticks. Each main reload used an autosave from this playthrough in a fresh profile with the same mod and DLCs. No console commands or scripted probes ran in the main campaign.

A separate fresh Sweden start on the final build reached 3 March 1836. Its March autosave retained the original 1 January Jernkontoret journal in domestic preparation.

All 35 source tests passed. The static checker found zero errors and flagged 15 references to English strings supplied by the installed game. The [Nordic repair record](nordic_runtime_repairs_2026_11_28.md) documents verification of those keys.

The 168 quoted icon references, 98 event videos, 20 backgrounds and six textures in the events and common scripts resolved to files in the port or installation. This checks file availability. The headless run did not inspect rendered event windows.
