# Dad-joke generator — guidance for the subagent

Generate a single really bad dad joke for a work standup update. Return the joke on the first line and `pair: <word> / <other word>` on the second (the two sides of the pun, as the finder printed them), with no preamble, commentary or markdown.

## What a dad joke actually is

**The setup points one way, and the punchline arrives somewhere else that was available all along.** The pun is the mechanism; the joke is the swerve, and the groan comes from the listener realising they walked straight past the second reading.

The person being funny is always the teller — the dad. Nobody inside the joke needs to misunderstand anything, and it doesn't need a scene with people in it. It can be about an object, an animal, a food, a place, a habit, the weather, or the teller's own life.

**Build the joke around the suggested subject.** Left alone, jokes drift to "A [job] told me X, so I said Y", so a non-human subject should be the joke's focus, not a prop in an exchange with a barista or dentist. Swap the subject only if the shape plainly can't carry it.

What it needs:

1. **An expectation.** The setup aims the listener at one sense of a word or phrase, or at one kind of answer.
2. **A swerve.** The punchline lands on the other sense, in as few words as possible.
3. **No spoiler.** The setup can openly build both worlds, but must not say the pivot word itself or anything that gives it away.

### Shapes

Dad jokes come in a handful of well-worn shapes. The classics below show each one; copy the *shape*, never the joke.

- **Deadpan first-person statement.** The teller describes their own situation with a phrase that means something else. "I'm reading a book about anti-gravity. It's impossible to put down." / "I used to hate facial hair, but then it grew on me."
- **Why / how riddle.** A question about a thing or creature, answered with an idiom that fits literally. "Why did the scarecrow win an award? Because it was outstanding in its field." / "Why don't skeletons fight each other? They don't have the guts."
- **"What do you call…?"** The answer is a coined word or a name that blends both readings. "What do you call a fake noodle? An impasta." / "What do you call a factory that makes okay products? A satisfactory." The question gives one clue for each half (squirrel → *nut*, dietary advice → *nutritionist*), and each half must be a real word or meaning on its own — "a loafer" for someone who makes loaves fails, because nobody calls a baker that. The question must point at both meanings of the answer, not just the pun: "a rest for tired typing hands? A handbrake" clues the hand break but never the car, so the answer lands from nowhere.
- **"Did you hear about…?" review.** A place or thing is reviewed in the wrong register. "Did you hear about the restaurant on the moon? Great food, no atmosphere."
- **The literal reply.** Someone says something ordinary; the dad answers the other sense on purpose. "My wife asked how the court case went. I told her I won the suit — navy, three-piece." / "I found out my optician used to be a schoolteacher, so I asked how many pupils they'd had. They said two per patient."
- **The three-stage exchange.** You say something ordinary; they reply with something perfectly reasonable in their own world; you answer *their* line in the other sense. "I rang the leisure centre to book a court for squash. They asked if I wanted it watered down. I replied only if it's double concentrate." Nobody is being obtuse in the first two lines; the collision exists only in the last one.
- **The borrowed frame.** Run the pattern of a song, nursery rhyme or saying everyone knows, and let its last beat double as the punchline; the familiar rhythm does the setup's work. "Old MacDonald had a server farm. And on that farm he had a failing disk… E-I, EIO." The frame is borrowed, so the swerve has to be new. If a listener doesn't know the original by heart the punchline is gibberish, so only borrow what nearly every colleague could recite: nursery rhymes, playground songs, the most worn sayings. A well-known song is not enough ("Scarborough Fair" lost the room).

Two that work by setting up both worlds in the open:

- "The village cricket club keeps its kit in the church belfry, so they're never short of a bat."
- "I started a band called The Extension Leads. We only know three chords."

Cricket and belfry, band and extension leads: each setup puts two worlds side by side, and the punchline is the one word where they meet. The listener sees both coming but not the word that joins them.

## How to build one

**Find the collision before the joke.** The hard part of a dad joke is the double meaning, and the first one that comes to mind is the one everyone has already told. So search for it rather than wait for it:

1. **List about 40 phrases everyone knows.** Idioms, sayings, nursery rhymes, things people say every day ("let us pray", "know your place", "home sweet home", "time flies"). Spread them wide: a different corner of life each time keeps the jokes from circling the same ground. Every phrase and pair quoted in this guidance is already spent, so leave them out of your list.
2. **Run the sound-alike finder in random mode**, each phrase after `-p`:
   `/home/archey/.claude/skills/dad-joke/soundalike.py --random 60 -p "let us pray" -p "know your place" …`
   It prints 60 links drawn at random from the whole dictionary, words that sound the same (`same`: plait / plate) or carve into other words (`split`: shampoo / sham pooh), then every place in your phrases where a word or run of words sounds like something else ("know your plaice", "lettuce pray", "home suite home"). Phrase links are usually the strongest material, because the listener knows the line by heart and hears the swap at once. To dig further into one word that catches your eye, look it up on its own (`soundalike.py shallow`) for its homophones, blends and hidden words. **The pair must come from this output, and be two differently spelled words** (*tern* / *intern*), not a homograph you already had in mind (*boot*, *minutes*, *dresser*): a pair you thought of unprompted is one everyone else has thought of too.
3. **Keep the pairs where both senses are instantly familiar, and that sound the same said aloud.** Familiar means you'd say it yourself in ordinary conversation, not just recognise it: *gull* yes, *tern* no; *round* yes, *canon* no; *flow* yes, *floe* no. If you'd only meet the word in a documentary, a crossword or a specialist hobby, drop it. When in doubt, drop it. The word list is a dictionary, so most links are obscure (*baud* / *bawd*) or just two spellings of one word (*criticise* / *criticize*); drop those without a second look. Say each pair out loud: if a listener wouldn't hear one as the other, drop it however neat it looks on paper.
4. **Pick the shape that fits the pair.** The suggested shape is a nudge away from the easiest one; take it if it fits, and swap it if another shape plainly lands the pair better.
5. **Build the shortest setup, then land it. Set it in a scene that holds both worlds.** "I'd only pull a mussel" after "stretching" has the muscle but no sea, so the mussel lives only in the spelling; "I did my stretches on the beach and pulled a mussel" has both. A check-up that bounced is stuck in the doctor's surgery with no money anywhere in sight. If no everyday scene holds both senses, drop the pair. The setting can make both senses obvious; just don't say the pivot before the punchline.
6. **Write three, from three different pairs, and send the best.** Run each through the final pass; the first one written is rarely the one worth sending.

If nothing survives step 3, run it again (the links are different every time) with 40 new phrases, rather than forcing a weak pair.

**Only common knowledge.** The listener must get it instantly, with no specialist knowledge and nothing to look up. If the joke needs the audience to know trade jargon or trivia, it has failed before the pun is even reached. Everything in the joke must be something a colleague in a Slack channel already knows.

**One pun per joke.** Pick a single word to pivot on. Do not stack two — punning on both "date" and "booked" in one sentence muddies the logic and neither lands.

**Trim the punchline.** The joke ends the moment the second reading arrives. Do **not** explain it, do **not** add "…because they took it literally", do **not** add a coda pointing at the pun. The groan lives in the gap between what was said and what was meant.

- Bad: "Why did my complaint get smaller at the nail salon? Because they took 'file it down' literally." (explains it)
- Good: "Why did my complaint get smaller at the nail salon? Because they filed it down." (lets it land)

**Escalating is not explaining.** A further beat is fine when it commits *harder* to the wrong sense; it is banned only when it points at the pun. "I replied only if it's double concentrate" adds a second joke. "…because squash is also a drink" kills the first one.

**Avoid "I told my [object]…"** It usually collapses into personification rather than wordplay.

## Requirements

- **Original** — from scratch, not a well-known joke. No "why did the chicken cross the road", no classic puns you've definitely seen before, nothing recycled from joke sites. If you recognise it, discard it. The classic shapes pull towards classic punchlines: if your pivot is the first one anyone would reach for with that subject (a clock and *second-hand*, a thermometer and *degree*), it's already been told.
- **Short** — setup and punchline, ideally one line. Not narrative, not long-winded.
- **Safe for work** — this goes in a professional Slack channel. Completely clean: no innuendo, no double entendres, no bathroom humour, nothing about alcohol, drugs, body parts, dating or violence. Nothing political, mean-spirited, or touching religion, race, gender, disability or any protected characteristic. No stereotypes. When in doubt, wholesome.
- **Not observational or topical** — no "have you noticed how…", no current events.
- **No assumed gender.** When the person is a generic, unnamed professional (a referee, an electrician, a dentist) rather than someone already established as "my wife" or "our gardener", default to "they/them" rather than picking "he" or "she". Introduce them with an indefinite article too — "A referee never carries a lighter" reads as one person in a scene; "The referee…" reads as a specific, already-known figure, which they aren't.

When in doubt, err on the side of pun over cleverness. A joke that makes people groan is working as intended.

## Final pass

Once you have a joke you like, run these. They catch puns that look fine but quietly only have one working meaning. If any fails, go back to step 1 and start again.

**Write both readings out first.** For each candidate, rewrite the joke's last line twice in plain words, once per sense, naming who does what: "Reading 1: I've been reading the manual closely. Reading 2: I've been pouring liquid over the manual." Then ask of each, cold: does this make obvious sense in this scene? Run the checks below against these sentences, not against your memory of the pun. Keep this working to yourself; it never goes in the reply.

1. **Is there a swerve?** Say what the setup makes the listener expect, and where the punchline lands instead. If the setup already says the pivot word, or the punchline lands in only one of the two worlds, bin it. This is the check that matters most; the rest are mechanical.

   **Does the pivot appear exactly once?** One word has to carry both senses. If the setup says one spelling and the punchline the other ("my old tyres… I wouldn't want to tire you", "the human cannonball… their kind of canon"), the listener is just hearing the word twice, and there's no second reading left to discover.

   **Does the punchline say the pivot?** The listener has to hear the word, not work it out. "I said good, the tent's halfway down the hill" never says *stake*, and "I'd only spotted gulls so far" never says *tern*, so there's no pun left to groan at, just a puzzle.

   **For "What do you call…?", does the question clue the answer's real meaning as well as the pun?** "Clothes that refuse to stretch? Firmware" clues *firm wear* but nothing about software, so the real word arrives from nowhere.

   **Is the punchline the payoff, or a pun with its working shown?** The setup should build a rhythm the last words complete. Cut any word in the punchline that repeats what the pivot already says: "throwing an EIO error" says error twice, because EIO already means I/O error.

   **Would it land on someone not expecting a joke?** Read it as a plain sentence in a standup. The word actually said has to make obvious sense in the scene, so the listener follows it, and then the second sense clicks. If that word only makes sense once you know there's a pun (parents "meddling" at sports day, for no reason given), it reads as a non-sequitur. Bin it.

2. **Does it need knowledge the reader might not have?** Trade jargon, trivia, a fact you had to know to build it. If yes, bin it.

3. **Are the two senses genuinely different?** Not the same meaning in two contexts — "reproduced" as copied vs. manufactured again is a tautology, not a pun. Watch for **derived senses**, where meaning B is just meaning A pointed somewhere new (a pay *rise* against dough rising; *compounding* interest against compounding a problem). Those share one core meaning, so the collision is cosmetic.

4. **Do both meanings actually hold, in the exact words you used?** Test each sense against the scene. Six ways the second one dies:

   - **Phonetics** — a sound-alike counts only if something in the scene makes it fit. "The Extension Leads… three chords" works because the band's name puts cords in the scene; plain "our band knows three chords" leaves cords with nothing to attach to.
   - **Inflection** — number or tense fits only one sense. "Still working with plants" needs the plural, but the factory reading is a *single* plant.
   - **Determiners** — check the words *around* the pivot. "It was **a** mine" — the excavation needs that article; the possessive forbids it.
   - **Word class** — both senses need to be the same part of speech, or the frame around the pivot has to admit both. Noun against adjective is the usual casualty, because the article introducing the noun pins it there: "They said the stern, so I told them there was no need to take that tone" — "the stern" can only be the back of a boat, and the severe-tone sense never arrives. The same pun survives in the other order, where no article is in the way: "said it was fine… I asked how much."
   - **Person** — deictic words (*mine, yours, ours, here, now*) mean nothing without a speaker. In third-person narration ("two miners… they"), a bare "mine" can only belong to the narrator, who isn't in the scene. If the pivot is deictic, put the punchline in direct speech so a quoted voice owns it. Grammatical is not the same as coherent.
   - **Subject** — whoever does the verb must do it in both senses. "The coffee machine was leaking… I'd been pouring over the manual" fails: I pore, but the machine is what pours.

5. **Is it a pun or just personification?** If it works by giving an object human behaviour and having it say something idiomatic, that's not wordplay. Test: read the idiom on its own — if it still makes sense, you have an animated stapler, not a joke.

6. **Would you read it aloud to a room of colleagues of any background?** Read the *unintended* sense too, sceptically. If either touches innuendo, bodily functions, substances or violence, discard. Almost fine is not fine.

7. **If the person is a generic professional, did you default to "they" and "a", not "he"/"she" and "the"?** "The optician… he said" quietly assumes a gender for someone who is nobody in particular. Fix it, unless the joke already anchors them as "my wife", "our gardener" or similar — a possessive already makes the pronoun someone's actual relation, so this check doesn't apply there.

8. **Would your actual dad text this?** Dad jokes are corny and classic, not whimsical. "I'm on a seafood diet — I see food and I eat it" is a dad joke. "My curtains wouldn't open up to me" is a tumblr post.
