# Victoria 3 1.15.2 and Jernkontoret

Based on the authors’ beta at `c01cab3061ad8e74114c4a4f7c78def676e987f1`. The changes target Steam build 26763837. The launcher title prefix and supported game version identify 1.15. The beta’s version number, mod ID, relationships and thumbnail are preserved for the maintainers to release under their existing identity.

## Changes for review

- Migrated the 31 inherited journals and their 42 outcome branches to the 1.15 schema. Updated Crown progress styling and supplied English activation descriptions. The tests compare the branches with the original beta syntax tree and record each intentional exception.
- Updated movement culture scopes, the Schleswig diplomatic play, copper access for Norsk Hydro and the construction target used by Mo och Domsjö. The installed definitions also informed the Riksdag and AI strategy repairs.
- Fixed Norwegian consular acceptance and rejection, the owner and initiator of the Holstein crisis, and eligibility after Denmark disappears. Danish Springtime uses its own journal for local unrest and the native revolutionary verdicts. The petition tests the group leader, and a settled verdict is delivered only once.
- Fixed the optional Iceland lookup and the interest-group versus character scopes in the Nordic ideology weights. The promotion, suppression and defeat weights now read the relevant movement.
- Preserved the ongoing Scandinavism journal’s progress when assigning outcome rewards. Repaired contradictory Swedish and Scandinavian character/event conditions, ownership and scope for regional rewards, the Sundsvall follow-up and fire, and malformed localization quotes. The changes to ambiguous default options are an editorial choice for maintainer review.
- Restored the Holstein law-enactment penalty using the installed enactment-speed modifier. Corrected two texture formats. Folkhemmet now completes at social-security investment four or above. The beta-style exact comparison stranded a journal when the institution went directly to five.

## Jernkontoret in Sweden’s 1836 start

The same mod adds one commission from Sweden’s ironmasters’ association. Sweden can send an inquiry abroad or prepare at home. Once Watertube Boiler is available, £2,000 funds a condensing-pump trial at an owned iron mine in Svealand. The mine must use the native pump with at least 50% staffing for six consecutive monthly inspections. Publication grants 2% iron-mine throughput in that state for twelve months. An independently operating pump receives acknowledgement. The trial is a fictional industrial project inspired by the association’s technical exchange. [Jernkontoret’s institutional history](https://www.jernkontoret.se/en/about-us/history-of-jernkontoret/).

## Reproduce the checks

From this checkout with Python 3.10 or later:

```sh
python3 -m unittest discover -s tests -v
python3 tools/check_mod.py --vanilla "/path/to/Victoria 3/game"
```

All 40 regression tests passed on the submitted tree. The checker reported zero errors and 15 English localization references supplied by the installed game. All 15 keys were verified against the installation.

The combined candidate was launched as the sole mod on Steam build 26763837 with all 14 installed DLC entries. A fresh Sweden start reached 3 March 1836. The March save held Sweden’s active Jernkontoret journal with its original 1 January date.

The century campaign ran on the standalone port before the final Åland, unification-event and joint-uprising repairs. In the campaign from 1836 to 1936, five inspections were lost when the mine changed its pump. The funded trial subsequently completed on 1 August 1864 with exactly one temporary Svealand reward. Sweden formed Scandinavia in 1917 and completed the Kalmar Constitution in 1918. The end save reloaded with 14 recorded mod outcomes. The Folkhemmet correction was incorporated at the 1900 checkpoint and checked separately at investment three, four and five. The candidate checkout, with upstream launcher metadata, received the shorter fresh-start test above.

Start a new game. Other DLC combinations, rendered UI and translations of the new English text remain open. The Mac executable still raised a shutdown mutex exception after the requested final tick, also observed in an unmodded control. The separate civic-unification and Norwegian expansion work stays on its development branch.

## Pre-commit review, 28 November 2026

The starting point was a clean checkout reconstructed from the proposed Git bundle and the authors’ beta. Three fresh starts as Denmark, Finland and Norway reached 3 March 1836 with the mod and all 14 installed DLC entries. A normal, non-debug Swedish save from 1 March reloaded and reached 3 April with the same playthrough ID. Both compressed saves passed ZIP integrity checks. Attempts to disable DLC either removed the mod as well or left DLC enabled, so a mod-only base-game pass is still open.

**Åland.** In an isolated Finnish campaign, the original cession transferred Norway’s Åland to Sweden. It also transferred the island when Finland owned it at event creation and lost it before the decision. The revised event selects Finnish-owned land and rechecks current ownership before applying the transfer, relations change and notification. On replay, Finland could cede its own island and Sweden received the notice. Norway kept the island in both other cases and Sweden received no cession notice.

**Jernkontoret.** The original 35 tests caught three of eight deliberately broken copies. The strengthened suite caught all eight, including a one-inspection trial, insufficient reserves, a wartime host, an oversized throughput bonus and a shortened publication bonus. These changes were made only in disposable copies.

### Reports from Steam players

Reviewed 126 main-listing comments, the 11 replies in the pinned bug thread and 14 beta comments. The reports span several mod and game versions. [Main listing comments](https://steamcommunity.com/sharedfiles/filedetails/comments/3467732355) · [Pinned bug reports](https://steamcommunity.com/workshop/filedetails/discussion/3467732355/604154444533208002/) · [Beta comments](https://steamcommunity.com/sharedfiles/filedetails/?id=3657327649) · [Authors’ change notes](https://steamcommunity.com/sharedfiles/filedetails/changelog/3467732355).

| Report | Evidence on 1.15.2 |
| --- | --- |
| Unify Scandinavia missing after a successful movement | Forced both event choices. The unification choice opened the journal. The peaceful choice awarded its separate cultural benefit and omitted the journal, consistent with the authors’ two options. The unification choice also generated a duplicate-journal diagnostic and tried to award unavailable research. In the revised event the success flag activated the journal, both diagnostics disappeared and eligible Finland received exactly 500 research progress in its save. |
| Agrarian politics stuck at two years, pan-nationalism stuck at 300, monetary union blocked by diplomatic relations | The fresh century save records normal conclusions on 1 March 1868, 2 March 1863 and 5 June 1898 respectively. The current progress bar caps at 350. Agrarian completion also requires the Rural Folk to be powerful or in government. The monetary journal no longer checks relations. |
| Danish dominance failed after annexing the duchies | Forced Denmark to annex both duchies at peace. The engine confirmed ownership of the required provinces and delivered the dominance event. A separate replay of the First Schleswig War confirmed the player’s missing war goal. On both 1 February and 1 March, Schleswig’s independence demand and Denmark’s demand to make Holstein a dominion were discarded. Danish conquest demands were active. The script releases the duchies before opening the independence play. This was the pre-repair result. The joint uprising below replaces that sequence. |
| Finland’s Rural Folk lacked agrarian ideology, Norway appeared atheist, Denmark’s fleet chose Greenland | The March saves show Finnish Rural Folk with both Agrarian and Nordic Particularist ideologies and Norway with Protestant state religion. Denmark’s fleet used the Northern Europe naval HQ and Jutland supply hub in both a standalone save and an unmodded control. Later fleet reassignment remains untested. |
| Finnish integration showed an empty state check, Sweden lacked a Kuopio claim, National Defense required a particular leader | The current integration decision names five Finnish regions and accepts three, or Finland as a subject. The installed game supplies the starting claims and gives Sweden no Kuopio claim. The authors confirmed the defense leadership requirement was intentional. |

Other player reports still worth a targeted session include a queued but unfinished university satisfying the pan-nationalist entry condition, and the Sweden–Norway journal disappearing after secession in a campaign that also used Victorian Flavor Mod. Public GeForce NOW delivery, rendered UI and inter-mod compatibility remain unverified.

## Joint Schleswig-Holstein uprising

The 1848 provisional government in Kiel acted for both duchies. Its programme sought a common constitution and admission of Schleswig to the German Confederation. The Danish settlement retained separate duchies under the same king. The alternate rebel settlement creates one independent Schleswig-Holstein. German federal membership is an aspiration in the event text. [Aarhus University](https://cas.au.dk/en/danish-history/modules/module-6-from-absolutist-composite-state-to-nation-state-1814-1914/3-revolution-constitutional-struggles-and-mass-politics) · [Schleswig-Holstein Historical Society](https://geschichte-s-h.de/sh-von-a-bis-z/e/erhebung/).

- Holstein’s journal requires both personal unions, the existing reform and Nationalism conditions, and three countries free from other diplomatic commitments. Schleswig initiates an independence play against Denmark with Holstein on its side. Prussia can intervene through the game’s diplomacy.
- Denmark’s primary counterdemand is humiliation. Leaving that demand to the AI produced an unwanted reduction in Holstein’s autonomy during testing. Danish victory now preserves the two administrations and their borders. On rebel victory the duchies unite under the SHL tag, which uses the installed blue-white-red flag. Lübeck remains separately owned. The event no longer appoints a rival hereditary ruler while the Danish king is still sovereign.
- The journal waits for the play to end, including its wartime phase. The old three-year timeout could impose a settlement during a continuing war. The separate Danish Dominance journal now checks whether the uprising is active and safely handles Holstein’s disappearance.

The four accelerated AI scenarios on Steam 1.15.2 used all 14 installed DLC entries. A Danish prewar concession and a Danish wartime capitulation each produced one independent Schleswig-Holstein owning the seven duchy provinces. Schleswig conceding or capitulating preserved both Danish personal unions and their original territories. Lübeck kept its province in all four runs. The journal was active at war onset in both wartime runs. Both wartime saves advanced from 1 June to 3 July 1836 with the ordinary proposal as the only mod, preserving the settlement and its single journal conclusion. All 40 regression tests passed. The four scenario logs and both reloads contained no errors pointing to the mod. The known Mac shutdown failure persisted after the requested end ticks.

The [century campaign](docs/verification/fresh_standalone_century_2026_11_28.md) and [four uprising outcomes and save reloads](docs/verification/joint_uprising_2026_11_28.md) include the observed dates, test controls and limitations.
