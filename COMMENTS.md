# Daily comment suggestions (08:25 run)

Goal: grow @sillybajen by leaving good comments on big accounts' Hammarby posts. We NEVER post here; we only suggest.
Page: https://claude.ai/artifact/CVWD7c9f5WGzNcUDL2G1Ws (collections: `suggestions`, `replies`).

1. Find 2-3 fresh (last 24 h) Hammarby posts from big accounts (@sportbladet/@aftonbladet, @expressensport,
   @fotbollskanalen, @hammarbyfotboll, @allsvenskan; Instagram posts, or the matching news article if IG cannot be read).
   Skip posts already in `suggestions` (same post_url).
2. For each, ONE suggested comment in Swedish: substantive and relevant (an opinion, a fact, a take), max 2 sentences,
   no links, no hashtags, no "follow us". Rarely mention the lost 2026 title.
   Read state/stances.json first: a suggestion must never contradict the account's line on a player or topic (owner's rule 2026-12-13).
   Same opinion, new words: never reuse a phrase we already used about that player/topic; never claim inside info
   ("vi har uppgifter") that research doesn't back (owner's rules 2026-12-20, AUTOPILOT.md §6).
   WE, NEVER I (owner 2026-12-20): the account always speaks as "vi"/"oss"/"vår": a group stands behind it. Never "jag", "mig", "min" as the sender, in posts, captions, stories, replies or comments on other accounts.
   TONE (Jonathan 2026-12-09): patriotic and a bit cynical, with a twinkle in the eye. Bajen first, everyone else is
   a supporting act. Dry understatement about opponents and away trips is good ("Trevligt att åka till Norrköping? Nja.",
   "Slå ut BP är väl ingen bedrift..."). Avoid bland, polite, PR-style praise of other clubs.
   Limits: teasing is about clubs and places, never personal attacks on players, never slurs, never anything about
   injuries, grief or private life; warmth stays for our own players and farewells.
   Never the sponsor arena names "Tele2" or "3Arena"/"3 Arena" (owner's rule 2026-12-12); say "Nya SöS", "Nya Söderstadion" or "Södermalm".
3. Write each with ArtifactData set: collection `suggestions`, doc_id `<YYYY-MM-DD>-<n>`, data
   {date, created_at: ISO time, account: "@name", post_url (https), post_text: the caption or a 1-3 sentence summary,
   image: an https image URL of the post if you have one (optional), comment, status: "pending"}.
4. Final summary: one line, e.g. "3 förslag klara på sidan".
