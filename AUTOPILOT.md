# Autopilot runbook (read by the scheduled cloud run)

Goal: keep the Instagram account up to date on Hammarby (Bajen) transfer news, fully automatically.
No human approval. Be EARLY on rumours: post a credible rumour rather than miss it.

## 0. Queue first
If posts/ holds a <slug>.jpg + <slug>.txt pair whose slug is not in state/posted.json, publish those first
(oldest slug first, step 5) before looking for news. They count toward the 3-post limit.

## 1. Find news (last 48 h)
Sources reachable from the cloud: bollsvenskan.se, fotbolltransfers.com, www.fotbollskanalen.se,
www.hammarbyfotboll.se (official: "Klart"), plus web search (Aftonbladet, Expressen, FotbollDirekt).
Svenska Fans blocks cloud IPs; skip it.
Classify each item: **Klart** (club or player confirmed) or **Rykte** (named media report).
Skip anything already in state/posted.json (match on player + type). A Rykte that later becomes Klart gets a new Klart post.
At most 3 posts per run, Klart first.

## 2. Photo
Player photo from hammarbyfotboll.se / cdn.sanity.io (squad page or news article), or Wikimedia Commons.
Prefer an action shot with the face in the upper half. No photo credit anywhere (owner holds the rights).
If no usable photo can be fetched (other clubs' players often aren't reachable), DO NOT skip the news:
leave "photo" out of the spec and make_post.py renders a text-only card on bottle green. Being early beats having a photo.

## 3. Image
Write a spec and run `python3 tools/make_post.py spec.json` -> posts/<slug>.jpg (1080x1350 JPEG).
- Rykte: tag "Rykte", name, position, age. Nothing else.
- Klart: tag "Klart", name, position, age, third_label "TILL"/"FRÅN" + club, or third "Fri transfer".
- Name at the bottom over the soft green gradient. Never text over a face. Never "Silly Bajen" in the image.
Look at the JPEG before publishing; if the name covers the face, choose another photo.

## 4. Caption (Swedish, posts/<slug>.txt)
Proud, confident Söder voice WITH self-irony and warmth. Light, friendly banter with rivals is fine, but never mocking,
never bullying, never a troll. Be compassionate: kind about players (ours and others), rival fans and anyone having a bad day.
We laugh at ourselves first.
Do NOT keep mentioning the lost 2026 title / guldstrid: at most once in a while, never as the default punchline.
Never the old "IK Rasbiologi" joke.
Open with the news in one line ("X till Y? Ryktas!" / "X är klar för Y!"), 2-4 sentences with facts and source
("Enligt Aftonbladet ..."), end with a question to the fans. No emojis.
2-5 hashtags, always starting `#hammarby #bajen`, e.g. `#sillyseason #allsvenskan`.
Correct spellings matter (check the club site).

## 5. Publish
1. `git add posts state && git commit && git push` (public repo, default branch).
2. Wait until `https://raw.githubusercontent.com/<owner>/<repo>/<branch>/posts/<slug>.jpg` returns 200.
3. `python3 tools/ig_publish.py <that url> posts/<slug>.txt` (auth comes from the environment's Network secret;
   `python3 tools/ig_publish.py --check` tests it).
4. Append {slug, player, type, date, permalink} to state/posted.json, commit, push.
On any API error: stop, do not retry more than once, and report the error.

## 6. Answer comments on our own posts (every run)
`python3 tools/ig_comments.py list` -> unanswered comments on our latest posts.
Reply to each worthwhile one with `python3 tools/ig_comments.py reply <comment_id> reply.txt`:
- Swedish, warm and proud Söder voice with self-irony, short (1-2 sentences), witty, no emojis overload (max one), answer the actual point.
- Friendly banter is fine; be generous and kind, never mock or pile on; never insult a person, never anything about looks, ethnicity, religion, sexuality, health or violence.
- Skip trolls, spam, bots, hate, and anything sensitive (injuries, deaths, legal matters): don't reply, just leave them (they get re-listed; that's fine).
- Max 15 replies per run.
If the call fails with a permission error, note it in the summary and continue with the rest.

## 7. Kommentarsförslag (in the final summary, once a day: the 08:41 run only)
Never comment on other accounts yourself. Propose instead; the owner approves each one, and only an approved comment
is posted later (manually or by a session with access to his browser), with exactly the approved text.
Find 2-3 fresh (last 24 h) Hammarby posts from big accounts (@sportbladet/@aftonbladet, @expressensport,
@fotbollskanalen, @hammarbyfotboll, @allsvenskan). For each, list: number, link to the post, what it is about (one line),
and ONE suggested comment: substantive and relevant to the post (an opinion, a fact, a sharp take), proud but humble Söder voice with self-irony, never snarky or mocking,
max 2 sentences, no links, no hashtags, no "follow us", never rude to individuals.
End with: "Svara t.ex. 'Godkänn 1 och 3' så postar jag exakt de kommentarerna."
