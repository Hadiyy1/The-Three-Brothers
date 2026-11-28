# Joint Schleswig-Holstein uprising

Victoria 3 1.15.2, Steam build 26763837, macOS. The baseline uses the combined Three Brothers proposal with the 14 installed DLC entries.

## Historical design

In 1848 a provisional government in Kiel claimed authority over both duchies. Its programme called for a common constitution and Schleswig’s admission to the German Confederation, of which Holstein was already a member. Danish victory restored the king’s authority and retained separate administrations. A united, independent Schleswig-Holstein pursuing federal membership represents the rebels’ alternative settlement. The event describes their federal ambition. It gives Prussia no automatic territorial award. [Aarhus University](https://cas.au.dk/en/danish-history/modules/module-6-from-absolutist-composite-state-to-nation-state-1814-1914/3-revolution-constitutional-struggles-and-mass-politics) · [Schleswig-Holstein Historical Society](https://geschichte-s-h.de/sh-von-a-bis-z/e/erhebung/).

## Reproduce the four outcomes

Start with Denmark’s two personal unions intact. Meet the inherited political reform and Nationalism conditions. Holstein’s journal opens the play, Schleswig leads it, and Holstein backs Schleswig. The current Steam build supplies the independence demand. Denmark’s primary humiliation demand keeps its victory nonterritorial. In the initial play check, the engine assigned a reduce-autonomy demand when Denmark had no explicit counterdemand.

The isolated test starts accelerated these conditions by enacting census suffrage in Denmark and granting Nationalism to the duchies. Back-down tests adjusted AI diplomatic boldness and its threshold for conceding. The wartime tests prevented prewar concessions, accelerated escalation and reduced the losing country’s war support. The engine executed the concessions, capitulations, demands and journal outcomes. Run each case as a new campaign and inspect the diplomatic play, both Danish personal-union pacts, the independent country’s tag and the provinces in the divided state. Lübeck owns a province in this state throughout.

| Native outcome | Observed settlement |
| --- | --- |
| Denmark backs down before war | One independent Schleswig-Holstein (`SHL`) owns the seven duchy provinces. |
| Schleswig backs down before war | Holstein and Schleswig keep their original territories and both Danish personal-union pacts. |
| Denmark loses after escalation | One independent Schleswig-Holstein owns the seven duchy provinces. |
| Schleswig loses after escalation | Both duchies retain their separate administrations under the Danish crown. |

The journal has no deadline. A prolonged war cannot produce a Danish victory by timeout. The existing player-controlled Schleswig takes precedence over an AI Holstein when the countries unite. The four automated scenarios use AI countries. Simultaneous human control of both duchies and rendered UI remain untested.


## Runtime results

All four final scenarios loaded one test copy of the proposal with the installed DLC set. Both concessions concluded the journal on 2 February 1836, and both wars concluded the journal on 14 March 1836. These are accelerated test dates. The war-start diagnostic found the Holstein journal active in both wars. Schleswig’s capitulation appears in its country record in the Danish-win save. The rebel-win replay logged Denmark’s capitulation. Each settlement appears once in the journal history. In each branch Lübeck kept province 19894.

The early version logged a missing Holstein scope in the separate Danish Dominance journal after the merger. The four final branch error logs contained zero errors attributed to the mod. The static checker reported zero errors and the same 15 references to game-provided English text. All 40 source tests passed in each checkout and the standalone and proposal gameplay files matched byte for byte.

Each wartime outcome was then reloaded from its 1 June save in a fresh profile with the ordinary proposal as the sole mod. Both reached 3 July with the original playthrough ID, province owners, subject relationships and exactly one conclusion dated 14 March. Neither clean reload logged an error attributed to the mod.

The Mac shutdown defect persisted. Four final processes exited with a native signal after recording the requested quit. The Danish wartime win and the clean rebel reload stopped responding after the terminal tick and completed autosave, and were closed by their individual process IDs. The subsequent crown reload verified the Danish-win save. Each process had exited before the next started.

| Run | Save date | SHA-256 prefix |
| --- | --- | --- |
| Denmark backs down | 1836.4.1 | `cba713657a29f1b7` |
| Schleswig backs down | 1836.4.1 | `b05599d7c67e3090` |
| Denmark capitulates | 1836.6.1 | `7f9438ed8712f65a` |
| Schleswig capitulates | 1836.6.1 | `327fb8c7cd6cd415` |
| Rebel victory reload | 1836.7.1 | `bad19ad4ee2a2041` |
| Crown victory reload | 1836.7.1 | `0ed9dcc418cf0a2e` |
