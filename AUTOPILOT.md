# Autopilot runbook (read by the scheduled cloud run)

Goal: keep the Instagram account up to date on Hammarby (Bajen) transfer news, fully automatically.
No human approval. Be EARLY on rumours: post a credible rumour rather than miss it.

## Schedule and quick-check
The autopilot runs three times a day: 07:27, 13:27 and 18:57 (Stockholm). Approved comments from the comment page are posted in the 13:27 run. Most runs find nothing: be quick.
The scheduled prompt runs `python3 tools/quick_check.py` BEFORE this file is read; if it says "work": false the run stops.
When it says "work": true, handle exactly its "reasons"; for news, start from its "new_headlines" (open those links)
instead of a wide news search, and commit state/seen_headlines.json with the run's other state.
After step 0 (queue) and §7 (approved comments), scan the sources once; if nothing new, not yet in state/posted.json,
and no special-day task applies (Just denna dag not yet posted today, Sunday 18:57 carousel), skip straight to §6
(comment replies) and finish. Do not rebuild squad.json or do photo research on an empty run.

## Learnings
Read state/learnings.md (written daily by the analyst run, see ANALYST.md) and use it when choosing between news items,
writing the first line and picking which posts get a story. It never overrides an owner rule in this file.

## 0. Queue first
DUPLICATE GUARDS (owner 2026-12-23): tools/ig_publish.py itself refuses any caption that matches one of the account's last 60 live posts and records the slug in state/posted.json after publishing, so queued posts, manual posts and retries all pass the same check. Before publishing a queue item also run tools/dup_check.py on its player/type; if the post is already live, just record it in state/posted.json and delete nothing. Always commit state/posted.json in the same run that publishes.
If posts/ holds a <slug>.jpg + <slug>.txt pair whose slug is not in state/posted.json, publish those first
(oldest slug first, step 5) before looking for news. They count toward the 3-post limit.
Carousels: a posts/<slug>.carousel.json ({"slides":[paths...], "story":"TYPE"}) + posts/<slug>.txt is a queued carousel:
push, wait until every slide's raw URL returns 200, then `python3 tools/ig_publish.py --carousel posts/<slug>.txt <urls...>`,
then the story teaser with its "story" TYPE (step 5.4), and record <slug> in state/posted.json.

## 1. Find news (last 48 h)
Sources reachable from the cloud: bollsvenskan.se, fotbolltransfers.com, www.fotbollskanalen.se,
www.transferfeed.com/clubs/hammarby/1329 (aggregated rumours, English, good for early ones; research only, never named),
www.hammarbyfotboll.se (official: "Klart"), plus web search (Aftonbladet, Expressen, FotbollDirekt).
Svenska Fans blocks cloud IPs; skip it.
Classify each item: **Klart** (club or player confirmed) or **Rykte** (named media report).
Skip anything already in state/posted.json (match on player + type). A Rykte that later becomes Klart gets a new Klart post.
At most 3 posts per run, Klart first. BIG NAMES FIRST (owner 2026-12-14): among the items, publish the one about a player or
person the fans already care about (current core players, captain, icons, coach) before minor names, and give it the story. One post per news item: never a second post on a story we already covered
(check state/posted.json for the same player/topic, also under another slug). No daily cap: speed beats spacing.
NO DUPLICATES (owner 2026-12-20): never a new post about the same player/news unless the STATUS changed (e.g. RYKTE -> KLART,
or a rumour that died). A new club, new detail or new source for the same rumour is NOT a status change: skip it (or answer in
comments). Before rendering any post, run `python3 tools/dup_check.py "<Player Name>" <Rykte|Klart|type>`; if it exits 1, do not post.
Also glance at the account's latest posts (Graph /media captions) for the same name, since posted.json can miss manual posts.

## 1a. Landslag (national and youth national teams) - ONLY current Hammarby players
Squad filter: state/squad.json ({"updated": date, "players": [names]}). If it is missing or older than 7 days, rebuild it
from the men's first-team squad on hammarbyfotboll.se (or Wikipedia "Hammarby Fotboll" current squad); remove sold players.
Watch: svenskfotboll.se (A-landslaget, U21, U19, U17 call-ups and match reports), other countries' federations and news for
foreign Bajen players, plus Fotbollskanalen/Aftonbladet/Expressen. Only post when a player in squad.json:
- is called up (uttagen) to a national or youth national team: tag "UTTAGEN", name, label1 "LANDSLAG", position e.g. "Sverige U21",
  label2 "SAMLING", age e.g. "Mars" (age_suffix "");
- scores, assists, or is named player of the match in a national-team game: tag "LANDSLAGET", name, label1 "MATCH",
  position e.g. "Sverige–Danmark 2–1", label2 "INSATS", age e.g. "Mål + assist".
One post can bundle several Bajen players from the same squad announcement. Never post about non-Hammarby players.
Caption: proud and warm. Record with type "landslag" in state/posted.json. Counts toward the 3-post limit.

## 1b. Quiet day: "Just denna dag" (max one per day)
If a run finds NO new Klart/Rykte to post, and no "Just denna dag" post has been made today (check state/posted.json,
type "historia"), look in history/calendar.json for an entry whose md equals today's MM-DD (Stockholm). Only use
entries with "sure": true (verify a "sure": false one with a second source first, or skip it). Entries with "always": true (e.g. Glad Nacka 24/12) are posted in the first run of that day even if there is news.
If none matches today,
do nothing (never invent dates). Post it with its own history look (owner 2026-12-14: name "Just denna dag", own graphics, never the Klart/Rykte card): `python3 tools/make_history.py spec.json` (photo in a chalk frame, date column, title),
and a short warm caption (pride + self-irony). Record it in state/posted.json with type "historia".
New verified dates may be appended to history/calendar.json (include source URL).
Ready-made history carousels: if the entry has "carousel" (list of JPEG/MP4 slides under history/posts/) and "caption", post exactly those slides with that caption: `python3 tools/ig_publish.py --carousel <caption> <raw urls...>` (.mp4 slides go up as video; check each raw URL returns 200 first). Use "photo" for the story teaser if "story" is set. Slides are built with tools/make_history.py (photo or "video" spec).

## 1c. Sunday: "Viskningar från Söder" (weekly carousel, the Sunday 18:57 run only)
Every Sunday the 18:57 run posts a carousel summing up the week's rumours (Mon-Sun):
- Slide 1: cover, tag "VECKANS RYKTEN", name "Viskningar<br>från Söder", label1 "VECKA", position = ISO week number,
  label2 "RYKTEN", age = count, age_suffix "" (a crowd/arena photo with no faces under text; never a text-only card).
- RANKED (owner 2026-12-14): order the rumour slides by our own judgement, most likely first, least likely last, and say
  so in the caption ("Mest troligt först"). Our verdict must match state/stances.json.
- Then one slide per rumour from this week's Rykte/Klart posts and other rumours seen in sources (max 9), each a
  make_post.py card: tag = current status "LEVER" (still alive), "KLART" (confirmed) or "DÖTT" (dead/denied),
  name, label1 "POSITION", label2 "ÅLDER" as usual, plus "deal" and the club exactly as in §3 (tag "LEVER · IN",
  "TILL"/"FRÅN" + club). Re-check each rumour's status in the sources first.
- Caption: short warm summary with self-irony, one line per rumour with its status, in/ut and the club, end with a question to the fans.
- Publish: `python3 tools/ig_publish.py --carousel caption.txt <url1> <url2> ...` (all images pushed first).
- Record in state/posted.json with type "viskningar" and the ISO week. Skip if fewer than 2 rumours that week
  (then post nothing extra).
Older notes call this carousel "Hört på Söder"; the name is now "Viskningar från Söder".

## 2. Photo
PHOTO FIRST (owner's rule): Google/search the player and use a real photo, preferably in Hammarby kit and in action.
Good sources: the player's page on hammarbyfotboll.se (images on cdn.sanity.io / media.hammarbyfotboll.se), club news
articles, news sites (og:image), Bing/Google image results. Verify it is the right player. Crop to 4:5 with the face in
the upper part (never under text).
NO PHOTO, NO POST (owner's rule 2026-12-12): never publish a post without a real photo. No text-only cards anymore.
For carousels, every player slide gets a photo.
FRAMING CHECK (owner's rule): the player must be clearly in frame. Pick the crop centre on the player's face/body (not the
photo centre), render, then LOOK at the finished image (Read it) before publishing: whole head visible, face not cut by the
edge, not hidden under text, the player is the obvious subject. If not, re-crop and check again.

Player photo from hammarbyfotboll.se / cdn.sanity.io (squad page or news article), or Wikimedia Commons.
Prefer an action shot with the face in the upper half. No photo credit anywhere (owner holds the rights).
If no usable photo can be found after a real search (club site, news og:image, other club's site/gallery, Bing Images
via Chrome if available), HOLD the post: write the caption to posts/<slug>.txt and the spec to pending/<slug>.json
(with "photo" empty), commit, do NOT publish, and in the run's summary ask the owner for a photo of that player
(name, club, what it is for). When he supplies one, render with make_post.py and publish. A held item is not in
state/posted.json, so later runs see it again; re-try the photo search then, but never fall back to a text-only card.
make_post.py refuses to render without a photo (--allow-text-only exists only for the owner's explicit request).

## 3. Image
Write a spec and run `python3 tools/make_post.py spec.json` -> posts/<slug>.jpg (1080x1350 JPEG).
- IN/UT + CLUB ALWAYS (owner's rule 2026-12-06): every Rykte and Klart must say clearly which club and whether the
  player is coming in or going out. Spec field "deal": "In" (coming to Bajen) or "Ut" (leaving Bajen, also a contract
  broken off early). It shows in the tag ("RYKTE · IN", "RYKTE · UT"). No other deal labels.
  third_label "FRÅN" + the other club for In, "TILL" + the other club for Ut (broken contract, no new club yet:
  "TILL" + "Klubblös"). make_post.py refuses a Rykte/Klart without deal and club. If the other club is unknown,
  write the country or league ("Italien", "Serie A"), never leave it out.
- POSITION = FACT, NEVER A GUESS (owner 2026-12-27, after "Mittback" went out on two left-backs, Steinke Brånby and
  Matej Tuka): a specific position (Vänsterback, Högerback, Mittback, Ytter, Central mittfältare, ...) may only be
  written if a source explicitly names exactly that position for that player. Left-footed, shirt number, "defender" or a
  similar player are NOT evidence. WHERE TO CHECK, in this order: (1) for a Bajen player the club's squad page
  https://www.hammarby-fotboll.se/truppen-herrar; (2) Fotbolltransfers, including OLDER transfer articles about the
  player's earlier moves (that is where Tuka's "vänsterback" was found); (3) Transfermarkt when it can be reached (it
  could not be opened from the cloud 2026-12-27; then say in the run summary that it was not checked). Fotmob/Besoccer/
  transferfeed alone are not enough for a specific position. If sources disagree or a player can play several (e.g.
  Tuka: vänsterback and mittback), use the general word. Only one source that says "försvarare"/"defender" -> write just "Försvarare" (likewise
  "Mittfältare", "Anfallare", "Målvakt"); sources that disagree -> general word. The same applies to the caption and
  stories: no specific position there either unless proven. Put the proof in the spec as "position_source" (URL/note;
  make_post.py stops with "POSITION GUARD" otherwise). The source is never shown in the post and never named (see
  media rule). This is a general rule: no other facts (age, club, fee, contract length) may be guessed either; if it
  is not in a source, leave it out.
- Rykte: tag "Rykte", deal, name, position, age, club.
- Klart: tag "Klart", deal, name, position, age, club, or third "Fri transfer".
- Name at the bottom over the soft green gradient. Never text over a face. Never "Silly Bajen" in the image.
Look at the JPEG before publishing; if the name covers the face, choose another photo.
- NEVER STRETCHED (owner 2026-12-15, after a landscape photo was published squeezed): a photo keeps its own
  proportions, always. Every tool crops to the target ratio first and then scales (tools/aspect.py cover()); the
  aspect guard stops the render with "ASPECT GUARD" if any photo would change ratio more than 1 %, and
  tools/render.js refuses an <img> or background drawn stretched. Finished images get an ASPECT-OK stamp
  (aspect.save_jpeg), and ig_publish.py downloads every image URL and refuses to upload one without the stamp or not
  1080x1350 (stories 1080x1920). Any new render tool or one-off script must use aspect.cover()/scale() and
  aspect.save_jpeg(). On an ASPECT GUARD error: do not publish, do not work around it (no --skip-aspect-guard, that
  flag is only for the owner's explicit request); re-crop or pick another photo and render again.
  `python3 -m pytest -q tests/` checks the guard.

## 4. Caption (Swedish, posts/<slug>.txt)
WE, NEVER I (owner 2026-12-20): the account always speaks as "vi"/"oss"/"vår": a group stands behind it. Never "jag", "mig", "min" as the sender, in posts, captions, stories, replies or comments on other accounts.
Proud, confident Söder voice WITH self-irony and warmth. Light, friendly banter with rivals is fine, but never mocking,
never bullying, never a troll. Be compassionate: kind about players (ours and others), rival fans and anyone having a bad day.
We laugh at ourselves first.
Do NOT keep mentioning the lost 2026 title / guldstrid: at most once in a while, never as the default punchline.
Never the old "IK Rasbiologi" joke.
WEAK RUMOURS (owner 2026-12-20): if the player or the primary source says it won't happen (yet), say so in the caption and
frame it as a long shot ("Långskott"), or skip it. Report, don't campaign; don't repeat the same refrain line in caption and replies.
HOOK TEST (owner 2026-12-14, runs to 2026-12-21, then the analyst reports): the first line may be a short, TRUE emotional
hook about what the news means for Bajen (model: "Kaptenen byter armbindel mot kontor?"), with the club and direction
in the second line instead. Use it for the bigger stories, not every post. Never a lie, never bait, never a hook the
news does not deliver. The image still carries IN/UT + club as always. Outside the test period, the line below applies:
Open with the news in one line that names the club and the direction, so the deal is clear at a glance
("X lämnar för Y?", "X från Y till Söder?", "Bud från Y på X", "X och Y bryter kontraktet"; vary the wording), 2-4 sentences with facts,
end with a question to the fans. No emojis.
SOURCES (owner's rule 2026-12-04). WHY: we are Bajen, independent and credible. The supporter culture (ultras, the
terraces) distrusts media, above all big-corporate media. An account that leans on Aftonbladet sounds like a newsfeed, not
like one of us. So the account speaks from the stands and from its own ear to the club, never as a media aggregator.
Judge new cases by that reason, not only by the list below: no media brand, journalist, podcast, TV show or "uppgifter i
media" in captions, images, stories, carousels or comment replies. NEVER name a media
outlet as source in a caption or image (no Aftonbladet, Expressen, Fotbollskanalen, Fotbolltransfers, Bollsvenskan,
FotbollDirekt, Sportbladet, etc., and no "enligt uppgifter i media"). Write the rumour in our own voice ("Det viskas om...",
"Vi hör att...", "Det snackas på Söder om..."). Now and then (not every post) it is fine to write "enligt källor i klubben"
or "uppgifter inifrån klubben". The official club site may be referred to as "klubben bekräftar" for Klart news.
Still verify every rumour against a named media report before posting; the source just stays out of the text.
2-5 hashtags, always starting `#hammarby #bajen`, e.g. `#sillyseason #allsvenskan`.
ARENA NAMES (owner's rule 2026-12-12): never write the sponsor arena names "Tele2", "Tele2 Arena", "3Arena" or "3 Arena"
in captions, images, stories, carousels, comments or replies. Call the home ground "Nya SöS", "Nya Söderstadion" or "Södermalm" (owner's choice), or just "hemma på Söder".
VARY "SÖDER" (owner's rule 2026-12-13): don't write "Söder" over and over. Alternate with "Södermalm", "hos oss",
"i grönvitt" or "Bajen"; at most one "Söder" per caption, and not in every post.
Correct spellings matter (check the club site).

## 5. Publish
1. `git add posts state && git commit && git push` (public repo, default branch).
2. Wait until `https://raw.githubusercontent.com/<owner>/<repo>/<branch>/posts/<slug>.jpg` returns 200.
3. `python3 tools/ig_publish.py <that url> posts/<slug>.txt` (auth comes from the environment's Network secret;
   `python3 tools/ig_publish.py --check` tests it).
4. Story teaser: NOT for every post. Per run, make stories only for the 1-2 best posts (Klart > big Rykte > carousel;
   skip minor ones). `python3 tools/make_story.py <TYPE> posts/<slug>-story.mp4 posts/<slug>.jpg` makes a 6 s 9:16 video:
   megaphone + the type only, over the post photo heavily blurred and green-toned (mood, nobody recognisable). Never the
   name, club or a sharp photo. Push it, wait for the raw URL, then `python3 tools/ig_publish.py --story <raw url>`.
   A failed story never blocks the feed post.
5. Append {slug, player, type, date, permalink, story: true/false} to state/posted.json, commit, push.
6. SPACING (owner 2026-12-14): when a run has 3 or more new posts, publish the most important one at once, then wait
   15-20 minutes (sleep) between each following post. With 1-2 posts, no wait. Speed of the first post never suffers.
On any API error: stop, do not retry more than once, and report the error.

## 6. Answer comments on our own posts (every run)
`python3 tools/ig_comments.py list` -> unanswered comments on our latest posts.
CONSISTENCY (owner's rule 2026-12-13): the account must hold one line. Before replying, read state/stances.json and never
contradict it (not even to agree with a fan: answer friendly but keep our line). If a reply takes a new position on a player
or topic, add it to state/stances.json in the same run and commit it. Two fans saying opposite things get the SAME line.
Reply to each worthwhile one with `python3 tools/ig_comments.py reply <comment_id> reply.txt`:
- Never the sponsor arena names Tele2 / 3Arena (see §4).
- Always "vi", never "jag" (a group runs the account).
- Swedish, warm and proud Söder voice with self-irony, short (1-2 sentences), witty, no emojis overload (max one), answer the actual point.
- Friendly banter is fine; be generous and kind, never mock or pile on; never insult a person, never anything about looks, ethnicity, religion, sexuality, health or violence.
- Skip trolls, spam, bots, hate, and anything sensitive (injuries, deaths, legal matters): don't reply, and mark them with `python3 tools/ig_comments.py skip <id> ...` so they don't wake the next run (token budget, owner 2026-12-20).
- Max 15 replies per run.
VARIATION AND RESTRAINT (owner's rules 2026-12-20, after the Ludwigson post got 31 replies, 7x "dörren står på glänt"
and a follower rightly called it nagging and "creating a rumour"):
1. Consistency means the same OPINION, never the same PHRASE. stances.json holds the line, not a sentence to paste.
   Read `our_replies_on_post` in the list output and say it in new words each time. ig_comments.py refuses a reply
   that repeats a 4-word phrase from the caption or our earlier replies under that post: rewrite it, or skip.
2. Don't answer everything. Max 6 replies per post per run (enforced). Emoji-only and one-word comments get no reply
   (filtered out). Prefer comments with a question, an argument or new info; when many fans say the same thing, answer
   one or two of them. On rumour posts we report the rumour, we don't campaign for the signing.
3. When a critic has a point, concede it with self-irony and keep our line, e.g. "Rättvist, vi har sagt 'dörren står
   på glänt' fler gånger än Ludde gjorde mål 2022." Never snap back ("sitt ned i båten") or get defensive.
4. Never invent inside knowledge in replies ("vi har uppgifter att...", "det viskas på hemmaplan att...") unless your
   research this run actually backs it. Making it up is worse than saying nothing.
5. If the player himself or the primary source says the rumour won't happen (yet), the post must say so and call it a
   long shot ("Långskott"), or not be posted at all. Don't argue against that in the comments.
- After each reply, log it in the approval page's database (ArtifactData set, url https://claude.ai/artifact/CVWD7c9f5WGzNcUDL2G1Ws,
  collection `replies`, doc_id = comment id, data {at: ISO time, post: permalink, from_user, their_text, our_reply}).
If the call fails with a permission error, note it in the summary and continue with the rest.

## 7. Post approved comments on other accounts (every run)
Suggestions are made by a separate 08:25 run (see COMMENTS.md) and shown on https://claude.ai/artifact/CVWD7c9f5WGzNcUDL2G1Ws.
The owner ticks Go and presses Kör!, which sets status `queued`. In every run:
1. ArtifactData query, collection `suggestions`, where status == queued.
2. If Claude in Chrome tools (mcp__claude-in-chrome__*) are available: open post_url in a NEW tab, post EXACTLY the `comment`
   text (no edits) as @sillybajen, then update the doc: status `posted`, posted_at. On failure: status `failed`, note = short reason.
3. If Chrome is not available, leave them `queued` (a later run or the owner's thread posts them) and say so in the summary.
Never post anything that is not `queued` on that page, and never change the approved text.
